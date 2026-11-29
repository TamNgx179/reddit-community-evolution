"""Safely merge two locked CSV structural-label reviews.

This module is intentionally separate from the reviewer packet generator.  It
only accepts complete, non-blank forms with matching case IDs and optional
pre-recorded SHA-256 values.  A coordinator should run it only after both
reviewers have exchanged hashes and the coordinator has released the tracker
answer key.
"""

from __future__ import annotations

import csv
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

from reddit_sna.contracts import Event


LABELS = tuple(event.value for event in Event) + ("unresolved",)
CONFIDENCE = ("low", "medium", "high")
FORM_FIELDS = ("case_id", "reviewer", "human_label", "confidence", "rationale")


def sha256_file(path: Path) -> str:
    """Return the lowercase SHA-256 digest of a file."""
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _load_json(path: Path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _case_ids(path: Path) -> list[str]:
    cases = _load_json(path)
    if not isinstance(cases, list) or not cases:
        raise ValueError("Cases must be a non-empty JSON list")
    identifiers = []
    for row in cases:
        if not isinstance(row, dict) or not isinstance(row.get("case_id"), str):
            raise ValueError("Every case must contain a string case_id")
        case_id = row["case_id"].strip()
        if not case_id or case_id in identifiers:
            raise ValueError("Cases contain a duplicate or empty case_id")
        identifiers.append(case_id)
    return identifiers


def _form(path: Path, expected_ids: list[str], expected_reviewer: str,
          expected_sha256: str | None) -> list[dict[str, str]]:
    path = Path(path)
    if not path.is_file():
        raise ValueError(f"Missing reviewer form: {path}")
    actual_sha256 = sha256_file(path)
    if expected_sha256 is not None and actual_sha256.lower() != expected_sha256.lower():
        raise ValueError(f"SHA-256 mismatch for {path.name}")
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if tuple(reader.fieldnames or ()) != FORM_FIELDS:
            raise ValueError(f"Unexpected reviewer form columns: {path.name}")
        rows = list(reader)
    if [row["case_id"] for row in rows] != expected_ids:
        raise ValueError(f"{path.name} has missing, extra or reordered case IDs")
    seen = set()
    for row in rows:
        case_id = row["case_id"].strip()
        if case_id in seen:
            raise ValueError(f"{path.name} contains duplicate case_id: {case_id}")
        seen.add(case_id)
        if row["reviewer"].strip() != expected_reviewer:
            raise ValueError(f"{path.name} reviewer identity does not match its role")
        label = row["human_label"].strip()
        confidence = row["confidence"].strip()
        rationale = row["rationale"].strip()
        if label not in LABELS:
            raise ValueError(f"{path.name} has invalid or blank label for {case_id}")
        if confidence not in CONFIDENCE:
            raise ValueError(f"{path.name} has invalid confidence for {case_id}")
        if not rationale:
            raise ValueError(f"{path.name} has blank rationale for {case_id}")
    return rows


def _tracker_labels(path: Path, expected_ids: list[str]) -> dict[str, str]:
    values = _load_json(path)
    if not isinstance(values, list):
        raise ValueError("Tracker answer key must be a JSON list")
    result: dict[str, str] = {}
    for row in values:
        if not isinstance(row, dict) or not isinstance(row.get("case_id"), str):
            raise ValueError("Tracker answer key has an invalid case")
        case_id = row["case_id"].strip()
        label = (row.get("label") or "").strip() or "unresolved"
        if case_id in result or case_id not in expected_ids:
            raise ValueError("Tracker answer key has duplicate or unknown case_id")
        if label not in LABELS:
            raise ValueError(f"Tracker answer key has invalid label for {case_id}")
        result[case_id] = label
    if list(result) != expected_ids:
        raise ValueError("Tracker answer key does not cover the reviewer cases in order")
    return result


def _confusion(rows: list[tuple[str, str]], left_name: str, right_name: str):
    output = []
    counts = {(left, right): 0 for left in LABELS for right in LABELS}
    for left, right in rows:
        counts[left, right] += 1
    for left in LABELS:
        for right in LABELS:
            output.append({left_name: left, right_name: right, "count": counts[left, right]})
    return output


def _kappa(rows: list[tuple[str, str]]) -> tuple[float, str]:
    n = len(rows)
    observed = sum(left == right for left, right in rows) / n
    left_counts = {label: 0 for label in LABELS}
    right_counts = {label: 0 for label in LABELS}
    for left, right in rows:
        left_counts[left] += 1
        right_counts[right] += 1
    chance = sum(left_counts[label] * right_counts[label] for label in LABELS) / (n * n)
    if chance >= 1.0:
        return None, "undefined: both marginal distributions are degenerate"
    return (observed - chance) / (1 - chance), "unweighted nominal-class agreement"


def merge_label_review(cases, reviewer_a, reviewer_b, output, *,
                       answer_key=None, reviewer_a_sha256=None,
                       reviewer_b_sha256=None):
    """Merge two locked CSV forms into a new, hash-bound result directory.

    ``answer_key`` is optional so unit tests and pre-key technical checks can
    run without exposing tracker labels.  Real tracker comparison must pass it
    only after both reviewer submissions are locked by the coordinator.
    """
    cases = Path(cases).resolve()
    reviewer_a = Path(reviewer_a).resolve()
    reviewer_b = Path(reviewer_b).resolve()
    output = Path(output).resolve()
    if output.exists() or output == cases or output.is_relative_to(cases):
        raise ValueError("Use a new output directory outside the case packet")
    if reviewer_a == reviewer_b:
        raise ValueError("Reviewer forms must be distinct files")
    if answer_key is not None:
        answer_key = Path(answer_key).resolve()
        if not answer_key.is_file():
            raise ValueError("Tracker answer key is missing")

    expected_ids = _case_ids(cases)
    rows_a = _form(reviewer_a, expected_ids, "reviewer_a", reviewer_a_sha256)
    rows_b = _form(reviewer_b, expected_ids, "reviewer_b", reviewer_b_sha256)
    tracker = _tracker_labels(answer_key, expected_ids) if answer_key is not None else None
    paired = [(a["human_label"].strip(), b["human_label"].strip())
              for a, b in zip(rows_a, rows_b)]
    kappa, kappa_note = _kappa(paired)
    output.mkdir(parents=True, exist_ok=False)
    _write_csv(output / "confusion_reviewers.csv",
               _confusion(paired, "reviewer_a_label", "reviewer_b_label"),
               ("reviewer_a_label", "reviewer_b_label", "count"))
    disagreements = []
    for a, b in zip(rows_a, rows_b):
        if a["human_label"].strip() != b["human_label"].strip():
            row = {
                "case_id": a["case_id"],
                "reviewer_a_label": a["human_label"].strip(),
                "reviewer_b_label": b["human_label"].strip(),
                "reviewer_a_confidence": a["confidence"].strip(),
                "reviewer_b_confidence": b["confidence"].strip(),
            }
            if tracker is not None:
                row["tracker_label"] = tracker[a["case_id"]]
            disagreements.append(row)
    disagreement_fields = ["case_id", "reviewer_a_label", "reviewer_b_label",
                           "reviewer_a_confidence", "reviewer_b_confidence"]
    if tracker is not None:
        disagreement_fields.append("tracker_label")
    _write_csv(output / "disagreements.csv", disagreements, tuple(disagreement_fields))
    if tracker is not None:
        # Keep the reviewer dimension explicit; do not pool two reviewers into
        # one confusion matrix.
        versus = [{"reviewer": reviewer, "reviewer_label": row["reviewer_label"],
                   "tracker_label": row["tracker_label"], "count": row["count"]}
                  for reviewer in ("reviewer_a", "reviewer_b")
                  for row in _confusion(
                      [(item["human_label"].strip(), tracker[item["case_id"]])
                       for item in (rows_a if reviewer == "reviewer_a" else rows_b)],
                      "reviewer_label", "tracker_label")]
        _write_csv(output / "confusion_vs_tracker.csv", versus,
                   ("reviewer", "reviewer_label", "tracker_label", "count"))

    summary = {
        "status": "complete",
        "stage": "csv-label-review-agreement",
        "cases": len(paired),
        "reviewer_a": "reviewer_a",
        "reviewer_b": "reviewer_b",
        "raw_agreement": sum(a == b for a, b in paired) / len(paired),
        "cohen_kappa": kappa,
        "kappa_note": kappa_note,
        "disagreements": len(disagreements),
        "labels": list(LABELS),
        "tracker_comparison": tracker is not None,
        "source_sha256": {
            "cases": sha256_file(cases),
            "reviewer_a": sha256_file(reviewer_a),
            "reviewer_b": sha256_file(reviewer_b),
            **({"answer_key": sha256_file(answer_key)} if answer_key is not None else {}),
        },
        "human_agreement_claim": False,
        "limitations": (
            "CSV agreement is technical until reviewer provenance and coordinator receipt are "
            "recorded; AI-assisted forms must not be reported as unassisted human agreement."
        ),
        "generated_utc": datetime.now(timezone.utc).isoformat(),
    }
    (output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    inventory = {path.name: sha256_file(path) for path in sorted(output.iterdir()) if path.is_file()}
    (output / "manifest.json").write_text(json.dumps({
        "status": "complete", "stage": "csv-label-review-agreement",
        "artifact_hashes": inventory,
    }, indent=2) + "\n", encoding="utf-8")
    return summary


def _write_csv(path: Path, rows, fields):
    with path.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
