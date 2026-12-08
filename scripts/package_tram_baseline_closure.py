"""Replay Week 6 baselines from locked configuration and package closure bundle.

Fulfills Tram's Week 8 (2026-12-13) closure task:
1. Extract and verify frozen handoff input ZIP.
2. Re-run baseline fitting and prediction from locked configuration into a clean directory.
3. Verify exact SHA-256 match against Week 6 outputs (cohort_cases.csv,
   locked_configuration.json, predictions_cohort_baselines.csv).
4. Package case table, locked configuration, predictions, audit log, and manifest
   into a self-contained ZIP bundle with SHA256SUMS.txt and baseline_replay.log.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import logging
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

import numpy as np
import pandas as pd

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from build_cohort_baseline_predictions import compute_sha256, run_cohort_baselines  # noqa: E402

EXPECTED_INPUT_ZIP_SHA256 = "2fb669cad77f9e773db16c7340af3fc8f6f331fb0c5dcbfd07b8cc82557479dd"
WEEK6_FILES_TO_MATCH = (
    "cohort_cases.csv",
    "locked_configuration.json",
    "predictions_cohort_baselines.csv",
)


def _git_head(repo_root: Path) -> str:
    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "HEAD"],
            cwd=repo_root,
            text=True,
            stderr=subprocess.DEVNULL,
        )
        return out.strip()
    except Exception:
        return "unknown"


def _parse_checksums(path: Path) -> dict[str, str]:
    mapping: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        digest, rel = line.split("  ", 1)
        mapping[rel] = digest.lower()
    return mapping


def run_closure_replay_and_package(
    repo_root: Path,
    output_dir: Path,
    work_dir: Path,
) -> dict[str, object]:
    repo_root = repo_root.resolve()
    output_dir = output_dir.resolve()
    work_dir = work_dir.resolve()

    if work_dir.exists():
        shutil.rmtree(work_dir)
    work_dir.mkdir(parents=True, exist_ok=True)
    output_dir.mkdir(parents=True, exist_ok=True)

    log_path = output_dir / "baseline_replay.log"
    logger = logging.getLogger("tram_baseline_closure")
    logger.handlers.clear()
    logger.setLevel(logging.INFO)
    fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
    fh = logging.FileHandler(log_path, mode="w", encoding="utf-8")
    fh.setFormatter(fmt)
    sh = logging.StreamHandler()
    sh.setFormatter(fmt)
    logger.addHandler(fh)
    logger.addHandler(sh)

    git_commit = _git_head(repo_root)
    logger.info(f"Starting Tram Week 8 baseline closure replay (git HEAD={git_commit})")
    logger.info(
        f"Runtime: python={sys.version.split()[0]}, numpy={np.__version__}, pandas={pd.__version__}"
    )

    # 1. Verify & extract frozen input handoff ZIP
    input_zip = repo_root / "handoffs/history-rule-recheck-20261130-v1/history-rule-recheck-20261130-v1.zip"
    if not input_zip.exists():
        raise FileNotFoundError(f"Missing frozen input ZIP: {input_zip}")
    actual_input_zip_hash = compute_sha256(input_zip)
    if actual_input_zip_hash != EXPECTED_INPUT_ZIP_SHA256:
        raise ValueError(
            f"Input ZIP SHA-256 mismatch: {actual_input_zip_hash} != {EXPECTED_INPUT_ZIP_SHA256}"
        )
    logger.info(f"Verified frozen input ZIP SHA-256: {actual_input_zip_hash}")

    extracted_inputs = work_dir / "inputs"
    with zipfile.ZipFile(input_zip, "r") as zf:
        zf.extractall(extracted_inputs)
    logger.info(f"Extracted frozen inputs to {extracted_inputs}")

    # 2. Re-run baseline pipeline from locked configuration
    replay_dir = work_dir / "replay_outputs"
    replay_summary = run_cohort_baselines(extracted_inputs, replay_dir)
    logger.info(
        f"Baseline replay finished: cases={replay_summary['cases_count']}, "
        f"predictions={replay_summary['predictions_count']}, audit={replay_summary['audit_status']}"
    )
    if replay_summary["audit_status"] != "PASS":
        raise RuntimeError("Baseline replay sample-key alignment audit failed!")

    # 3. Compare SHA-256 against Week 6 locked checksums
    week6_sums_path = repo_root / "reports/tables/history_rule_baselines_20261130/SHA256SUMS.txt"
    week6_hashes = _parse_checksums(week6_sums_path)

    hash_comparison: dict[str, dict[str, object]] = {}
    all_matched = True
    for fname in WEEK6_FILES_TO_MATCH:
        expected = week6_hashes[fname]
        actual = compute_sha256(replay_dir / fname)
        matched = actual == expected
        all_matched = all_matched and matched
        hash_comparison[fname] = {
            "week6_sha256": expected,
            "replay_sha256": actual,
            "matched": matched,
        }
        logger.info(f"Hash check [{fname}]: match={matched} ({actual})")

    if not all_matched:
        raise ValueError("One or more replayed baseline outputs do not match Week 6 SHA-256!")

    # 4. Build manifest.json
    bundle_files = [
        "cohort_cases.csv",
        "locked_configuration.json",
        "predictions_cohort_baselines.csv",
        "sample_key_alignment_audit.log",
    ]
    manifest = {
        "schema_version": 1,
        "package_id": "tram-baseline-closure-20261213",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "git_commit": git_commit,
        "runtime": {
            "python": sys.version.split()[0],
            "numpy": np.__version__,
            "pandas": pd.__version__,
        },
        "input_handoff_zip": {
            "path": "handoffs/history-rule-recheck-20261130-v1/history-rule-recheck-20261130-v1.zip",
            "sha256": actual_input_zip_hash,
        },
        "week6_hash_reconciliation": hash_comparison,
        "all_week6_hashes_matched": all_matched,
        "files": {
            fname: {
                "sha256": compute_sha256(replay_dir / fname),
                "bytes": (replay_dir / fname).stat().st_size,
            }
            for fname in bundle_files
        },
    }
    manifest_path = output_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    # 5. Package ZIP bundle
    bundle_zip_path = output_dir / "tram_baseline_closure_20261213.zip"
    inner_sums_lines = [
        f"{compute_sha256(replay_dir / fname)}  {fname}" for fname in bundle_files
    ]
    inner_sums_lines.append(f"{compute_sha256(manifest_path)}  manifest.json")
    inner_sums_path = replay_dir / "SHA256SUMS.txt"
    inner_sums_path.write_text("\n".join(inner_sums_lines) + "\n", encoding="utf-8")

    with zipfile.ZipFile(bundle_zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for fname in bundle_files:
            zf.write(replay_dir / fname, arcname=fname)
        zf.write(manifest_path, arcname="manifest.json")
        zf.write(inner_sums_path, arcname="SHA256SUMS.txt")

    logger.info(f"Packaged closure ZIP bundle at {bundle_zip_path}")

    # Close logger handlers before hashing baseline_replay.log
    for h in list(logger.handlers):
        h.flush()
        if isinstance(h, logging.FileHandler):
            h.close()
        logger.removeHandler(h)

    outer_files = [
        "tram_baseline_closure_20261213.zip",
        "manifest.json",
        "baseline_replay.log",
    ]
    outer_sums = [f"{compute_sha256(output_dir / f)}  {f}" for f in outer_files]
    (output_dir / "SHA256SUMS.txt").write_text("\n".join(outer_sums) + "\n", encoding="utf-8")

    return {
        "output_dir": str(output_dir),
        "bundle_zip": str(bundle_zip_path),
        "all_week6_hashes_matched": all_matched,
        "outer_checksums": outer_sums,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Replay and package Tram's Week 8 baseline closure.")
    parser.add_argument("--repo-root", type=Path, default=Path("."))
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("handoffs/tram-baseline-closure-20261213"),
    )
    parser.add_argument(
        "--work-dir",
        type=Path,
        default=Path("artifacts/acceptance/tram-baseline-replay-20261213"),
    )
    args = parser.parse_args()
    res = run_closure_replay_and_package(args.repo_root, args.output_dir, args.work_dir)
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
