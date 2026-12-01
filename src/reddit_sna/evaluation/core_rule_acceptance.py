"""Coordinator-owned acceptance of submitted history-rule predictions.

This module never trains a model or produces real rule predictions. It checks
the frozen input archive, independently audits a submitted copy rule, and calls
the existing paired-month metric engine. A software lock is not evidence that
another researcher has not already inspected results.
"""
from __future__ import annotations

import csv
from collections import Counter
from datetime import datetime, timezone
import hashlib
import io
import json
import math
from pathlib import Path, PurePosixPath
import platform
import re
import shutil
import stat
import subprocess
import tempfile
import zipfile

import numpy as np
import pandas as pd

from reddit_sna.contracts import next_month
from reddit_sna.evaluation.history_rule import (
    FULL_MODEL, NO_D_MODEL, PROTOCOL_SHA256, ROW_KEY, RULE_MODEL, SEEDS,
    route_features,
)
from reddit_sna.evaluation.locked_metrics import LABELS, evaluate_locked

ARCHIVE_SHA256 = "2fb669cad77f9e773db16c7340af3fc8f6f331fb0c5dcbfd07b8cc82557479dd"
MODELS = (FULL_MODEL, NO_D_MODEL, "hier_hgb_dynamic")
COMPARATORS = (FULL_MODEL, "hier_hgb_dynamic")
SOURCE_FILES = (
    "src/reddit_sna/evaluation/core_rule_acceptance.py",
    "src/reddit_sna/evaluation/locked_metrics.py",
    "src/reddit_sna/evaluation/history_rule.py",
    "src/reddit_sna/contracts.py",
    "scripts/run_core_rule_acceptance.py",
)
MAX_ARCHIVE_BYTES = 128 * 1024 * 1024


def digest_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def digest_file(path: Path) -> str:
    with Path(path).open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def json_bytes(value) -> bytes:
    return (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()


def _csv(value: bytes) -> list[dict]:
    reader = csv.DictReader(io.StringIO(value.decode("utf-8-sig"), newline=""))
    names = reader.fieldnames
    if not names or any(not name for name in names) or len(set(names)) != len(names):
        raise ValueError("CSV must have nonempty unique column names")
    return list(reader)


def _safe_name(name: str) -> str:
    """Reject portable path ambiguity rather than trying to repair member names."""
    parts = PurePosixPath(name).parts
    if (not name or "\\" in name or ":" in name or name.startswith("/")
            or any(part in ("", ".", "..") for part in name.split("/"))
            or any(part.rstrip(" .") != part for part in parts)
            or any(re.fullmatch(r"(?i)(con|prn|aux|nul|com[1-9]|lpt[1-9])(\..*)?", part)
                   for part in parts)):
        raise ValueError(f"unsafe archive member: {name!r}")
    return name


def read_archive(path: Path, expected_sha256: str | None = None) -> dict[str, bytes]:
    """Inspect before reading. Never extract untrusted paths onto the filesystem."""
    path = Path(path)
    if expected_sha256 is not None and digest_file(path) != expected_sha256:
        raise ValueError("archive SHA-256 mismatch")
    payload, seen, total = {}, set(), 0
    with zipfile.ZipFile(path) as archive:
        for entry in archive.infolist():
            name = _safe_name(entry.filename)
            portable = name.casefold()
            if portable in seen or entry.is_dir():
                raise ValueError("duplicate/case-colliding member or unexpected directory")
            seen.add(portable)
            mode = entry.external_attr >> 16
            if stat.S_IFMT(mode) not in (0, stat.S_IFREG):
                raise ValueError("archive contains a non-regular file")
            total += entry.file_size
            if total > MAX_ARCHIVE_BYTES or entry.flag_bits & 1:
                raise ValueError("archive exceeds size limit or is encrypted")
            payload[name] = archive.read(entry)  # ZipFile also checks each member CRC.
    checksums = payload.get("SHA256SUMS.txt")
    if checksums is None:
        raise ValueError("archive lacks SHA256SUMS.txt")
    declared = {}
    for line in checksums.decode("utf-8").splitlines():
        match = re.fullmatch(r"([0-9a-f]{64})  (.+)", line)
        if not match:
            raise ValueError("malformed checksum line")
        checksum, name = match.groups()
        _safe_name(name)
        if name in declared:
            raise ValueError("duplicate checksum entry")
        declared[name] = checksum
    if set(declared) != set(payload) - {"SHA256SUMS.txt"}:
        raise ValueError("checksum inventory does not cover archive exactly")
    if any(digest_bytes(payload[name]) != checksum for name, checksum in declared.items()):
        raise ValueError("payload SHA-256 mismatch")
    return payload


def _key(row: dict) -> tuple:
    result = tuple(str(row.get(col, "")) for col in ROW_KEY)
    if any(not value or value != value.strip() for value in result):
        raise ValueError("incomplete or padded sample key")
    return result


def _seed(row: dict) -> int:
    text = str(row.get("seed", ""))
    if text not in {str(seed) for seed in SEEDS}:
        raise ValueError(f"unexpected seed: {text!r}")
    return int(text)


def _probabilities(row: dict) -> list:
    values = json.loads(row.get("probabilities", "null"))
    if (not isinstance(values, list) or len(values) != 6
            or any(isinstance(p, bool) or not isinstance(p, (int, float))
                   or not math.isfinite(p) or not 0 <= p <= 1 for p in values)
            or not math.isclose(sum(values), 1, rel_tol=0, abs_tol=1e-8)):
        raise ValueError("probabilities must be six normalized finite values in [0,1]")
    # The frozen activity model uses argmax in this exact event order.
    if row.get("y_pred") != LABELS[max(range(6), key=values.__getitem__)]:
        raise ValueError("y_pred disagrees with probability argmax")
    return values


def validate_frozen(payload: dict[str, bytes]) -> tuple[dict, list[dict], dict]:
    """Pin exact frozen cases, truths, references, windows, gates and source rows."""
    if digest_bytes(payload["protocol.json"]) != PROTOCOL_SHA256:
        raise ValueError("protocol differs from the original lock")
    protocol = json.loads(payload["protocol.json"])
    features, truth, cohort_keys = [], {}, {}
    for cohort, spec in protocol["cohorts"].items():
        keys = {_key(row) for row in _csv(payload[f"{cohort}/sample_keys.csv"])}
        if len(keys) != spec["n_samples"] or any(k[0] != cohort for k in keys):
            raise ValueError("sample-key inventory differs from protocol")
        rows = _csv(payload[f"{cohort}/features.csv"])
        if len(rows) != len(keys) or {_key(row) for row in rows} != keys:
            raise ValueError("feature keys differ from sample inventory")
        routes = route_features(rows)
        counts = Counter("0" if r["source_model"] == FULL_MODEL else "1" for r in routes)
        if dict(counts) != spec["history_gate_counts"]:
            raise ValueError("history gate counts differ from protocol")
        for key in keys:
            if (key[1] not in spec["reference_ids"] or key[5] not in spec["label_reference_ids"]
                    or key[4] not in spec["months"] or next_month(key[2]) != key[4]):
                raise ValueError("sample reference or month differs from protocol")
        labels = _csv(payload[f"{cohort}/labels_status.csv"])
        for row in labels:
            key = _key(row)
            if key in keys:
                if key in truth or row["label"] not in LABELS or row["eligible"] != "1":
                    raise ValueError("duplicate or ineligible frozen truth")
                truth[key] = row["label"]
        if set(truth).intersection(keys) != keys:
            raise ValueError("missing frozen labels")
        if Counter(truth[k] for k in keys) != Counter(spec["class_support"]):
            raise ValueError("class support differs from protocol")
        cohort_keys[cohort] = keys
        features.extend(rows)
    sources = _csv(payload["predictions_all_cohorts.csv"])
    index = {}
    for row in sources:
        key, seed, model = _key(row), _seed(row), row["model"]
        if (key not in truth or model not in MODELS or row["y_true"] != truth[key]
                or row.get("window") != "final"):
            raise ValueError("source prediction key/truth/model/window mismatch")
        slot = (key, model, seed)
        if slot in index:
            raise ValueError("duplicate source prediction")
        _probabilities(row)
        index[slot] = row
    expected = {(key, model, seed) for key in truth for model in MODELS for seed in SEEDS}
    if set(index) != expected:
        raise ValueError("source predictions lack exact frozen model/sample/seed coverage")
    return protocol, features, index


def audit_submission(rows: list[dict], features: list[dict], sources: dict) -> list[dict]:
    """Audit the output rather than calling Thanh's rule implementation to create it."""
    routes = {_key(row): row for row in route_features(features)}
    rule, seen, shared_seen = [], set(), set()
    allowed_columns = set(next(iter(sources.values()))) | {"source_model", "history_state"}
    for row in rows:
        if set(row) - allowed_columns:
            raise ValueError("submission contains undeclared columns")
        key, seed, model = _key(row), _seed(row), row["model"]
        slot = (key, model, seed)
        if model != RULE_MODEL:
            if slot not in sources or slot in shared_seen:
                raise ValueError("unexpected or duplicated submitted baseline row")
            shared_seen.add(slot)
            saved = sources[slot]
            if any(row.get(c) != saved.get(c) for c in ("y_true", "y_pred", "window")):
                raise ValueError("submitted baseline differs from frozen source")
            if _probabilities(row) != _probabilities(saved):
                raise ValueError("submitted baseline probability differs")
            continue
        if slot in seen or key not in routes:
            raise ValueError("duplicate or unexpected rule sample")
        seen.add(slot)
        route = routes[key]
        source = sources[(key, route["source_model"], seed)]
        if any(row.get(c) != source.get(c) for c in ("y_true", "y_pred", "window")):
            raise ValueError("rule output does not copy the selected source")
        if _probabilities(row) != _probabilities(source):
            raise ValueError("rule probability vector does not copy selected source")
        if (row.get("source_model") != route["source_model"]
                or row.get("history_state") != route["state"]):
            raise ValueError("rule route metadata differs from gate")
        rule.append(row)
    expected = {(key, RULE_MODEL, seed) for key in routes for seed in SEEDS}
    if seen != expected:
        raise ValueError("rule predictions lack exact frozen sample/seed coverage")
    return rule


def source_lock(root: Path) -> dict:
    """Hash UTF-8 source with canonical LF, allowing Git's CRLF checkout policy."""
    return {name: digest_bytes((root / name).read_bytes().replace(b"\r\n", b"\n"))
            for name in SOURCE_FILES}


def runtime_versions() -> dict:
    return dict(python=platform.python_version(), numpy=np.__version__, pandas=pd.__version__)


def freeze(root: Path, archive: Path, output: Path) -> dict:
    """Create an immutable preparation record without loading submitted rule outputs."""
    payload = read_archive(archive, ARCHIVE_SHA256)
    protocol, _, _ = validate_frozen(payload)
    head = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"],
                          check=True, capture_output=True, text=True).stdout.strip()
    lock = dict(schema_version=1, created_utc=datetime.now(timezone.utc).isoformat(),
                git_base_commit=head, source_sha256=source_lock(root),
                source_hash_mode="utf8_bytes_crlf_to_lf",
                runtime=runtime_versions(), archive_sha256=ARCHIVE_SHA256,
                protocol_sha256=PROTOCOL_SHA256, cohorts=sorted(protocol["cohorts"]),
                status="awaiting_rule_predictions",
                exposure="retrospective_already_observed",
                chronology="Local software lock only. A committed lock and producer submission record are needed to establish execution order.")
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("xb") as handle:
        handle.write(json_bytes(lock))
    return lock


def verify_lock(root: Path, path: Path, expected_sha256: str) -> dict:
    if digest_file(path) != expected_sha256:
        raise ValueError("evaluator lock SHA-256 mismatch")
    lock = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(lock, dict):
        raise ValueError("evaluator lock must be a JSON object")
    if (lock.get("source_sha256") != source_lock(root)
            or lock.get("source_hash_mode") != "utf8_bytes_crlf_to_lf"
            or lock.get("runtime") != runtime_versions()
            or lock.get("archive_sha256") != ARCHIVE_SHA256
            or lock.get("protocol_sha256") != PROTOCOL_SHA256):
        raise ValueError("evaluator source, runtime or protocol drift after lock")
    return lock


def decision_tables(tables: dict, predictions: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Orient rule-minus-comparator and keep the original per-seed error guard."""
    diagnostic = []
    for (cohort, model, seed), group in predictions.groupby(["cohort", "model", "seed"]):
        diagnostic.append(dict(
            cohort=cohort, model=model, seed=int(seed),
            dissolve_false_alarm=int(((group.y_true == "dissolve") & (group.y_pred != "dissolve")).sum()),
            grow_correct=int(((group.y_true == "grow") & (group.y_pred == "grow")).sum()),
            merge_correct=int(((group.y_true == "merge") & (group.y_pred == "merge")).sum()),
            grow_merge_as_dissolve=int((group.y_true.isin(["grow", "merge"]) & (group.y_pred == "dissolve")).sum())))
    diagnostic = pd.DataFrame(diagnostic)
    decisions = []
    for cohort in sorted(predictions.cohort.unique()):
        for comparator in COMPARATORS:
            pairs = tables["paired_bootstrap"]
            selected = pairs[(pairs.cohort == cohort) & (
                ((pairs.model_a == RULE_MODEL) & (pairs.model_b == comparator)) |
                ((pairs.model_b == RULE_MODEL) & (pairs.model_a == comparator)))]
            if len(selected) != 1:
                raise ValueError("expected exactly one paired contrast")
            pair = selected.iloc[0]
            delta, low, high = pair.delta_a_minus_b, pair.ci_low, pair.ci_high
            available = all(pd.notna(v) and math.isfinite(v) for v in (delta, low, high))
            if available and pair.model_a != RULE_MODEL:
                delta, low, high = -delta, -high, -low
            guard = all(
                int(diagnostic[(diagnostic.cohort == cohort) & (diagnostic.model == RULE_MODEL) &
                               (diagnostic.seed == seed)].dissolve_false_alarm.iloc[0]) <=
                int(diagnostic[(diagnostic.cohort == cohort) & (diagnostic.model == comparator) &
                               (diagnostic.seed == seed)].dissolve_false_alarm.iloc[0])
                for seed in SEEDS)
            passed = available and low > 0 and guard
            decisions.append(dict(cohort=cohort, comparator=comparator,
                                  delta_rule_minus_comparator=float(delta) if available else None,
                                  ci_low=float(low) if available else None,
                                  ci_high=float(high) if available else None,
                                  dissolve_guard_all_seeds=guard,
                                  decision="pass" if passed else ("fail" if available else "unavailable")))
    return pd.DataFrame(decisions), diagnostic


def _write_manifest(directory: Path) -> None:
    paths = sorted(p for p in directory.rglob("*") if p.is_file()
                   and p.name not in ("manifest.json", "SHA256SUMS.txt"))
    inventory = {p.relative_to(directory).as_posix(): digest_file(p) for p in paths}
    (directory / "manifest.json").write_bytes(json_bytes({"files_sha256": inventory}))
    inventory["manifest.json"] = digest_file(directory / "manifest.json")
    (directory / "SHA256SUMS.txt").write_text(
        "".join(f"{checksum}  {name}\n" for name, checksum in sorted(inventory.items())),
        encoding="utf-8", newline="\n")


def evaluate(root: Path, archive: Path, lock_path: Path, lock_sha256: str,
             submission: Path, producer_record: Path, output: Path) -> dict:
    """Validate first, score second, publish into a new directory atomically."""
    output = Path(output)
    if output.exists():
        raise FileExistsError(f"output already exists: {output}")
    lock = verify_lock(root, lock_path, lock_sha256)
    payload = read_archive(archive, ARCHIVE_SHA256)
    protocol, features, sources = validate_frozen(payload)
    record = json.loads(producer_record.read_text(encoding="utf-8"))
    if not isinstance(record, dict):
        raise ValueError("producer record must be a JSON object")
    record_fields = {"protocol_id", "protocol_sha256", "acknowledged_sha256", "rule",
                     "predictions_sha256", "rule_rows", "routes"}
    if set(record) - record_fields:
        raise ValueError("producer record contains undeclared fields")
    if (record.get("protocol_sha256") != PROTOCOL_SHA256
            or record.get("acknowledged_sha256") != PROTOCOL_SHA256
            or record.get("rule") != RULE_MODEL
            or record.get("predictions_sha256") != digest_bytes(payload["predictions_all_cohorts.csv"])):
        raise ValueError("producer record does not bind the locked protocol and source predictions")
    submitted_bytes = submission.read_bytes()
    rows = audit_submission(_csv(submitted_bytes), features, sources)
    if record.get("rule_rows") != len(rows):
        raise ValueError("producer rule row count mismatch")
    data = pd.DataFrame([*sources.values(), *rows])
    data["seed"] = data.seed.astype(int)
    # Fixed arguments are deliberately not exposed as CLI tuning options.
    tables = evaluate_locked(data, draws=2000, block_length=3, seed=2026)
    decisions, diagnostics = decision_tables(tables, data)
    output = Path(output)
    if output.exists():
        raise FileExistsError(f"output already exists: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    summary = dict(
        status="pass" if decisions.decision.eq("pass").all() else
               ("unavailable" if decisions.decision.eq("unavailable").any() else "fail"),
        rule=RULE_MODEL, protocol_sha256=PROTOCOL_SHA256,
        lock_sha256=lock_sha256, archive_sha256=ARCHIVE_SHA256,
        submission_sha256=digest_bytes(submitted_bytes),
        producer_record_sha256=digest_file(producer_record),
        samples=sum(c["n_samples"] for c in protocol["cohorts"].values()),
        rule_rows=len(rows), seeds=list(SEEDS), draws=2000, block_months=3,
        bootstrap_seed=2026, exposure=lock["exposure"],
        conclusion=("All four locked contrasts pass." if decisions.decision.eq("pass").all()
                    else "Keep full hierarchical LR as the current method. The new rule did not pass every locked comparison."))
    with tempfile.TemporaryDirectory(prefix=".acceptance-", dir=output.parent) as tmp:
        staged = Path(tmp) / "result"
        staged.mkdir()
        for name, table in tables.items():
            table.to_csv(staged / f"{name}.csv", index=False, lineterminator="\n")
        decisions.to_csv(staged / "decisions.csv", index=False, lineterminator="\n")
        diagnostics.to_csv(staged / "event_diagnostics.csv", index=False, lineterminator="\n")
        data.to_csv(staged / "predictions.csv", index=False, lineterminator="\n")
        shutil.copyfile(lock_path, staged / "evaluator_lock.json")
        (staged / "summary.json").write_bytes(json_bytes(summary))
        (staged / "deviations.json").write_bytes(json_bytes({
            "protocol_changes": [],
            "execution_order_attestation": "not_established_by_producer_record",
            "note": "The producer record binds inputs and acknowledgement but has no signed execution timestamp. Do not infer preregistration.",
            "retrospective_exposure": protocol["exposure"]}))
        (staged / "run_log.json").write_bytes(json_bytes({
            "completed_utc": datetime.now(timezone.utc).isoformat(),
            "command": "run_core_rule_acceptance.py evaluate",
            "runtime": runtime_versions(), "source_sha256": source_lock(root)}))
        _write_manifest(staged)
        staged.rename(output)
    return summary


def package_result(archive: Path, lock_path: Path, submission: Path,
                   producer_record: Path, results: Path, output: Path) -> str:
    """Bundle only explicit modelling evidence. No review identity/answer keys."""
    if Path(output).exists():
        raise FileExistsError(output)
    summary = json.loads((results / "summary.json").read_text(encoding="utf-8"))
    inputs = {"inputs/frozen_inputs.zip": archive, "inputs/evaluator_lock.json": lock_path,
              "inputs/submission.csv": submission, "inputs/producer_record.json": producer_record}
    expected = {"inputs/frozen_inputs.zip": summary["archive_sha256"],
                "inputs/evaluator_lock.json": summary["lock_sha256"],
                "inputs/submission.csv": summary["submission_sha256"],
                "inputs/producer_record.json": summary["producer_record_sha256"]}
    if any(digest_file(path) != expected[name] for name, path in inputs.items()):
        raise ValueError("packaging inputs differ from evaluated inputs")
    table_names = (*evaluate_table_names(), "decisions", "event_diagnostics", "predictions")
    allowed = {f"{name}.csv" for name in table_names} | {
        "summary.json", "deviations.json", "run_log.json", "evaluator_lock.json"}
    manifest = json.loads((results / "manifest.json").read_text(encoding="utf-8"))["files_sha256"]
    if set(manifest) != allowed:
        raise ValueError("result inventory differs from explicit packaging allowlist")
    if any(digest_file(results / name) != manifest[name] for name in allowed):
        raise ValueError("result changed after evaluation")
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        for name, path in inputs.items():
            target = folder / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, target)
        for name in sorted(allowed):
            target = folder / "results" / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(results / name, target)
        (folder / "README.txt").write_text(
            "Prediction-only retrospective acceptance evidence.\n"
            "From the matching committed source and locked Python/numpy/pandas environment, run:\n"
            "python scripts/run_core_rule_acceptance.py replay --bundle BUNDLE.zip --output NEW_DIRECTORY\n"
            "A source snapshot rehearsal is not a committed clean-clone verification.\n", encoding="utf-8")
        _write_manifest(folder)
        Path(output).parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(output, "x", compression=zipfile.ZIP_DEFLATED) as zipped:
            for path in sorted(folder.rglob("*")):
                if path.is_file():
                    info = zipfile.ZipInfo(path.relative_to(folder).as_posix(), (2026, 12, 1, 0, 0, 0))
                    info.compress_type = zipfile.ZIP_DEFLATED
                    zipped.writestr(info, path.read_bytes())
    return digest_file(output)


def evaluate_table_names() -> tuple:
    return ("overall", "monthly", "per_class_month", "confusion_month",
            "confusion_overall", "paired_bootstrap")


def replay(root: Path, bundle: Path, output: Path) -> dict:
    """Verify bundle, rerun without training, and compare exact tables/decisions."""
    payload = read_archive(bundle)
    # Only fixed names are materialized, after validating the complete archive.
    needed = {"inputs/frozen_inputs.zip", "inputs/evaluator_lock.json",
              "inputs/submission.csv", "inputs/producer_record.json"}
    expected_names = needed | {"README.txt", "manifest.json", "SHA256SUMS.txt"} | {
        "results/" + name for name in (
            *(f"{n}.csv" for n in (*evaluate_table_names(), "decisions", "event_diagnostics", "predictions")),
            "summary.json", "deviations.json", "run_log.json", "evaluator_lock.json")}
    if set(payload) != expected_names:
        raise ValueError("unexpected or missing replay bundle member")
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        for name in needed:
            path = folder / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(payload[name])
        lock_path = folder / "inputs/evaluator_lock.json"
        result = evaluate(root, folder / "inputs/frozen_inputs.zip", lock_path,
                          digest_file(lock_path), folder / "inputs/submission.csv",
                          folder / "inputs/producer_record.json", output)
    comparisons = {}
    for name in (*evaluate_table_names(), "decisions", "event_diagnostics"):
        actual = Path(output) / f"{name}.csv"
        comparisons[name] = actual.read_bytes() == payload[f"results/{name}.csv"]
    comparisons["summary"] = json.loads(payload["results/summary.json"]) == result
    report = dict(all_match=all(comparisons.values()), comparisons=comparisons,
                  verification_kind="prediction_only_replay",
                  note="Clean-clone status requires an external Git provenance log.")
    (Path(output) / "replay.json").write_bytes(json_bytes(report))
    _write_manifest(Path(output))
    if not report["all_match"]:
        raise ValueError("replayed results differ from bundled results")
    return report
