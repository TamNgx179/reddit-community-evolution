import csv
import json
from pathlib import Path
import tempfile
import unittest

from reddit_sna.reporting.label_review_agreement import (
    LABELS,
    merge_label_review,
    sha256_file,
)


class LabelReviewAgreementTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.cases = self.root / "cases.json"
        self.cases.write_text(json.dumps([{"case_id": f"case-{i:02d}"} for i in range(3)]), encoding="utf-8")
        self.a = self.root / "reviewer_a.csv"
        self.b = self.root / "reviewer_b.csv"
        self._write(self.a, "reviewer_a", ["grow", "unresolved", "stable"])
        self._write(self.b, "reviewer_b", ["grow", "shrink", "stable"])
        self.key = self.root / "answer_key.json"
        self.key.write_text(json.dumps([
            {"case_id": "case-00", "label": "grow"},
            {"case_id": "case-01", "label": "dissolve"},
            {"case_id": "case-02", "label": "stable"},
        ]), encoding="utf-8")

    def tearDown(self):
        self.temp.cleanup()

    def _write(self, path, reviewer, labels):
        with path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=("case_id", "reviewer", "human_label", "confidence", "rationale"))
            writer.writeheader()
            for i, label in enumerate(labels):
                writer.writerow({"case_id": f"case-{i:02d}", "reviewer": reviewer,
                                 "human_label": label, "confidence": "medium",
                                 "rationale": "Synthetic fixture evidence"})

    def test_merges_and_keeps_unresolved_in_confusion(self):
        result = merge_label_review(
            self.cases, self.a, self.b, self.root / "result",
            answer_key=self.key,
            reviewer_a_sha256=sha256_file(self.a),
            reviewer_b_sha256=sha256_file(self.b),
        )
        self.assertEqual(result["cases"], 3)
        self.assertAlmostEqual(result["raw_agreement"], 2 / 3)
        self.assertEqual(result["disagreements"], 1)
        self.assertIsNotNone(result["cohen_kappa"])
        self.assertTrue(result["tracker_comparison"])
        self.assertIn("unresolved", (self.root / "result/confusion_reviewers.csv").read_text())
        self.assertTrue((self.root / "result/confusion_vs_tracker.csv").exists())

    def test_hash_mismatch_rejected_before_output(self):
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            merge_label_review(self.cases, self.a, self.b, self.root / "bad",
                               reviewer_a_sha256="0" * 64)
        self.assertFalse((self.root / "bad").exists())

    def test_duplicate_or_missing_case_rejected(self):
        duplicate = self.root / "duplicate.csv"
        self._write(duplicate, "reviewer_a", ["grow", "shrink", "stable"])
        text = duplicate.read_text(encoding="utf-8").replace("case-01,reviewer_a", "case-00,reviewer_a")
        duplicate.write_text(text, encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "case IDs"):
            merge_label_review(self.cases, duplicate, self.b, self.root / "duplicate-result")

    def test_degenerate_kappa_is_explicitly_undefined(self):
        self._write(self.a, "reviewer_a", ["unresolved"] * 3)
        self._write(self.b, "reviewer_b", ["unresolved"] * 3)
        result = merge_label_review(self.cases, self.a, self.b, self.root / "degenerate")
        self.assertEqual(result["raw_agreement"], 1.0)
        self.assertIsNone(result["cohen_kappa"])
        self.assertIn("undefined", result["kappa_note"])


if __name__ == "__main__":
    unittest.main()
