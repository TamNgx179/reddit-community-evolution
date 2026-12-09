
#!/usr/bin/env python3
"""Replay Anh's locked evaluation and compare it with the Week 7 tables."""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"

if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from reddit_sna.evaluation.locked_metrics import (  # noqa: E402
    validate_predictions,
    write_evaluation,
)

TABLES = (
    "confusion_month.csv",
    "confusion_overall.csv",
    "monthly.csv",
    "overall.csv",
    "paired_bootstrap.csv",
    "per_class_month.csv",
)

KEY_COLUMNS = {
    "confusion_month.csv": [
        "cohort", "model", "seed", "label_month", "y_true", "y_pred"
    ],
    "confusion_overall.csv": [
        "cohort", "model", "seed", "y_true", "y_pred"
    ],
    "monthly.csv": ["cohort", "model", "seed", "label_month"],
    "overall.csv": ["cohort", "model", "seed"],
    "paired_bootstrap.csv": ["cohort", "model_a", "model_b"],
    "per_class_month.csv": [
        "cohort", "model", "seed", "label_month", "label"
    ],
}

RTOL = 1e-10
ATOL = 1e-12


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()

def normalized_sha256_file(path: Path) -> str:
    """Hash file content after normalizing line endings to LF."""
    content = path.read_bytes()
    normalized = content.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    return hashlib.sha256(normalized).hexdigest()


def compare_tables(
    generated_path: Path,
    baseline_path: Path,
    table_name: str,
) -> dict:
    result = {
        "table": table_name,
        "status": "DIFFER",
        "generated_rows": None,
        "baseline_rows": None,
        "max_abs_numeric_difference": None,
        "details": "",
    }

    if not generated_path.is_file():
        result.update(status="MISSING", details="Generated table is missing")
        return result

    if not baseline_path.is_file():
        result.update(status="MISSING", details="Baseline table is missing")
        return result

    generated = pd.read_csv(generated_path)
    baseline = pd.read_csv(baseline_path)

    result["generated_rows"] = len(generated)
    result["baseline_rows"] = len(baseline)

    if list(generated.columns) != list(baseline.columns):
        result["details"] = (
            f"Column mismatch: generated={list(generated.columns)}, "
            f"baseline={list(baseline.columns)}"
        )
        return result

    if generated.shape != baseline.shape:
        result["details"] = (
            f"Shape mismatch: generated={generated.shape}, "
            f"baseline={baseline.shape}"
        )
        return result

    keys = KEY_COLUMNS[table_name]
    generated = generated.sort_values(keys).reset_index(drop=True)
    baseline = baseline.sort_values(keys).reset_index(drop=True)

    if not generated[keys].equals(baseline[keys]):
        result["details"] = "Row keys or row ordering after sorting differ"
        return result

    if generated.equals(baseline):
        result.update(status="MATCH", details="Exact DataFrame match")
        result["max_abs_numeric_difference"] = 0.0
        return result

    numeric_columns = [
        column
        for column in generated.columns
        if pd.api.types.is_numeric_dtype(generated[column])
        and pd.api.types.is_numeric_dtype(baseline[column])
    ]

    max_difference = 0.0
    numeric_match = True

    for column in numeric_columns:
        left = generated[column].to_numpy(dtype=float)
        right = baseline[column].to_numpy(dtype=float)

        if len(left):
            differences = np.abs(left - right)
            finite = differences[np.isfinite(differences)]
            if len(finite):
                max_difference = max(max_difference, float(finite.max()))

        if not np.allclose(
            left, right, rtol=RTOL, atol=ATOL, equal_nan=True
        ):
            numeric_match = False

    non_numeric_columns = [
        column for column in generated.columns
        if column not in numeric_columns
    ]
    non_numeric_match = all(
        generated[column].equals(baseline[column])
        for column in non_numeric_columns
    )

    result["max_abs_numeric_difference"] = max_difference

    if numeric_match and non_numeric_match:
        result.update(
            status="MATCH_WITH_TOLERANCE",
            details=f"Values match within rtol={RTOL}, atol={ATOL}",
        )
    else:
        result["details"] = "One or more values differ beyond tolerance"

    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--predictions",
        required=True,
        help="Path to the saved predictions CSV",
    )
    parser.add_argument(
        "--baseline-dir",
        required=True,
        help="Directory containing the six Week 7 evaluation CSVs",
    )
    parser.add_argument(
        "--output",
        required=True,
        help="New output directory; must not already exist",
    )
    args = parser.parse_args()

    predictions_path = Path(args.predictions).resolve()
    baseline_dir = Path(args.baseline_dir).resolve()
    output_dir = Path(args.output).resolve()

    if not predictions_path.is_file():
        parser.error(f"Predictions file not found: {predictions_path}")

    if not baseline_dir.is_dir():
        parser.error(f"Baseline directory not found: {baseline_dir}")

    if output_dir.exists():
        parser.error(f"Output directory already exists: {output_dir}")

    for name in TABLES:
        if not (baseline_dir / name).is_file():
            parser.error(f"Missing baseline table: {baseline_dir / name}")

    # Validate input before creating any output.
    predictions = pd.read_csv(predictions_path)
    validate_predictions(predictions)

    output_dir.mkdir(parents=True)
    evaluation_dir = output_dir / "evaluation_results"

    log_lines = [
        "Anh locked evaluation replay",
        f"Started UTC: {datetime.now(timezone.utc).isoformat()}",
        f"Predictions: {predictions_path}",
        f"Baseline: {baseline_dir}",
        "draws=2000, block_length=3, seed=2026",
        f"Prediction rows: {len(predictions)}",
    ]

    # write_evaluation uses the locked evaluator defaults:
    # 2000 draws, block length 3, seed 2026.
    write_evaluation(
        predictions_path,
        evaluation_dir,
        draws=2000,
        block_length=3,
        seed=2026,
    )
    comparisons = [
        compare_tables(
            evaluation_dir / name,
            baseline_dir / name,
            name,
        )
        for name in TABLES
    ]

    comparison_path = output_dir / "comparison.csv"
    pd.DataFrame(comparisons).to_csv(comparison_path, index=False)

    paired = pd.read_csv(evaluation_dir / "paired_bootstrap.csv")
    config_ok = (
        not paired.empty
        and (paired["draws"] == 2000).all()
        and (paired["block_length_months"] == 3).all()
        and (paired["bootstrap_seed"] == 2026).all()
    )

    output_hashes = {
        name: sha256_file(evaluation_dir / name)
        for name in TABLES
    }

    baseline_hashes = {
        name: sha256_file(baseline_dir / name)
        for name in TABLES
    }

    evaluator_path = (
        SRC / "reddit_sna" / "evaluation" / "locked_metrics.py"
    )
    test_path = ROOT / "tests" / "unit" / "test_locked_evaluation.py"

    manifest = {
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "protocol": {
            "draws": 2000,
            "block_length_months": 3,
            "bootstrap_seed": 2026,
            "rtol": RTOL,
            "atol": ATOL,
        },
        "input": {
            "path": str(predictions_path),
            "sha256": sha256_file(predictions_path),
            "rows": len(predictions),
            "columns": list(predictions.columns),
        },
        "baseline": {
            "directory": str(baseline_dir),
            "sha256": baseline_hashes,
        },
        "environment": {
            "python": platform.python_version(),
            "pandas": pd.__version__,
            "numpy": np.__version__,
            "platform": platform.platform(),
        },
        "code": {
            "evaluator": {
                "path": str(evaluator_path.relative_to(ROOT)),
                "sha256": sha256_file(evaluator_path),
		"normalized_sha256": normalized_sha256_file(evaluator_path),
            },
            "test": {
                "path": str(test_path.relative_to(ROOT)),
                "sha256": sha256_file(test_path),
            },
            "runner": {
                "path": str(Path(__file__).resolve().relative_to(ROOT)),
                "sha256": sha256_file(Path(__file__).resolve()),
            },
        },
        "outputs": output_hashes,
        "comparisons": comparisons,
        "configuration_verified": bool(config_ok),
    }

    manifest_path = output_dir / "manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    log_lines.extend(
        f"{item['table']}: {item['status']} "
        f"(generated={item['generated_rows']}, "
        f"baseline={item['baseline_rows']})"
        for item in comparisons
    )
    log_lines.append(f"Configuration verified: {config_ok}")
    log_lines.append(
        f"Finished UTC: {datetime.now(timezone.utc).isoformat()}"
    )

    (output_dir / "replay.log").write_text(
        "\n".join(log_lines) + "\n",
        encoding="utf-8",
    )

    print("\n".join(log_lines))
    print(f"\nManifest: {manifest_path}")
    print(f"Comparison: {comparison_path}")

    if not config_ok or any(
        item["status"] not in ("MATCH", "MATCH_WITH_TOLERANCE")
        for item in comparisons
    ):
        raise SystemExit(1)


if __name__ == "__main__":
    main()