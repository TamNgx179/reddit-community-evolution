"""Unit tests for Tram's Week 7 paired correctness, wins/losses,
grow/merge->dissolve analysis, representative cases, and independent reconciliation.
"""

from __future__ import annotations

import hashlib
from pathlib import Path
import unittest

import pandas as pd

from reddit_sna.evaluation.cohort_paired_analysis import (
    ALL_MODELS,
    KEY_COLUMNS,
    independent_six_class_macro_f1,
)

OUTPUT_DIR = Path("reports/tables/tram_cohort_paired_analysis_20261206")


class TestCohortPairedAnalysis(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out_dir = OUTPUT_DIR
        cls.per_case = pd.read_csv(cls.out_dir / "per_case_correctness_all_models.csv")
        cls.wins_losses = pd.read_csv(cls.out_dir / "paired_wins_losses_by_seed.csv")
        cls.gm_summary = pd.read_csv(cls.out_dir / "grow_merge_to_dissolve_summary.csv")
        cls.gm_cases = pd.read_csv(cls.out_dir / "grow_merge_to_dissolve_cases.csv")
        cls.rep_cases = pd.read_csv(cls.out_dir / "representative_12_cases.csv")
        cls.reconcil = pd.read_csv(cls.out_dir / "independent_macro_f1_reconciliation.csv")

    def test_per_case_correctness_completeness_and_seeds_unpooled(self):
        # 1757 cases x 3 seeds = 5271 rows
        self.assertEqual(len(self.per_case), 5271)
        self.assertEqual(sorted(self.per_case["seed"].unique().tolist()), [42, 43, 44])
        self.assertFalse(self.per_case.duplicated([*KEY_COLUMNS, "seed"]).any())
        for model in ALL_MODELS:
            self.assertIn(f"{model}_pred", self.per_case.columns)
            self.assertIn(f"{model}_correct", self.per_case.columns)

    def test_paired_wins_losses_conservation(self):
        # 2 cohorts x 3 seeds x 6 comparators = 36 rows
        self.assertEqual(len(self.wins_losses), 36)
        for _, row in self.wins_losses.iterrows():
            total = (
                row["both_correct"]
                + row["lr_only_correct_wins"]
                + row["comp_only_correct_losses"]
                + row["both_wrong"]
            )
            self.assertEqual(total, row["n_cases"])
            self.assertEqual(
                row["net_wins"],
                row["lr_only_correct_wins"] - row["comp_only_correct_losses"],
            )
            self.assertEqual(
                row["disagreement_cases"],
                row["lr_only_correct_wins"] + row["comp_only_correct_losses"],
            )

    def test_grow_merge_to_dissolve_accounting(self):
        for _, row in self.gm_summary.iterrows():
            self.assertEqual(
                row["correct_count"] + row["predicted_dissolve_count"] + row["other_error_count"],
                row["support"],
            )
        # 52 grow/merge cases x 3 seeds = 156 rows
        self.assertEqual(len(self.gm_cases), 156)

    def test_representative_cases_within_10_to_12_and_unique(self):
        self.assertGreaterEqual(len(self.rep_cases), 10)
        self.assertLessEqual(len(self.rep_cases), 12)
        self.assertFalse(self.rep_cases.duplicated(list(KEY_COLUMNS)).any())
        self.assertTrue((self.out_dir / "REPRESENTATIVE_CASES_NOTES.md").exists())

    def test_independent_macro_f1_with_absent_classes(self):
        f1, per_cls = independent_six_class_macro_f1(
            ["dissolve", "dissolve", "grow"],
            ["dissolve", "dissolve", "dissolve"],
        )
        # dissolve F1 = 2*(2/3)*1 / (2/3 + 1) = 4/5 = 0.8; all other 5 classes = 0.0 -> 0.8 / 6
        self.assertAlmostEqual(f1, 0.8 / 6.0, places=12)
        self.assertEqual(per_cls["split"]["support"], 0)
        self.assertEqual(per_cls["split"]["f1"], 0.0)

    def test_independent_reconciliation_matches_anh(self):
        self.assertEqual(len(self.reconcil), 7)
        self.assertTrue(self.reconcil["reconciled"].all())
        self.assertTrue((self.reconcil["abs_diff"] < 1e-12).all())

    def test_sha256_checksums_match(self):
        sums_path = self.out_dir / "SHA256SUMS.txt"
        self.assertTrue(sums_path.exists())
        for line in sums_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            expected, fname = line.split("  ")
            actual = hashlib.sha256((self.out_dir / fname).read_bytes()).hexdigest().lower()
            self.assertEqual(actual, expected.lower(), f"Checksum mismatch for {fname}")


if __name__ == "__main__":
    unittest.main()
