"""Unit tests for Tram's cohort baseline preparation and model evaluation."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import unittest

import numpy as np
import pandas as pd

from reddit_sna.evaluation.locked_metrics import LABELS, validate_predictions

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
        df_archived = pd.read_csv(handoff_preds_path)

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


if __name__ == "__main__":
    unittest.main()
