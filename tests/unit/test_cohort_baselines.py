"""Unit tests for Tram's cohort baseline preparation and model evaluation."""

from __future__ import annotations

import hashlib
import json
import logging
from pathlib import Path
import sys
import unittest
import zipfile

import numpy as np
import pandas as pd

from reddit_sna.evaluation.locked_metrics import LABELS, validate_predictions

SCRIPTS_DIR = Path(__file__).resolve().parents[2] / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from build_cohort_baseline_predictions import audit_sample_alignment  # noqa: E402

OUTPUT_DIR = Path("reports/tables/history_rule_baselines_20261130")


class TestCohortBaselines(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.output_dir = OUTPUT_DIR
        cls.cases_path = cls.output_dir / "cohort_cases.csv"
        cls.config_path = cls.output_dir / "locked_configuration.json"
        cls.preds_path = cls.output_dir / "predictions_cohort_baselines.csv"
        cls.audit_path = cls.output_dir / "sample_key_alignment_audit.log"
        cls.sums_path = cls.output_dir / "SHA256SUMS.txt"

    def test_output_files_exist(self):
        for p in (self.cases_path, self.config_path, self.preds_path, self.audit_path, self.sums_path):
            self.assertTrue(p.exists(), f"Missing expected output file: {p}")

    def test_case_table_uniqueness_and_counts(self):
        df = pd.read_csv(self.cases_path)
        self.assertEqual(len(df), 1757, "Combined case table must have exactly 1,757 cases")
        counts = df["cohort"].value_counts().to_dict()
        self.assertEqual(counts.get("college-admissions-001"), 843)
        self.assertEqual(counts.get("hockey-community-001"), 914)

        keys = ["cohort", "reference_id", "feature_month", "community_id", "label_month", "label_reference_id"]
        self.assertEqual(len(df), len(df.drop_duplicates(keys)), "Case keys must be strictly unique")
        self.assertFalse(df["y_true"].isna().any(), "y_true ground truth must not contain nulls")

    def test_locked_configuration_structure(self):
        with open(self.config_path, "r", encoding="utf-8") as f:
            cfg = json.load(f)
        self.assertEqual(cfg["protocol_id"], "history-rule-recheck-20261130-v1")
        self.assertEqual(cfg["seeds"], [42, 43, 44])
        self.assertEqual(cfg["cohorts"], ["college-admissions-001", "hockey-community-001"])
        expected_models = {
            "B1_majority",
            "B1_persistence",
            "flat_lr_dynamic",
            "hier_hgb_static",
            "hier_hgb_dynamic",
            "hier_lr_dynamic",
            "A_no_dynamics_matched",
        }
        self.assertTrue(expected_models.issubset(set(cfg["model_definitions"].keys())))

    def test_predictions_schema_and_validation(self):
        df = pd.read_csv(self.preds_path)
        expected_n = 1757 * 7 * 3
        self.assertEqual(len(df), expected_n, f"Expected {expected_n} prediction rows, got {len(df)}")

        # Validate with locked evaluator contract
        validated = validate_predictions(df)
        self.assertEqual(len(validated), expected_n)

        # Check probabilities
        sample_probs = [json.loads(p) for p in df["probabilities"].iloc[:100]]
        for pvec in sample_probs:
            self.assertEqual(len(pvec), 6)
            self.assertTrue(np.all(np.array(pvec) >= 0.0))
            self.assertAlmostEqual(sum(pvec), 1.0, places=5)

    def test_reproduction_of_archived_predictions(self):
        df_new = pd.read_csv(self.preds_path)
        handoff_preds_path = Path("artifacts/handoff/history-rule-recheck-20261130-v1/predictions_all_cohorts.csv")
        if handoff_preds_path.exists():
            df_archived = pd.read_csv(handoff_preds_path)
        else:
            zip_path = Path("handoffs/history-rule-recheck-20261130-v1/history-rule-recheck-20261130-v1.zip")
            self.assertTrue(zip_path.exists(), f"Missing both {handoff_preds_path} and {zip_path}")
            with zipfile.ZipFile(zip_path) as zf:
                df_archived = pd.read_csv(zf.open("predictions_all_cohorts.csv"))

        key_cols = ["cohort", "reference_id", "feature_month", "community_id", "label_month", "label_reference_id", "model", "seed"]
        merged = pd.merge(df_new, df_archived, on=key_cols, suffixes=("_new", "_archived"))

        for model in ("hier_lr_dynamic", "hier_hgb_dynamic", "A_no_dynamics_matched"):
            sub = merged[merged["model"] == model]
            self.assertGreater(len(sub), 0)
            mismatch_rate = (sub["y_pred_new"] != sub["y_pred_archived"]).mean()
            self.assertEqual(mismatch_rate, 0.0, f"Model {model} must reproduce archived predictions with 0 mismatch")

    def test_sha256_checksums_match(self):
        with open(self.sums_path, "r", encoding="utf-8") as f:
            lines = [l.strip() for l in f if l.strip()]

        for line in lines:
            expected_hash, rel_name = line.split("  ")
            target_path = self.output_dir / rel_name
            self.assertTrue(target_path.exists(), f"File {rel_name} listed in checksums does not exist")
            actual_hash = hashlib.sha256(target_path.read_bytes()).hexdigest().lower()
            self.assertEqual(actual_hash, expected_hash.lower(), f"SHA-256 mismatch for {rel_name}")


class TestSampleKeyValidationNegativeCases(unittest.TestCase):
    """Negative tests ensuring duplicate, missing, and mismatched sample keys/labels fail."""

    def setUp(self):
        self.logger = logging.getLogger("test_sample_key_negative")
        self.logger.handlers = [logging.NullHandler()]
        self.cases_df = pd.DataFrame(
            [
                {
                    "cohort": "college-admissions-001",
                    "reference_id": "ref-1",
                    "feature_month": "2017-01",
                    "community_id": "c1",
                    "label_month": "2017-02",
                    "label_reference_id": "lref-1",
                    "y_true": "dissolve",
                },
                {
                    "cohort": "college-admissions-001",
                    "reference_id": "ref-1",
                    "feature_month": "2017-02",
                    "community_id": "c2",
                    "label_month": "2017-03",
                    "label_reference_id": "lref-1",
                    "y_true": "grow",
                },
            ]
        )
        rows = []
        for model in ("hier_lr_dynamic", "hier_hgb_dynamic"):
            for _, c in self.cases_df.iterrows():
                rows.append(
                    {
                        "cohort": c["cohort"],
                        "reference_id": c["reference_id"],
                        "feature_month": c["feature_month"],
                        "community_id": c["community_id"],
                        "label_month": c["label_month"],
                        "label_reference_id": c["label_reference_id"],
                        "model": model,
                        "seed": 42,
                        "y_true": c["y_true"],
                        "y_pred": c["y_true"],
                    }
                )
        self.preds_df = pd.DataFrame(rows)

    def test_valid_fixture_passes_audit(self):
        result = audit_sample_alignment(self.cases_df, self.preds_df, self.logger)
        self.assertEqual(result["status"], "PASS")

    def test_duplicate_sample_keys_fail_audit(self):
        dup_cases = pd.concat([self.cases_df, self.cases_df.iloc[[0]]], ignore_index=True)
        dup_preds = pd.concat([self.preds_df, self.preds_df.iloc[[0]]], ignore_index=True)
        result = audit_sample_alignment(dup_cases, dup_preds, self.logger)
        self.assertEqual(result["status"], "FAIL")
        self.assertTrue(result["checks"]["college-admissions-001_key_uniqueness"]["has_duplicates"])
        with self.assertRaises(ValueError):
            validate_predictions(dup_preds)

    def test_missing_sample_keys_fail_audit(self):
        # Drop 1 key from hier_hgb_dynamic only
        missing_preds = self.preds_df.iloc[:-1].copy()
        result = audit_sample_alignment(self.cases_df, missing_preds, self.logger)
        self.assertEqual(result["status"], "FAIL")
        self.assertIn("hier_hgb_dynamic_seed42", result["checks"]["college-admissions-001_misaligned_slices"])
        with self.assertRaises(ValueError):
            validate_predictions(missing_preds)

    def test_label_mismatch_across_models_fails_audit(self):
        # Flip y_true on 1 row of hier_hgb_dynamic
        mismatch_preds = self.preds_df.copy()
        idx = mismatch_preds[mismatch_preds["model"] == "hier_hgb_dynamic"].index[0]
        mismatch_preds.loc[idx, "y_true"] = "shrink"
        result = audit_sample_alignment(self.cases_df, mismatch_preds, self.logger)
        self.assertEqual(result["status"], "FAIL")
        self.assertFalse(result["checks"]["college-admissions-001_truth_consistency"])
        with self.assertRaises(ValueError):
            validate_predictions(mismatch_preds)


if __name__ == "__main__":
    unittest.main()
