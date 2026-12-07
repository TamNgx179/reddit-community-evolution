"""One-command reproduction of the locked history-rule closure package."""
from __future__ import annotations

import hashlib
from importlib import metadata
import io
import json
import os
from pathlib import Path, PurePosixPath
import platform
import re
import shutil
import stat
import tempfile
import zipfile


CLOSURE_SHA256 = "e893fa62304129307770b09d7e6fdcdcbba61b4c4143e0ccbfb787d286fe70d5"
FROZEN_INPUTS_SHA256 = "2fb669cad77f9e773db16c7340af3fc8f6f331fb0c5dcbfd07b8cc82557479dd"
MAX_ARCHIVE_BYTES = 128 * 1024 * 1024
TABLES = ("overall", "monthly", "per_class_month", "confusion_month",
          "confusion_overall", "paired_bootstrap", "decisions",
          "event_diagnostics", "predictions", "summary", "deviations")
OUTER_MEMBERS = {
    "frozen-inputs.zip", "new/evaluator_lock.json", "new/rule/rule_predictions.csv",
    "new/rule/rule_run.json", "new/rule/predictions_with_rule.csv",
    "new/results/summary.json", "new/rule-evidence.zip",
    "original-evidence.zip", "manifest.json", "verification.json",
} | {f"new/results/{name}.csv" for name in TABLES if name not in ("summary", "deviations")}
OUTER_MEMBERS |= {"new/results/deviations.json"}
LOCKED_RUNTIME = {"python": "3.13.3", "numpy": "2.3.3", "pandas": "2.3.3"}


def _safe_name(name: str) -> str:
    parts = PurePosixPath(name).parts
    if (not name or "\\" in name or ":" in name or name.startswith("/")
            or any(part in ("", ".", "..") for part in name.split("/"))
            or any(part.rstrip(" .") != part for part in parts)
            or any(re.fullmatch(r"(?i)(con|prn|aux|nul|com[1-9]|lpt[1-9])(\..*)?", part)
                   for part in parts)):
        raise ValueError(f"unsafe archive member: {name!r}")
    return name


def read_checked_zip(source: Path | bytes, expected_sha256: str | None = None) -> dict[str, bytes]:
    """Read a fully checksummed ZIP without extracting archive-controlled paths."""
    raw = Path(source).read_bytes() if isinstance(source, Path) else source
    if expected_sha256 and hashlib.sha256(raw).hexdigest() != expected_sha256:
        raise ValueError("archive SHA-256 mismatch")
    payload: dict[str, bytes] = {}
    seen: set[str] = set()
    total = 0
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        for item in archive.infolist():
            name = _safe_name(item.filename)
            portable = name.casefold()
            mode = item.external_attr >> 16
            if portable in seen or item.is_dir():
                raise ValueError("duplicate/case-colliding member or unexpected directory")
            if stat.S_IFMT(mode) not in (0, stat.S_IFREG):
                raise ValueError("archive contains a non-regular file")
            total += item.file_size
            if total > MAX_ARCHIVE_BYTES or item.flag_bits & 1:
                raise ValueError("archive exceeds size limit or is encrypted")
            seen.add(portable)
            payload[name] = archive.read(item)
    sums = payload.get("SHA256SUMS.txt")
    if sums is None:
        raise ValueError("archive lacks SHA256SUMS.txt")
    declared: dict[str, str] = {}
    for line in sums.decode("utf-8").splitlines():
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
    if any(hashlib.sha256(payload[name]).hexdigest() != checksum
           for name, checksum in declared.items()):
        raise ValueError("payload SHA-256 mismatch")
    manifest = json.loads(payload.get("manifest.json", b"{}").decode("utf-8"))
    if manifest.get("files_sha256") != {name: digest for name, digest in declared.items()
                                        if name != "manifest.json"}:
        raise ValueError("manifest differs from checksum inventory")
    return payload


def validate_closure(payload: dict[str, bytes]) -> dict:
    """Validate closure identity and require its prior verification receipts."""
    if not OUTER_MEMBERS <= set(payload):
        raise ValueError("closure package lacks required rule/evaluation evidence")
    inventory = json.loads(payload["manifest.json"].decode("utf-8"))["files_sha256"]
    if (inventory.get("original-evidence.zip")
            != hashlib.sha256(payload["original-evidence.zip"]).hexdigest()
            or inventory.get("new/rule-evidence.zip")
            != hashlib.sha256(payload["new/rule-evidence.zip"]).hexdigest()):
        raise ValueError("closure manifest does not bind the original and rule evidence")
    verification = json.loads(payload["verification.json"].decode("utf-8"))
    comparisons = verification.get("new_vs_original_numeric_tables", {})
    if (verification.get("status") != "complete_verified"
            or verification.get("scientific_verdict") != "fail"
            or not verification.get("original_replay_all_match")
            or not verification.get("new_replay_all_match")
            or not comparisons or not all(comparisons.values())):
        raise ValueError("closure verification receipt is incomplete or changed")
    summary = json.loads(payload["new/results/summary.json"].decode("utf-8"))
    if (summary.get("status") != "fail" or summary.get("samples") != 1757
            or summary.get("rule") != "history_conditional_lr_v1"
            or summary.get("rule_rows") != 5271 or summary.get("seeds") != [42, 43, 44]
            or summary.get("draws") != 2000 or summary.get("block_months") != 3
            or summary.get("bootstrap_seed") != 2026):
        raise ValueError("locked scientific result differs from the delivered result")
    frozen_hash = inventory.get("frozen-inputs.zip")
    if frozen_hash != FROZEN_INPUTS_SHA256:
        raise ValueError("frozen input archive hash differs from the locked package")
    return verification


def verify_runtime(actual: dict[str, str] | None = None) -> dict[str, str]:
    """Require the exact interpreter and numerical libraries recorded by the lock."""
    if actual is None:
        actual = {"python": platform.python_version()}
        for package in ("numpy", "pandas"):
            try:
                actual[package] = metadata.version(package)
            except metadata.PackageNotFoundError:
                actual[package] = "missing"
    if actual != LOCKED_RUNTIME:
        details = ", ".join(f"{key}={actual.get(key, 'missing')}" for key in LOCKED_RUNTIME)
        expected = ", ".join(f"{key}={value}" for key, value in LOCKED_RUNTIME.items())
        raise ValueError(f"locked runtime required ({expected}); found ({details})")
    return actual


def _write_file(root: Path, name: str, content: bytes) -> None:
    target = root.joinpath(*PurePosixPath(_safe_name(name)).parts)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(content)


def _write_output_inventory(root: Path) -> None:
    files = {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
             for p in sorted(root.rglob("*")) if p.is_file()
             and p.name not in ("manifest.json", "SHA256SUMS.txt")}
    (root / "manifest.json").write_text(json.dumps({"files_sha256": files}, indent=2,
        sort_keys=True) + "\n", encoding="utf-8")
    checksums = dict(files)
    manifest_bytes = (root / "manifest.json").read_bytes()
    checksums["manifest.json"] = hashlib.sha256(manifest_bytes).hexdigest()
    (root / "SHA256SUMS.txt").write_text("".join(
        f"{value}  {name}\n" for name, value in sorted(checksums.items())), encoding="utf-8")


def replay_closure(bundle: Path, output: Path, root: Path) -> dict:
    """Reapply the fixed rule, reevaluate and compare with the locked results."""
    bundle, output, root = Path(bundle), Path(output), Path(root).resolve()
    if output.exists():
        raise FileExistsError(f"output already exists: {output}")
    payload = read_checked_zip(bundle, CLOSURE_SHA256)
    validate_closure(payload)
    verify_runtime()

    from reddit_sna.evaluation.history_rule import PROTOCOL_SHA256, write_rule_predictions

    output.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=f".{output.name}-", dir=output.parent))
    try:
        with tempfile.TemporaryDirectory(prefix="history-rule-inputs-") as temporary:
            work = Path(temporary)
            frozen = read_checked_zip(payload["frozen-inputs.zip"], FROZEN_INPUTS_SHA256)
            needed = ["protocol.json", "predictions_all_cohorts.csv"]
            needed.extend(f"{cohort}/features.csv" for cohort in
                          ("college-admissions-001", "hockey-community-001"))
            if any(name not in frozen for name in needed):
                raise ValueError("frozen input package lacks rule inputs")
            for name in needed:
                _write_file(work / "package", name, frozen[name])
            generated_rule = staging / "rule"
            generated = write_rule_predictions(work / "package",
                work / "package/predictions_all_cohorts.csv", generated_rule, PROTOCOL_SHA256)
            if ((generated_rule / "rule_predictions.csv").read_bytes()
                    != payload["new/rule/rule_predictions.csv"]):
                raise ValueError("reapplied rule predictions differ from the locked export")
            if ((generated_rule / "predictions_with_rule.csv").read_bytes()
                    != payload["new/rule/predictions_with_rule.csv"]):
                raise ValueError("combined rule prediction export differs from the locked export")
            archived_run = json.loads(payload["new/rule/rule_run.json"].decode("utf-8"))
            if generated != archived_run:
                raise ValueError("reapplied rule run record differs from the locked record")

            lock_path = work / "evaluator_lock.json"
            lock_path.write_bytes(payload["new/evaluator_lock.json"])
            frozen_path = _write_frozen_copy(work, payload["frozen-inputs.zip"])
            producer_path = generated_rule / "rule_run.json"
            results = staging / "results"
            from reddit_sna.evaluation import core_rule_acceptance as acceptance
            result_summary = acceptance.evaluate(root, frozen_path,
                lock_path, hashlib.sha256(lock_path.read_bytes()).hexdigest(),
                generated_rule / "rule_predictions.csv", producer_path, results)

        comparisons = {}
        comparisons["combined_predictions"] = True
        for name in TABLES:
            actual = staging / "results" / f"{name}.csv"
            expected = payload.get(f"new/results/{name}.csv")
            if expected is None:
                raise ValueError(f"locked result table missing: {name}")
            comparisons[name] = actual.read_bytes() == expected
        comparisons["rule_predictions"] = True
        if not all(comparisons.values()):
            raise ValueError("replayed rule results differ from the locked result package")
        if result_summary.get("status") != "fail":
            raise ValueError("replay changed the locked scientific verdict")
        report = dict(status="replay_pass", bundle_sha256=CLOSURE_SHA256,
            frozen_inputs_sha256=FROZEN_INPUTS_SHA256,
            rule_predictions_sha256=hashlib.sha256(
                (staging / "rule/rule_predictions.csv").read_bytes()).hexdigest(),
            samples=result_summary["samples"], rule_rows=result_summary["rule_rows"],
            seeds=result_summary["seeds"], scientific_verdict=result_summary["status"],
            retained_method="hier_lr_dynamic", comparisons=comparisons)
        (staging / "replay.json").write_text(json.dumps(report, indent=2, sort_keys=True)
                                             + "\n", encoding="utf-8")
        _write_output_inventory(staging)
        if output.exists():
            raise FileExistsError(f"output already exists: {output}")
        os.replace(staging, output)
        return report
    except BaseException:
        shutil.rmtree(staging, ignore_errors=True)
        raise


def _write_frozen_copy(work: Path, content: bytes) -> Path:
    path = work / "frozen-inputs.zip"
    path.write_bytes(content)
    return path
