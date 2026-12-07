"""Integration checks for the committed closure package and replay CLI."""
from pathlib import Path
import subprocess
import sys
import unittest

from reddit_sna.evaluation.closure_replay import (
    CLOSURE_SHA256, read_checked_zip, validate_closure,
)


ROOT = Path(__file__).resolve().parents[2]


class ClosureReplayIntegrationTests(unittest.TestCase):
    def test_committed_handoff_hash_and_inventory_validate(self):
        bundle = ROOT / "handoffs/history-rule-closure-v1/history-rule-closure-v1.zip"
        payload = read_checked_zip(bundle, CLOSURE_SHA256)
        result = validate_closure(payload)
        self.assertTrue(result["new_replay_all_match"])
        self.assertEqual(result["scientific_verdict"], "fail")

    def test_replay_cli_help_is_available_without_fitting_dependencies(self):
        script = ROOT / "scripts/replay_history_rule_closure.py"
        result = subprocess.run([sys.executable, str(script), "--help"],
            cwd=ROOT, capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("--output", result.stdout)
        self.assertIn("--bundle", result.stdout)


if __name__ == "__main__":
    unittest.main()
