"""Checksum and safety tests for the single-command closure replay wrapper."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from reddit_sna.evaluation import closure_replay as replay


def zip_bytes(files):
    files = dict(files)
    files["manifest.json"] = json.dumps({"files_sha256": {
        name: hashlib.sha256(value).hexdigest() for name, value in files.items()}},
        sort_keys=True).encode()
    files["SHA256SUMS.txt"] = "".join(
        f"{hashlib.sha256(value).hexdigest()}  {name}\n"
        for name, value in sorted(files.items())).encode()
    import io
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, value in files.items():
            archive.writestr(name, value)
    return buffer.getvalue()


def closure_fixture():
    frozen = b"synthetic locked input zip bytes"
    original = b"synthetic original evidence zip bytes"
    rule_evidence = b"synthetic rule evidence zip bytes"
    files = {
        "frozen-inputs.zip": frozen,
        "new/evaluator_lock.json": b"{}",
        "new/rule/rule_predictions.csv": b"cohort,seed\nsynthetic,42\n",
        "new/rule/rule_run.json": b"{}",
        "new/rule/predictions_with_rule.csv": b"model\nsynthetic\n",
        "new/results/summary.json": json.dumps({"status": "fail", "rule": "history_conditional_lr_v1",
            "samples": 1757, "rule_rows": 5271, "seeds": [42, 43, 44],
            "draws": 2000, "block_months": 3, "bootstrap_seed": 2026}).encode(),
        "new/results/deviations.json": b"{}",
        "new/rule-evidence.zip": rule_evidence,
        "original-evidence.zip": original,
        "package_verification.json": json.dumps({"status": "pass",
            "archive_sha256": "c" * 64,
            "original_result_zip_sha256": hashlib.sha256(original).hexdigest(),
            "new_result_zip_sha256": hashlib.sha256(rule_evidence).hexdigest()}).encode(),
        "verification.json": json.dumps({"status": "complete_verified",
            "scientific_verdict": "fail", "rule_prediction_rows": 5271,
            "seeds": [42, 43, 44], "original_replay_all_match": True,
            "new_replay_all_match": True,
            "new_vs_original_numeric_tables": {"overall": True, "monthly": True}}).encode(),
    }
    for name in replay.TABLES:
        if name not in ("summary", "deviations"):
            files[f"new/results/{name}.csv"] = b"fixture\n"
    payload = dict(files)
    payload["manifest.json"] = json.dumps({"files_sha256": {
        name: hashlib.sha256(value).hexdigest() for name, value in files.items()}},
        sort_keys=True).encode()
    return payload, zip_bytes(files), hashlib.sha256(frozen).hexdigest()


class CheckedZipTests(unittest.TestCase):
    def test_complete_manifest_and_checksum_inventory(self):
        payload = {"data/result.csv": b"a,b\n1,2\n"}
        archive = zip_bytes(payload)
        loaded = replay.read_checked_zip(archive)
        self.assertEqual(loaded["data/result.csv"], payload["data/result.csv"])

    def test_expected_hash_tampering_and_unsafe_members_rejected(self):
        archive = zip_bytes({"data.csv": b"ok"})
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            replay.read_checked_zip(archive, "0" * 64)
        for name in ("../escape.csv", "C:/drive.csv", "a\\b.csv"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                replay.read_checked_zip(zip_bytes({name: b"x"}))

    def test_payload_change_without_checksum_update_rejected(self):
        archive = zip_bytes({"data.csv": b"original"})
        import io
        changed = io.BytesIO()
        with zipfile.ZipFile(io.BytesIO(archive)) as source, zipfile.ZipFile(changed, "w") as target:
            for info in source.infolist():
                value = source.read(info)
                if info.filename == "data.csv":
                    value = b"changed"
                target.writestr(info.filename, value)
        with self.assertRaisesRegex(ValueError, "payload SHA"):
            replay.read_checked_zip(changed.getvalue())


class ClosureValidationTests(unittest.TestCase):
    def test_locked_runtime_is_exact(self):
        self.assertEqual(replay.verify_runtime(replay.LOCKED_RUNTIME), replay.LOCKED_RUNTIME)
        with self.assertRaisesRegex(ValueError, "locked runtime required"):
            replay.verify_runtime({"python": "3.13.15", "numpy": "2.5.5", "pandas": "missing"})

    def test_locked_closure_receipts_are_accepted(self):
        payload, _, frozen_hash = closure_fixture()
        with patch.object(replay, "CLOSURE_SHA256", "c" * 64), \
             patch.object(replay, "FROZEN_INPUTS_SHA256", frozen_hash):
            result = replay.validate_closure(payload)
        self.assertEqual(result["scientific_verdict"], "fail")

    def test_changed_verdict_missing_evidence_or_input_hash_is_rejected(self):
        payload, _, frozen_hash = closure_fixture()
        with patch.object(replay, "CLOSURE_SHA256", "c" * 64), \
             patch.object(replay, "FROZEN_INPUTS_SHA256", frozen_hash):
            changed = dict(payload)
            changed["verification.json"] = json.dumps({"status": "complete_verified",
                "scientific_verdict": "pass", "rule_prediction_rows": 5271,
                "seeds": [42, 43, 44], "original_replay_all_match": True,
                "new_replay_all_match": True,
                "new_vs_original_numeric_tables": {"overall": True}}).encode()
            with self.assertRaisesRegex(ValueError, "incomplete or changed"):
                replay.validate_closure(changed)
            changed = dict(payload)
            changed.pop("new/rule/rule_predictions.csv")
            with self.assertRaisesRegex(ValueError, "lacks required"):
                replay.validate_closure(changed)
            changed = dict(payload)
            manifest = json.loads(changed["manifest.json"])
            manifest["files_sha256"]["frozen-inputs.zip"] = "0" * 64
            changed["manifest.json"] = json.dumps(manifest).encode()
            with self.assertRaisesRegex(ValueError, "frozen input archive hash"):
                replay.validate_closure(changed)

    def test_existing_output_is_never_overwritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "existing"
            output.mkdir()
            marker = output / "keep.txt"
            marker.write_text("keep", encoding="utf-8")
            with self.assertRaises(FileExistsError):
                replay.replay_closure(Path(tmp) / "missing.zip", output, Path(tmp))
            self.assertEqual(marker.read_text(encoding="utf-8"), "keep")


if __name__ == "__main__":
    unittest.main()
