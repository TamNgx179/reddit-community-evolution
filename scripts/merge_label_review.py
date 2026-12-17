"""Merge two locked `review-labels` worksheets by case_id and report agreement.

Run this only after both reviewer CSVs are locked and hashed by the coordinator.
Agreement can be computed without the answer key. The tracker comparison needs
`--answer-key` and should come after adjudication. Every input is validated
before anything is written. A failed check writes nothing and never repairs a
worksheet.

Example:

    python scripts/merge_label_review.py \
        --cases reviewer/cases.json \
        --first reviewer_a.csv --second reviewer_b.csv \
        --ai-assisted reviewer_b \
        --output artifacts/review/label-review-merge-001

    # after adjudication and once the key may be opened
    python scripts/merge_label_review.py ... \
        --adjudication adjudication.csv --answer-key coordinator/answer_key.json \
        --output artifacts/review/label-review-merge-002
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

LABELS = ("stable", "grow", "shrink", "merge", "split", "dissolve", "unresolved")
CONFIDENCE = ("low", "medium", "high")
FORM_COLUMNS = ("case_id", "reviewer", "human_label", "confidence", "rationale")
ADJUDICATION_COLUMNS = ("case_id", "label", "rationale")
# Label pairs the rubric flags as easily confused: an empty successor can be a
# dissolution or an unobserved continuation; a gain in size can come from one
# predecessor (grow) or several (merge).
FOCUS_PAIRS = (("dissolve", "unresolved"), ("grow", "merge"))
SAMPLE_NOTE = ("Review cases are a purposive stratified sample chosen by tracker label or "
               "unresolved reason; results are not representative of label accuracy for the "
               "whole dataset and must not be scaled up to it.")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def read_case_ids(path: Path) -> list[str]:
    cases = json.loads(path.read_text(encoding="utf-8"))
    ids = [case.get("case_id") for case in cases]
    if not ids or any(not isinstance(i, str) or not i for i in ids):
        raise ValueError(f"{path}: every case needs a nonblank case_id")
    duplicates = sorted(i for i, n in Counter(ids).items() if n > 1)
    if duplicates:
        raise ValueError(f"{path}: duplicate case_id {duplicates}")
    return ids


def _check_keys(name: str, seen: list[str], expected: list[str],
                expected_name: str = "cases.json") -> None:
    duplicates = sorted(i for i, n in Counter(seen).items() if n > 1)
    missing = sorted(set(expected) - set(seen))
    extra = sorted(set(seen) - set(expected))
    problems = []
    if duplicates:
        problems.append(f"duplicate case_id {duplicates}")
    if missing:
        problems.append(f"missing case_id {missing}")
    if extra:
        problems.append(f"case_id not in {expected_name} {extra}")
    if problems:
        raise ValueError(f"{name}: " + "; ".join(problems))


def read_form(path: Path, reviewer: str, case_ids: list[str]) -> dict[str, dict]:
    """Return {case_id: row} for one complete, locked worksheet."""
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if tuple(reader.fieldnames or ()) != FORM_COLUMNS:
            raise ValueError(f"{path}: columns must be {list(FORM_COLUMNS)}, got {reader.fieldnames}")
        rows = list(reader)
    _check_keys(str(path), [r["case_id"].strip() for r in rows], case_ids)
    form, errors = {}, []
    for row in rows:
        key = row["case_id"].strip()
        label = (row["human_label"] or "").strip().lower()
        confidence = (row["confidence"] or "").strip().lower()
        rationale = (row["rationale"] or "").strip()
        if (row["reviewer"] or "").strip() != reviewer:
            errors.append(f"{key}: reviewer is {row['reviewer']!r}, expected {reviewer!r}")
        if label not in LABELS:
            errors.append(f"{key}: label {row['human_label']!r} not in {list(LABELS)}")
        if confidence not in CONFIDENCE:
            errors.append(f"{key}: confidence {row['confidence']!r} not in {list(CONFIDENCE)}")
        if not rationale:
            errors.append(f"{key}: blank rationale")
        form[key] = dict(label=label, confidence=confidence, rationale=rationale)
    if errors:
        raise ValueError(f"{path}: " + "; ".join(errors))
    return form


def read_adjudication(path: Path, disagreements: list[str]) -> dict[str, str]:
    """Adjudication must decide exactly the disagreeing cases, nothing more."""
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if not set(ADJUDICATION_COLUMNS) <= set(reader.fieldnames or ()):
            raise ValueError(f"{path}: needs columns {list(ADJUDICATION_COLUMNS)}")
        rows = list(reader)
    _check_keys(str(path), [r["case_id"].strip() for r in rows], disagreements,
                "the disagreement list")
    decided, errors = {}, []
    for row in rows:
        key, label = row["case_id"].strip(), (row["label"] or "").strip().lower()
        if label not in LABELS:
            errors.append(f"{key}: label {row['label']!r} not in {list(LABELS)}")
        if not (row["rationale"] or "").strip():
            errors.append(f"{key}: blank rationale")
        decided[key] = label
    if errors:
        raise ValueError(f"{path}: " + "; ".join(errors))
    return decided


def read_answer_key(path: Path, case_ids: list[str]) -> dict[str, dict]:
    rows = json.loads(path.read_text(encoding="utf-8"))
    _check_keys(str(path), [r.get("case_id") for r in rows], case_ids)
    key = {}
    for row in rows:
        label = (row.get("label") or "").strip().lower()
        if label and label not in LABELS:
            raise ValueError(f"{path}: {row['case_id']}: tracker label {label!r} not in {list(LABELS)}")
        reason = row.get("reason") or ""
        key[row["case_id"]] = dict(label=label or "unresolved", eligible=bool(label), reason=reason,
                                   stratum=label or reason or "unresolved:no_reason")
    return key


def confusion(pairs: list[tuple[str, str]]) -> list[list[int]]:
    index = {label: i for i, label in enumerate(LABELS)}
    table = [[0] * len(LABELS) for _ in LABELS]
    for row_label, col_label in pairs:
        table[index[row_label]][index[col_label]] += 1
    return table


def agreement(pairs: list[tuple[str, str]]) -> dict:
    """Raw agreement and unweighted Cohen kappa; kappa is None when undefined."""
    n = len(pairs)
    if n == 0:
        return dict(cases=0, agreements=0, raw_agreement=None, cohen_kappa=None,
                    kappa_note="no cases")
    agreements = sum(a == b for a, b in pairs)
    observed = agreements / n
    first, second = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    # Integer test for p_e == 1 (avoid float equality): it holds only when both
    # raters put every case in the same single category.
    chance_numerator = sum(first[k] * second[k] for k in LABELS)
    expected = chance_numerator / (n * n)
    result = dict(cases=n, agreements=agreements, raw_agreement=observed, chance_agreement=expected)
    if chance_numerator == n * n:
        only = next(iter(first))
        result.update(cohen_kappa=None, kappa_note=(
            f"undefined: both raters labelled all {n} cases {only!r}, so chance agreement is 1 "
            "and kappa = 0/0; report raw agreement only"))
    else:
        result.update(cohen_kappa=(observed - expected) / (1 - expected), kappa_note="")
    return result


def focus_swaps(pairs: list[tuple[str, str]]) -> dict[str, int]:
    """Count reviewer disagreements that fall inside each FOCUS_PAIRS pair."""
    counts = {"/".join(pair): 0 for pair in FOCUS_PAIRS}
    other = 0
    for a, b in pairs:
        if a == b:
            continue
        hit = next(("/".join(p) for p in FOCUS_PAIRS if {a, b} == set(p)), None)
        if hit:
            counts[hit] += 1
        else:
            other += 1
    return {**counts, "other_disagreements": other}


def focus_vs_tracker(form: str, labels: dict[str, str], tracker: dict[str, str],
                     case_ids: list[str]) -> list[dict]:
    """For each tracker label in FOCUS_PAIRS: same label, the paired label, or anything else."""
    rows = []
    for pair in FOCUS_PAIRS:
        for tracker_label in pair:
            partner = pair[1] if tracker_label == pair[0] else pair[0]
            given = [labels[c] for c in case_ids if tracker[c] == tracker_label]
            rows.append(dict(form=form, pair="/".join(pair), tracker_label=tracker_label,
                             cases=len(given), same=given.count(tracker_label),
                             swapped=given.count(partner),
                             other=len(given) - given.count(tracker_label) - given.count(partner)))
    return rows


def write_confusion(path: Path, table: list[list[int]], rows_name: str, cols_name: str) -> None:
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow([f"{rows_name} \\ {cols_name}", *LABELS, "total"])
        for label, counts in zip(LABELS, table):
            writer.writerow([label, *counts, sum(counts)])
        writer.writerow(["total", *(sum(col) for col in zip(*table)), sum(map(sum, table))])


def merge(cases: Path, first: Path, second: Path, output: Path, *,
          first_reviewer: str = "reviewer_a", second_reviewer: str = "reviewer_b",
          adjudication: Path | None = None, answer_key: Path | None = None,
          ai_assisted: tuple[str, ...] = ()) -> dict:
    output = Path(output)
    if output.exists():
        raise FileExistsError(f"{output} already exists; choose a new output directory")
    if first_reviewer == second_reviewer:
        raise ValueError("first and second reviewer identities must differ")
    unknown = sorted(set(ai_assisted) - {first_reviewer, second_reviewer})
    if unknown:
        raise ValueError(f"--ai-assisted names unknown reviewer(s) {unknown}")
    if sha256(first) == sha256(second):
        raise ValueError("first and second worksheets are byte-identical; one form was passed twice")

    case_ids = read_case_ids(cases)
    form_a = read_form(first, first_reviewer, case_ids)
    form_b = read_form(second, second_reviewer, case_ids)
    pairs = [(form_a[c]["label"], form_b[c]["label"]) for c in case_ids]
    disagreements = [c for c in case_ids if form_a[c]["label"] != form_b[c]["label"]]
    decided = read_adjudication(adjudication, disagreements) if adjudication else None
    key = read_answer_key(answer_key, case_ids) if answer_key else None

    final = None
    if decided is not None:
        final = {c: decided.get(c, form_a[c]["label"]) for c in case_ids}

    inputs = dict(cases=cases, first=first, second=second, adjudication=adjudication, answer_key=answer_key)
    summary = dict(
        status="merged",
        inputs={name: dict(path=str(p), sha256=sha256(p)) for name, p in inputs.items() if p},
        reviewers=[first_reviewer, second_reviewer],
        cases=len(case_ids),
        between_reviewers=agreement(pairs),
        disagreements=len(disagreements),
        label_counts={first_reviewer: dict(Counter(a for a, _ in pairs)),
                      second_reviewer: dict(Counter(b for _, b in pairs))},
        confidence_counts={first_reviewer: dict(Counter(form_a[c]["confidence"] for c in case_ids)),
                           second_reviewer: dict(Counter(form_b[c]["confidence"] for c in case_ids))},
        adjudicated=decided is not None,
        ai_assisted_forms=sorted(set(ai_assisted)),
        agreement_kind=("ai-assisted reviewer agreement" if ai_assisted
                        else "human reviewer agreement (as declared)"),
        notes=("Tracker labels are operational pseudo-labels; agreement with them is rule "
               "conformance or structural plausibility, not social ground truth. If either "
               "worksheet is AI-assisted, report it as such, not as human agreement."),
        sample_note=SAMPLE_NOTE,
        focus_pairs=dict(between_reviewers=focus_swaps(pairs)),
    )
    if final is not None:
        summary["final_label_counts"] = dict(Counter(final.values()))

    tracker_tables = {}
    if key is not None:
        eligible = [c for c in case_ids if key[c]["eligible"]]
        compared = {first_reviewer: {c: form_a[c]["label"] for c in case_ids},
                    second_reviewer: {c: form_b[c]["label"] for c in case_ids}}
        if final is not None:
            compared["adjudicated"] = final
        summary["vs_tracker"] = {}
        tracker = {c: key[c]["label"] for c in case_ids}
        summary["focus_pairs"]["vs_tracker"] = [
            row for name, labels in compared.items()
            for row in focus_vs_tracker(name, labels, tracker, case_ids)]
        for name, labels in compared.items():
            all_pairs = [(labels[c], key[c]["label"]) for c in case_ids]
            summary["vs_tracker"][name] = dict(
                all_reviewed=agreement(all_pairs),
                eligible_subset=agreement([(labels[c], key[c]["label"]) for c in eligible]))
            tracker_tables[name] = confusion(all_pairs)
        summary["tracker_eligible_cases"] = len(eligible)
        summary["tracker_label_counts"] = dict(Counter(key[c]["label"] for c in case_ids))
        # Sampling strata as review-labels built them: tracker label, else unresolved reason.
        summary["cases_per_stratum"] = dict(sorted(Counter(key[c]["stratum"] for c in case_ids).items()))

    output.mkdir(parents=True)
    write_confusion(output / "confusion_reviewers.csv", confusion(pairs), first_reviewer, second_reviewer)
    for name, table in tracker_tables.items():
        write_confusion(output / f"confusion_{name}_vs_tracker.csv", table, name, "tracker")
    if key is not None:
        focus_rows = summary["focus_pairs"]["vs_tracker"]
        with (output / "focus_pairs_vs_tracker.csv").open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(focus_rows[0]))
            writer.writeheader()
            writer.writerows(focus_rows)
    # Disagreement list stays blind to the tracker so it can go to the adjudicator.
    with (output / "disagreements.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["case_id", f"{first_reviewer}_label", f"{first_reviewer}_confidence",
                         f"{second_reviewer}_label", f"{second_reviewer}_confidence"])
        for c in disagreements:
            writer.writerow([c, form_a[c]["label"], form_a[c]["confidence"],
                             form_b[c]["label"], form_b[c]["confidence"]])
    with (output / "merged.csv").open("w", encoding="utf-8", newline="") as stream:
        columns = ["case_id", f"{first_reviewer}_label", f"{first_reviewer}_confidence",
                   f"{second_reviewer}_label", f"{second_reviewer}_confidence", "agree"]
        if final is not None:
            columns.append("final_label")
        if key is not None:
            columns += ["tracker_label", "tracker_eligible", "tracker_reason", "stratum"]
        writer = csv.writer(stream)
        writer.writerow(columns)
        for c in case_ids:
            row = [c, form_a[c]["label"], form_a[c]["confidence"], form_b[c]["label"],
                   form_b[c]["confidence"], form_a[c]["label"] == form_b[c]["label"]]
            if final is not None:
                row.append(final[c])
            if key is not None:
                row += [key[c]["label"], key[c]["eligible"], key[c]["reason"], key[c]["stratum"]]
            writer.writerow(row)
    (output / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n",
                                         encoding="utf-8")
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--cases", type=Path, required=True)
    parser.add_argument("--first", type=Path, required=True, help="locked reviewer A worksheet")
    parser.add_argument("--second", type=Path, required=True, help="locked reviewer B worksheet")
    parser.add_argument("--first-reviewer", default="reviewer_a")
    parser.add_argument("--second-reviewer", default="reviewer_b")
    parser.add_argument("--adjudication", type=Path, help="CSV with case_id,label,rationale for every disagreement")
    parser.add_argument("--answer-key", type=Path, help="coordinator/answer_key.json; open only after both forms are locked")
    parser.add_argument("--ai-assisted", nargs="*", default=[], metavar="REVIEWER",
                        help="reviewer names whose worksheet declared AI assistance in provenance")
    parser.add_argument("--output", type=Path, required=True, help="new directory")
    args = parser.parse_args(argv)
    summary = merge(args.cases, args.first, args.second, args.output,
                    first_reviewer=args.first_reviewer, second_reviewer=args.second_reviewer,
                    adjudication=args.adjudication, answer_key=args.answer_key,
                    ai_assisted=tuple(args.ai_assisted))
    print(json.dumps(dict(output=str(args.output), cases=summary["cases"],
                          disagreements=summary["disagreements"],
                          between_reviewers=summary["between_reviewers"]), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
