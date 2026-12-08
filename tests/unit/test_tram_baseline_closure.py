"""Unit tests verifying Tram's Week 8 baseline closure bundle and manifest."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import unittest
import zipfile

CLOSURE_DIR = Path("handoffs/tram-baseline-closure-20261213")
WEEK6_SUMS = Path("reports/tables/history_rule_baselines_20261130/SHA256SUMS.txt")


class TestTramBaselineClosure(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.closure_dir = CLOSURE_DIR
        cls.zip_path = cls.closure_dir / "tram_baseline_closure_20261213.zip"
        cls.manifest_path = cls.closure_dir / "manifest.json"
        cls.log_path = cls.closure_dir / "baseline_replay.log"
        cls.sums_path = cls.closure_dir / "SHA256SUMS.txt"

    def test_outer_files_and_checksums(self):
        for p in (self.zip_path, self.manifest_path, self.log_path, self.sums_path):
            self.assertTrue(p.exists(), f"Missing closure file: {p}")

        for line in self.sums_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            expected, fname = line.split("  ", 1)
            actual = hashlib.sha256((self.closure_dir / fname).read_bytes()).hexdigest().lower()
            self.assertEqual(actual, expected.lower(), f"Outer SHA-256 mismatch for {fname}")

    def test_manifest_reconciles_with_week6_hashes(self):
        manifest = json.loads(self.manifest_path.read_text(encoding="utf-8"))
        self.assertTrue(manifest["all_week6_hashes_matched"])

        week6_hashes = {}
        for line in WEEK6_SUMS.read_text(encoding="utf-8").splitlines():
            if line.strip():
                digest, fname = line.split("  ", 1)
                week6_hashes[fname] = digest.lower()

        for fname in ("cohort_cases.csv", "locked_configuration.json", "predictions_cohort_baselines.csv"):
            rec = manifest["week6_hash_reconciliation"][fname]
            self.assertTrue(rec["matched"])
            self.assertEqual(rec["replay_sha256"], week6_hashes[fname])

    def test_zip_archive_inventory_and_inner_checksums(self):
        expected_members = {
            "cohort_cases.csv",
            "locked_configuration.json",
            "predictions_cohort_baselines.csv",
            "sample_key_alignment_audit.log",
            "manifest.json",
            "SHA256SUMS.txt",
        }
        with zipfile.ZipFile(self.zip_path, "r") as zf:
            names = set(zf.namelist())
            self.assertEqual(names, expected_members)

            inner_sums = zf.read("SHA256SUMS.txt").decode("utf-8")
            for line in inner_sums.splitlines():
                if not line.strip():
                    continue
                expected, fname = line.split("  ", 1)
                actual = hashlib.sha256(zf.read(fname)).hexdigest().lower()
                self.assertEqual(actual, expected.lower(), f"Inner ZIP SHA-256 mismatch for {fname}")


if __name__ == "__main__":
    unittest.main()
