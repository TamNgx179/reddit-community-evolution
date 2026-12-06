"""Negative controls for delivery receipts using explicit synthetic fixtures."""
import copy
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from reddit_sna.evaluation import rule_delivery as delivery


class ReceiptTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.ledger = {"steps": []}
        start = datetime(2026, 1, 1, tzinfo=timezone.utc)
        for index, name in enumerate(delivery.STEPS):
            log = self.root / (name + ".log")
            log.write_text("Ran 38 tests in 1s\n\nOK\n" if name == "tests" else "synthetic command fixture\n")
            action = "replay" if name == "original_replay" else name
            argv = ["python", "run_core_rule_acceptance.py", action]
            if name == "apply":
                argv = ["python", "run_history_rule.py", "apply"]
            if name == "tests":
                argv = ["python", "-m", "unittest"]
            self.ledger["steps"].append(dict(name=name, argv=argv, returncode=0,
                started_utc=(start + timedelta(seconds=2*index)).isoformat(),
                completed_utc=(start + timedelta(seconds=2*index+1)).isoformat(),
                log=log.name, log_sha256=delivery.digest(log),
                outputs_sha256={log.name: delivery.digest(log)}))

    def test_complete_ordered_receipts(self):
        result = delivery.verify_ledger(self.root, self.ledger)
        self.assertEqual(result["commands"], 8)
        self.assertTrue(result["ordered"])

    def test_missing_failed_reordered_or_unbound_steps_rejected(self):
        for kind in ("missing", "failed", "order", "outputs", "argv", "time", "naive"):
            record = copy.deepcopy(self.ledger)
            if kind == "missing": record["steps"].pop()
            if kind == "failed": record["steps"][0]["returncode"] = 1
            if kind == "order": record["steps"].reverse()
            if kind == "outputs": record["steps"][0]["outputs_sha256"] = {}
            if kind == "argv": record["steps"][3]["argv"] = ["python", "other.py"]
            if kind == "time": record["steps"][1]["started_utc"] = record["steps"][0]["started_utc"]
            if kind == "naive": record["steps"][0]["started_utc"] = "2026-01-01T00:00:00"
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                delivery.verify_ledger(self.root, record)

    def test_log_and_bound_output_tampering_rejected(self):
        for field in ("log_sha256", "outputs_sha256"):
            record = copy.deepcopy(self.ledger)
            record["steps"][0][field] = "0"*64 if field == "log_sha256" else {"environment.log": "0"*64}
            with self.subTest(field=field), self.assertRaises(ValueError):
                delivery.verify_ledger(self.root, record)

    def test_receipt_cannot_escape_evidence_directory(self):
        for path in ("../other", "/tmp/other", "C:/other", "a\\b", "./environment.log", "missing"):
            record = copy.deepcopy(self.ledger)
            record["steps"][0]["log"] = path
            with self.subTest(path=path), self.assertRaises(ValueError):
                delivery.verify_ledger(self.root, record)

    def test_test_capture_must_prove_minimum_suite_passed(self):
        for content in ("Ran 37 tests\nOK", "Ran 38 tests\nFAILED", "OK"):
            path = self.root / "tests.log"
            path.write_text(content)
            record = copy.deepcopy(self.ledger)
            record["steps"][1].update(log_sha256=delivery.digest(path), outputs_sha256={path.name: delivery.digest(path)})
            with self.subTest(content=content), self.assertRaises(ValueError):
                delivery.verify_ledger(self.root, record)


class GitStateTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.git("init", "-q")
        for name in delivery.SOURCE_FILES:
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("# Explicit synthetic Git source fixture\n")
        self.git("add", "src", "scripts")
        self.git("-c", "user.name=Test fixture", "-c", "user.email=fixture@example.invalid", "commit", "-qm", "Synthetic source fixture")
        self.commit = self.git("rev-parse", "HEAD")

    def git(self, *args):
        return subprocess.run(["git", "-C", str(self.root), *args], check=True, capture_output=True, text=True).stdout.strip()

    def test_real_committed_git_tree_accepted(self):
        result = delivery.git_state(self.root, self.commit)
        self.assertTrue(result["tracked_clean"])
        self.assertEqual(len(result["source_sha256"]), 5)

    def test_wrong_or_short_commit_rejected(self):
        for commit in (self.commit[:8], "0"*40):
            with self.subTest(commit=commit), self.assertRaises(ValueError):
                delivery.git_state(self.root, commit)

    def test_tracked_edit_rejected(self):
        (self.root / delivery.SOURCE_FILES[0]).write_text("# changed\n")
        with self.assertRaisesRegex(ValueError, "tracked edits"):
            delivery.git_state(self.root, self.commit)

    def test_untracked_source_overlay_rejected(self):
        (self.root / "src/overlay.py").write_text("# overlay\n")
        with self.assertRaisesRegex(ValueError, "overlay"):
            delivery.git_state(self.root, self.commit)


if __name__ == "__main__":
    unittest.main()
