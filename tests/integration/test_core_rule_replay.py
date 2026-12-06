"""Run the complete acceptance boundary on explicitly synthetic data."""
from __future__ import annotations

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from reddit_sna.evaluation import core_rule_acceptance as core
from tests.unit.test_core_rule_acceptance import csv_bytes, fixture, zip_payload


class CoreRuleReplayTests(unittest.TestCase):
    def test_synthetic_end_to_end_lock_evaluate_bundle_clean_snapshot_replay(self):
        root = Path(__file__).resolve().parents[2]
        payload, features, sources, rules = fixture()
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            archive = folder / "synthetic.zip"
            zip_payload(archive, payload)
            submission = folder / "synthetic-rule.csv"
            submission.write_bytes(csv_bytes(rules))
            record = folder / "synthetic-producer.json"
            protocol_hash = core.digest_bytes(payload["protocol.json"])
            record_data = dict(protocol_sha256=protocol_hash, acknowledged_sha256=protocol_hash,
                               rule=core.RULE_MODEL,
                               predictions_sha256=core.digest_bytes(payload["predictions_all_cohorts.csv"]),
                               rule_rows=len(rules))
            record.write_bytes(core.json_bytes(record_data))
            with patch.object(core, "ARCHIVE_SHA256", core.digest_file(archive)), patch.object(
                    core, "PROTOCOL_SHA256", protocol_hash):
                lock = folder / "lock.json"
                frozen = core.freeze(root, archive, lock)
                self.assertEqual(frozen["status"], "awaiting_rule_predictions")
                with self.assertRaises(FileExistsError):
                    core.freeze(root, archive, lock)
                for field in ("protocol_sha256", "acknowledged_sha256", "predictions_sha256"):
                    record.write_bytes(core.json_bytes({**record_data, field: "invalid"}))
                    with self.subTest(field=field), self.assertRaisesRegex(ValueError, "producer"):
                        core.evaluate(root, archive, lock, core.digest_file(lock), submission,
                                      record, folder / "invalid")
                    self.assertFalse((folder / "invalid").exists())
                record.write_bytes(core.json_bytes(record_data))
                result = folder / "result"
                summary = core.evaluate(root, archive, lock, core.digest_file(lock), submission,
                                        record, result)
                self.assertEqual(summary["status"], "pass")
                self.assertEqual(summary["samples"], 48)
                self.assertEqual(summary["draws"], 2000)
                self.assertEqual(summary["seeds"], [42, 43, 44])
                self.assertEqual(json.loads((result / "deviations.json").read_text())["protocol_changes"], [])
                bundle = folder / "evidence.zip"
                core.package_result(archive, lock, submission, record, result, bundle)
                members = core.read_archive(bundle)
                self.assertFalse(any("reviewer" in name or "answer_key" in name for name in members))
                # Copy the exact allowlisted source bytes, with no original artifacts.
                # This is intentionally called a snapshot, never a committed clean clone.
                snapshot = folder / "clean-source-snapshot"
                for name in core.SOURCE_FILES:
                    target = snapshot / name
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(root / name, target)
                for name in ("src/reddit_sna/__init__.py", "src/reddit_sna/evaluation/__init__.py"):
                    shutil.copyfile(root / name, snapshot / name)
                program = (
                    "import json,pathlib,sys; "
                    "from reddit_sna.evaluation import core_rule_acceptance as c; "
                    "root=pathlib.Path(sys.argv[1]); "
                    "assert pathlib.Path(c.__file__).is_relative_to(root); "
                    "c.ARCHIVE_SHA256=sys.argv[4]; c.PROTOCOL_SHA256=sys.argv[5]; "
                    "print(json.dumps(c.replay(root,pathlib.Path(sys.argv[2]),pathlib.Path(sys.argv[3]))))"
                )
                process = subprocess.run(
                    [sys.executable, "-c", program, str(snapshot), str(bundle),
                     str(folder / "replayed"), core.digest_file(archive), protocol_hash],
                    cwd=snapshot / "src", text=True, capture_output=True, check=True)
                replay = json.loads(process.stdout)
                self.assertTrue(replay["all_match"])
                with self.assertRaises(FileExistsError):
                    core.package_result(archive, lock, submission, record, result, bundle)
                submission.write_bytes(submission.read_bytes() + b"\n")
                with self.assertRaisesRegex(ValueError, "inputs differ"):
                    core.package_result(archive, lock, submission, record, result, folder / "changed.zip")


if __name__ == "__main__":
    unittest.main()
