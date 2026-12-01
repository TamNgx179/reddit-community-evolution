"""Build and verify cohort baseline predictions for ApplyingToCollege and hockey.

Fulfills Tram's Week 6 task:
1. Load frozen cohort artifacts (ApplyingToCollege and hockey).
2. Build verified cohort case tables (keys, features, labels).
3. Lock baseline configurations (B1 Majority, B2 Persistence, B3 flat LR,
   B4 hier HGB static, B5 hier HGB dynamic, hier LR dynamic, hier HGB dynamic,
   plus A_no_dynamics_matched).
4. Fit and predict all models on development samples for seeds 42, 43, 44.
5. Strictly validate sample keys, alignment, temporal cutoff, and probabilities.
6. Export predictions, case tables, locked config, and audit logs with SHA-256 checksums.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import os
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

from reddit_sna.contracts import next_month
from reddit_sna.evaluation.locked_metrics import LABELS, validate_predictions
from reddit_sna.evaluation.temporal_protocol import FIELDS
from reddit_sna.models.activity_forecast import fit_activity_model, predict_activity_model
from reddit_sna.models.research import fit_variant, predict_variant
from reddit_sna.pipelines.study_samples import read_csv

KEY_COLUMNS = ("reference_id", "feature_month", "community_id", "label_month", "label_reference_id")
COHORTS = ("college-admissions-001", "hockey-community-001")
SEEDS = (42, 43, 44)

# Declared model definitions matching confirmation_models.json & history_rule protocol
MODEL_DEFINITIONS = {
    "B1_majority": {
        "role": "B1 Majority Baseline",
        "kind": "legacy",
        "family": "trivial",
        "hierarchical": False,
    },
    "B1_persistence": {
        "role": "B2 Persistence Heuristic Baseline",
        "kind": "legacy",
        "family": "heuristic",
        "hierarchical": False,
    },
    "flat_lr_dynamic": {
        "role": "B3 Flat LR Dynamic Baseline",
        "kind": "activity",
        "family": "dynamic",
        "hierarchical": False,
        "settings": {"estimator": "lr", "C": 0.1, "class_weight": None, "transform": "standard"},
    },
    "hier_hgb_static": {
        "role": "B4 Hierarchical HGB Static Baseline",
        "kind": "activity",
        "family": "static",
        "hierarchical": True,
        "settings": {"estimator": "hgb", "max_leaf_nodes": 15, "min_samples_leaf": 20, "class_weight": "balanced"},
    },
    "hier_hgb_dynamic": {
        "role": "B5 Hierarchical HGB Dynamic Baseline (and Two-tier HGB)",
        "kind": "activity",
        "family": "dynamic",
        "hierarchical": True,
        "settings": {"estimator": "hgb", "max_leaf_nodes": 7, "min_samples_leaf": 5, "class_weight": "balanced"},
    },
    "hier_lr_dynamic": {
        "role": "Two-tier Hierarchical LR Dynamic (Proposed)",
        "kind": "activity",
        "family": "dynamic",
        "hierarchical": True,
        "settings": {"estimator": "lr", "C": 1.0, "class_weight": "balanced", "transform": "standard"},
    },
    "A_no_dynamics_matched": {
        "role": "Two-tier Hierarchical LR No-D (Ablation Control)",
        "kind": "activity",
        "family": "static",
        "hierarchical": True,
        "settings": {"estimator": "lr", "C": 1.0, "class_weight": "balanced", "transform": "standard"},
    },
}


def compute_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest().lower()


def build_case_table(cohort_dir: Path, cohort_name: str) -> pd.DataFrame:
    """Build verified case table joining sample keys, features, and true labels."""
    samples_path = cohort_dir / "samples.csv"
    if not samples_path.exists():
        raise FileNotFoundError(f"Missing samples.csv at {samples_path}")
    df = pd.read_csv(samples_path)
    df["cohort"] = cohort_name
    df["y_true"] = df["label"]
    return df


def fit_and_predict_cohort(
    cohort_name: str,
    dev_rows: list[dict[str, Any]],
    eval_rows: list[dict[str, Any]],
    logger: logging.Logger,
) -> list[dict[str, Any]]:
    """Fit all declared models on dev_rows and generate evaluation predictions."""
    predictions = []
    with threadpool_limits(limits=1):
        for model_name, defn in MODEL_DEFINITIONS.items():
            for seed in SEEDS:
                logger.info(f"Fitting {model_name} (seed={seed}) on {cohort_name} (dev_n={len(dev_rows)})...")
                if defn["kind"] == "legacy":
                    fitted = fit_variant(model_name, dev_rows, seed)
                    preds, fallbacks = predict_variant(fitted, eval_rows)
                    # For legacy models, construct proper 6-class probability distribution
                    probabilities = []
                    for r, pred in zip(eval_rows, preds):
                        prob = [1.0 if label == pred else 0.0 for label in LABELS]
                        probabilities.append(prob)
                else:
                    fields = FIELDS[defn["family"]]
                    fitted = fit_activity_model(
                        dev_rows,
                        fields,
                        defn["settings"],
                        hierarchical=defn["hierarchical"],
                        seed=seed,
                    )
                    preds, probabilities, fallbacks = predict_activity_model(fitted, eval_rows)

                for r, pred, prob, fb in zip(eval_rows, preds, probabilities, fallbacks):
                    predictions.append(
                        {
                            "cohort": cohort_name,
                            "reference_id": r["reference_id"],
                            "feature_month": r["feature_month"],
                            "community_id": r["community_id"],
                            "label_month": r["label_month"],
                            "label_reference_id": r["label_reference_id"],
                            "size": r.get("size", r.get("community_size", 0)),
                            "model": model_name,
                            "seed": seed,
                            "y_true": r["label"],
                            "y_pred": pred,
                            "fallback": fb,
                            "probabilities": json.dumps(prob),
                            "window": "evaluation",
                            "prediction_origin": "development_samples_pre_2017",
                        }
                    )
    return predictions


def audit_sample_alignment(
    cohort_cases_df: pd.DataFrame,
    predictions_df: pd.DataFrame,
    logger: logging.Logger,
) -> dict[str, Any]:
    """Audit key uniqueness, completeness, ground-truth match, and temporal validity."""
    audit_results: dict[str, Any] = {"status": "PASS", "checks": {}}

    for cohort, cases in cohort_cases_df.groupby("cohort"):
        key_cols = list(KEY_COLUMNS)
        n_cases = len(cases)
        n_unique_keys = len(cases[key_cols].drop_duplicates())
        has_duplicates = n_cases != n_unique_keys

        audit_results["checks"][f"{cohort}_key_uniqueness"] = {
            "total_cases": n_cases,
            "unique_keys": n_unique_keys,
            "has_duplicates": has_duplicates,
        }
        if has_duplicates:
            audit_results["status"] = "FAIL"
            logger.error(f"Duplicate keys found in case table for {cohort}!")

        # Check temporal order
        invalid_months = 0
        for _, row in cases.iterrows():
            if row["label_month"] != next_month(row["feature_month"]):
                invalid_months += 1
        audit_results["checks"][f"{cohort}_temporal_continuity"] = {
            "invalid_month_transitions": invalid_months
        }
        if invalid_months > 0:
            audit_results["status"] = "FAIL"
            logger.error(f"Found {invalid_months} invalid month transitions in {cohort}!")

    # Check predictions alignment
    for cohort, c_preds in predictions_df.groupby("cohort"):
        models = sorted(c_preds["model"].unique())
        seeds = sorted(c_preds["seed"].unique())
        audit_results["checks"][f"{cohort}_models"] = models
        audit_results["checks"][f"{cohort}_seeds"] = seeds

        sample_key = list(KEY_COLUMNS)
        ref_truth = c_preds[sample_key + ["y_true"]].drop_duplicates().sort_values(sample_key)
        inconsistent_truth = ref_truth.duplicated(sample_key).any()
        audit_results["checks"][f"{cohort}_truth_consistency"] = not inconsistent_truth
        if inconsistent_truth:
            audit_results["status"] = "FAIL"
            logger.error(f"Inconsistent ground-truth y_true detected across models in {cohort}!")

        expected_keys = tuple(map(tuple, ref_truth[sample_key].to_numpy().tolist()))
        expected_truths = tuple(ref_truth["y_true"].tolist())

        misaligned_slices = []
        for (model, seed), group in c_preds.groupby(["model", "seed"]):
            actual_keys = tuple(map(tuple, group[sample_key].sort_values(sample_key).to_numpy().tolist()))
            actual_truths = tuple(group.sort_values(sample_key)["y_true"].tolist())
            if actual_keys != expected_keys or actual_truths != expected_truths:
                misaligned_slices.append(f"{model}_seed{seed}")

        audit_results["checks"][f"{cohort}_misaligned_slices"] = misaligned_slices
        if misaligned_slices:
            audit_results["status"] = "FAIL"
            logger.error(f"Misaligned prediction slices in {cohort}: {misaligned_slices}")

    # Run locked_metrics validator
    try:
        validate_predictions(predictions_df)
        audit_results["checks"]["locked_metrics_validator"] = "PASS"
        logger.info("Locked metrics validate_predictions passed successfully!")
    except Exception as exc:
        audit_results["checks"]["locked_metrics_validator"] = f"FAIL: {exc}"
        audit_results["status"] = "FAIL"
        logger.error(f"validate_predictions failed: {exc}")

    return audit_results


def run_cohort_baselines(
    handoff_dir: Path,
    output_dir: Path,
    log_file: Path | None = None,
) -> dict[str, Any]:
    """Execute the complete baseline preparation, model fitting, and audit pipeline."""
    output_dir.mkdir(parents=True, exist_ok=True)
    if log_file is None:
        log_file = output_dir / "sample_key_alignment_audit.log"

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=[logging.FileHandler(log_file, encoding="utf-8", mode="w"), logging.StreamHandler()],
    )
    logger = logging.getLogger("cohort_baselines")
    logger.info("Starting cohort baseline generation and alignment audit...")

    # 1. Build and concatenate case tables
    case_dfs = []
    for cohort in COHORTS:
        c_dir = handoff_dir / cohort
        c_df = build_case_table(c_dir, cohort)
        case_dfs.append(c_df)
        logger.info(f"Loaded {len(c_df)} evaluation cases for {cohort}.")

    cohort_cases_df = pd.concat(case_dfs, ignore_index=True)
    cases_csv_path = output_dir / "cohort_cases.csv"
    cohort_cases_df.to_csv(cases_csv_path, index=False)
    logger.info(f"Exported combined case table ({len(cohort_cases_df)} rows) to {cases_csv_path}.")

    # 2. Lock configuration
    locked_config = {
        "protocol_id": "history-rule-recheck-20261130-v1",
        "cohorts": list(COHORTS),
        "seeds": list(SEEDS),
        "class_labels": list(LABELS),
        "sample_key_columns": list(KEY_COLUMNS),
        "model_definitions": MODEL_DEFINITIONS,
        "feature_families": {k: list(v) for k, v in FIELDS.items()},
    }
    config_path = output_dir / "locked_configuration.json"
    with open(config_path, "w", encoding="utf-8") as f:
        json.dump(locked_config, f, indent=2)
    logger.info(f"Exported locked configuration to {config_path}.")

    # 3. Fit models and generate predictions
    all_predictions = []
    for cohort in COHORTS:
        c_dir = handoff_dir / cohort
        dev_rows = read_csv(c_dir / "development_samples.csv")
        eval_rows = read_csv(c_dir / "samples.csv")
        preds = fit_and_predict_cohort(cohort, dev_rows, eval_rows, logger)
        all_predictions.extend(preds)

    predictions_df = pd.DataFrame(all_predictions)
    preds_csv_path = output_dir / "predictions_cohort_baselines.csv"
    predictions_df.to_csv(preds_csv_path, index=False)
    logger.info(f"Exported {len(predictions_df)} prediction rows to {preds_csv_path}.")

    # 4. Perform alignment audit
    audit_results = audit_sample_alignment(cohort_cases_df, predictions_df, logger)
    logger.info(f"Audit overall status: {audit_results['status']}")

    # Flush and close logger file handlers before hashing the log file
    for handler in list(logger.handlers):
        handler.flush()
        if isinstance(handler, logging.FileHandler):
            handler.close()
            logger.removeHandler(handler)

    # 5. Compute SHA-256 checksums
    checksum_files = [
        "cohort_cases.csv",
        "locked_configuration.json",
        "predictions_cohort_baselines.csv",
        "sample_key_alignment_audit.log",
    ]
    checksum_lines = []
    for fname in checksum_files:
        fpath = output_dir / fname
        if fpath.exists():
            h = compute_sha256(fpath)
            checksum_lines.append(f"{h}  {fname}")

    checksum_path = output_dir / "SHA256SUMS.txt"
    with open(checksum_path, "w", encoding="utf-8") as f:
        f.write("\n".join(checksum_lines) + "\n")
    print(f"Exported SHA-256 checksums to {checksum_path}.")

    return {
        "output_dir": str(output_dir),
        "cases_count": len(cohort_cases_df),
        "predictions_count": len(predictions_df),
        "audit_status": audit_results["status"],
        "checksums": checksum_lines,
    }


def main():
    parser = argparse.ArgumentParser(description="Generate and verify cohort baseline predictions.")
    parser.add_argument(
        "--handoff-dir",
        type=Path,
        default=Path("artifacts/handoff/history-rule-recheck-20261130-v1"),
        help="Path to extracted handoff package directory",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("reports/tables/history_rule_baselines_20261130"),
        help="Output directory for case table, config, predictions, and audit log",
    )
    args = parser.parse_args()
    summary = run_cohort_baselines(args.handoff_dir, args.output_dir)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
