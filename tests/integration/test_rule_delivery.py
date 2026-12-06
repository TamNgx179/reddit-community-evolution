"""Real Git and CLI integration for explicitly synthetic provenance receipts.

Scientific equivalence is checked separately on the pinned real evidence bundle.
These fixtures test rejection paths without refitting or fabricating study data.
"""
import copy
import json
from pathlib import Path
import subprocess
import sys
import unittest

from reddit_sna.evaluation import rule_delivery as delivery
from tests.unit import test_rule_delivery as fixtures


class DeliveryIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.git_fixture = fixtures.GitStateTests()
        self.git_fixture.setUp()
        self.addCleanup(self.git_fixture.doCleanups)
        self.receipt_fixture = fixtures.ReceiptTests()
        self.receipt_fixture.setUp()
        self.addCleanup(self.receipt_fixture.doCleanups)
        self.root = self.receipt_fixture.root
        self.checkout = self.git_fixture.root
        self.commit = self.git_fixture.commit
        state = delivery.git_state(self.checkout, self.commit)
        self.ledger = copy.deepcopy(self.receipt_fixture.ledger)
        self.ledger.update(git_before=state, git_after=state)
        self.write("environment.json", dict(runtime=delivery.RUNTIME, module_path=str(self.checkout / delivery.SOURCE_FILES[0])))
        self.write("new/evaluator_lock.json", dict(source_sha256=state["source_sha256"], git_base_commit=self.commit, runtime=delivery.RUNTIME))
        replay = dict(all_match=True, comparisons={name: True for name in (*delivery.INVARIANT_TABLES,"summary")})
        self.write("original-replay/replay.json", replay)
        self.write("new/replay/replay.json", replay)
        for name in delivery.INVARIANT_TABLES:
            for prefix in ("original-replay", "new/results"):
                path = self.root / prefix / (name + ".csv")
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("explicit_synthetic_fixture\n1\n")
        self.write("new/results/summary.json", dict(status="fail", samples=1757, rule_rows=5271, seeds=[42,43,44],draws=2000,block_months=3))
        self.write("ledger.json", self.ledger)

    def write(self, name, value):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value), encoding="utf-8")

    def verify(self):
        return delivery.verify_delivery(self.checkout,self.commit,self.root,self.root/"ledger.json",self.root/"verification.json")

    def test_completed_delivery_preserves_failed_scientific_verdict(self):
        record = self.verify()
        self.assertEqual(record["status"], "complete_verified")
        self.assertEqual(record["scientific_verdict"], "fail")
        self.assertEqual(record["retained_method"], "hier_lr_dynamic")
        self.assertEqual(record["original_producer_chronology"], "not_established_closed_limitation")
        self.assertTrue(all(record["new_vs_original_numeric_tables"].values()))
        with self.assertRaises(FileExistsError):
            self.verify()

    def test_runtime_import_lock_and_git_mismatch_rejected(self):
        paths = ("environment.json", "new/evaluator_lock.json", "ledger.json")
        originals = {name: (self.root/name).read_text() for name in paths}
        for kind in ("runtime", "module", "lock", "git"):
            for name, text in originals.items(): (self.root/name).write_text(text)
            if kind == "runtime": self.write("environment.json", dict(runtime={},module_path=str(self.checkout/delivery.SOURCE_FILES[0])))
            if kind == "module": self.write("environment.json", dict(runtime=delivery.RUNTIME,module_path="C:/outside/src.py"))
            if kind == "lock": self.write("new/evaluator_lock.json", dict(source_sha256={},git_base_commit=self.commit,runtime=delivery.RUNTIME))
            if kind == "git": self.write("ledger.json", {**self.ledger,"git_after": {}})
            with self.subTest(kind=kind), self.assertRaises(ValueError): self.verify()
            self.assertFalse((self.root/"verification.json").exists())

    def test_missing_replay_and_numeric_drift_rejected(self):
        path = self.root/"new/replay/replay.json"
        original = path.read_text()
        for replay in (dict(all_match=False),dict(all_match=True,comparisons={})):
            self.write("new/replay/replay.json",replay)
            with self.assertRaises(ValueError): self.verify()
        path.write_text(original)
        (self.root/"new/results/decisions.csv").write_text("changed\n")
        with self.assertRaisesRegex(ValueError,"numeric results"): self.verify()

    def test_scientific_win_cannot_be_substituted_for_original_fail(self):
        path = self.root/"new/results/summary.json"
        data = json.loads(path.read_text())
        self.write("new/results/summary.json", {**data,"status":"pass"})
        with self.assertRaisesRegex(ValueError,"scientific verdict"): self.verify()

    def test_cli_returns_verifiable_success_and_refuses_overwrite(self):
        script = Path(__file__).resolve().parents[2]/"scripts/verify_history_rule_delivery.py"
        args = [sys.executable,str(script),"--checkout",str(self.checkout),"--expected-commit",self.commit,
                "--evidence-root",str(self.root),"--ledger",str(self.root/"ledger.json"),"--output",str(self.root/"verification.json")]
        result = subprocess.run(args, capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(json.loads(result.stdout)["status"],"complete_verified")
        result = subprocess.run(args, capture_output=True,text=True, timeout=60)
        self.assertEqual(result.returncode,2)


if __name__ == "__main__": unittest.main()
