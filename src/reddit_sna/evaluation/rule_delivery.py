"""Verify committed-source and ordered-command evidence for rule delivery.

This checks reproducibility receipts, not historical authorship or external time
attestation. It never fits a model, changes an event label or relaxes acceptance.
"""
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re
import subprocess

STEPS = ("environment", "tests", "original_replay", "freeze", "apply",
         "evaluate", "package", "replay")
SOURCE_FILES = ("src/reddit_sna/evaluation/core_rule_acceptance.py",
    "src/reddit_sna/evaluation/locked_metrics.py", "src/reddit_sna/evaluation/history_rule.py",
    "src/reddit_sna/contracts.py", "scripts/run_core_rule_acceptance.py")
RUNTIME = {"python":"3.13.3", "numpy":"2.3.3", "pandas":"2.3.3"}
INVARIANT_TABLES = ("overall", "monthly", "per_class_month", "confusion_month",
                    "confusion_overall", "paired_bootstrap", "decisions", "event_diagnostics")


def digest(path):
    """Hash file bytes without interpreting data or line endings."""
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()


def git_state(checkout, expected_commit):
    """Reject an incorrect HEAD, tracked edits and untracked source overlays."""
    checkout = Path(checkout).resolve()
    def git(*arguments):
        return subprocess.run(["git","-C",str(checkout),*arguments],check=True,
                              capture_output=True,text=True,timeout=60).stdout.strip()
    if not re.fullmatch(r"[0-9a-f]{40}",expected_commit):
        raise ValueError("full expected Git commit is required")
    if git("rev-parse","HEAD")!=expected_commit:
        raise ValueError("checkout is not at the expected committed source")
    if Path(git("rev-parse","--show-toplevel")).resolve()!=checkout:
        raise ValueError("checkout must be the Git repository root")
    dirty = git("status","--porcelain","--untracked-files=no")
    extra_source = git("ls-files","--others","--exclude-standard","--","src","scripts","tests")
    if dirty or extra_source:
        raise ValueError("checkout has tracked edits or an untracked source overlay")
    hashes = {}
    for name in SOURCE_FILES:
        disk = (checkout/name).read_bytes().replace(b"\r\n",b"\n")
        committed = subprocess.run(["git","-C",str(checkout),"show",expected_commit+":"+name],
                                  check=True,capture_output=True,timeout=60).stdout.replace(b"\r\n",b"\n")
        if disk!=committed:
            raise ValueError("scientific source differs from the committed tree")
        hashes[name] = hashlib.sha256(disk).hexdigest()
    return dict(commit=expected_commit,tracked_clean=True,source_overlay=False,source_sha256=hashes)


def _path(root, name):
    """Receipts may bind files only within their own evidence directory."""
    if not isinstance(name,str) or "\\" in name or ":" in name or any(p in ("",".","..") for p in name.split("/")):
        raise ValueError("unsafe receipt path")
    result = (root/name).resolve()
    if not result.is_relative_to(root) or not result.is_file():
        raise ValueError("receipt file missing or outside evidence root")
    return result


def _time(value):
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        raise ValueError("receipt times require timezone information")
    return parsed


def verify_ledger(root, ledger):
    """Check a completed command chain and every captured byte hash."""
    root = Path(root).resolve()
    records = ledger.get("steps",[])
    if [r.get("name") for r in records]!=list(STEPS):
        raise ValueError("missing, extra or out-of-order receipt step")
    previous_end = None
    for record in records:
        start,finish = _time(record["started_utc"]),_time(record["completed_utc"])
        if finish<start or (previous_end is not None and start<previous_end):
            raise ValueError("overlapping or reversed command chronology")
        previous_end = finish
        argv = record.get("argv")
        if record.get("returncode")!=0 or not isinstance(argv,list) or not argv or not all(isinstance(v,str) for v in argv):
            raise ValueError("failed or undeclared command cannot close delivery")
        log = _path(root,record["log"])
        if digest(log)!=record["log_sha256"]:
            raise ValueError("captured command log changed")
        outputs = record.get("outputs_sha256",{})
        if not outputs:
            raise ValueError("step lacks a bound output")
        for name,expected in outputs.items():
            if digest(_path(root,name))!=expected:
                raise ValueError("bound command output changed")
        if record["name"] in ("original_replay","freeze","evaluate","package","replay"):
            action = "replay" if record["name"]=="original_replay" else record["name"]
            if not any(Path(a).name=="run_core_rule_acceptance.py" for a in argv) or action not in argv:
                raise ValueError("step is not the declared evaluator command")
        if record["name"]=="apply" and ("apply" not in argv or not any(Path(a).name=="run_history_rule.py" for a in argv)):
            raise ValueError("rule output must come from the existing apply command")
        if record["name"]=="tests":
            text = log.read_text(encoding="utf-8")
            count = re.search(r"Ran (\d+) tests?",text)
            if not count or int(count[1])<38 or not text.rstrip().endswith("OK") or "unittest" not in argv:
                raise ValueError("required successful test capture is incomplete")
    return dict(steps=list(STEPS),commands=len(records),ordered=True,all_returncodes_zero=True)


def verify_delivery(checkout, expected_commit, evidence_root, ledger_path, output):
    """Verify original replay and coordinator rerun, preserving failed science."""
    output = Path(output)
    if output.exists():
        raise FileExistsError(output)
    root = Path(evidence_root).resolve()
    ledger_path = Path(ledger_path).resolve()
    if not ledger_path.is_relative_to(root):
        raise ValueError("ledger must be inside evidence root")
    ledger = json.loads(ledger_path.read_text(encoding="utf-8"))
    state = git_state(checkout,expected_commit)
    if any(ledger.get(name)!=state for name in ("git_before","git_after")):
        raise ValueError("recorded Git state is inconsistent with actual committed source")
    sequence = verify_ledger(root,ledger)
    environment = json.loads(_path(root,"environment.json").read_text())
    if environment.get("runtime")!=RUNTIME:
        raise ValueError("evaluator runtime differs from the locked original")
    module_path = Path(environment["module_path"]).resolve()
    if module_path!=(Path(checkout)/"src/reddit_sna/evaluation/core_rule_acceptance.py").resolve():
        raise ValueError("installed evaluator did not import from the committed clone")
    lock = json.loads(_path(root,"new/evaluator_lock.json").read_text())
    if lock["source_sha256"]!=state["source_sha256"] or lock["git_base_commit"]!=expected_commit or lock["runtime"]!=RUNTIME:
        raise ValueError("new evaluator lock does not bind the verified clone/runtime")
    original = json.loads(_path(root,"original-replay/replay.json").read_text())
    rerun = json.loads(_path(root,"new/replay/replay.json").read_text())
    if original.get("all_match") is not True or rerun.get("all_match") is not True:
        raise ValueError("numeric replay is not fully matched")
    required = {*INVARIANT_TABLES,"summary"}
    if any(set(r.get("comparisons",{}))!=required or not all(r["comparisons"].values()) for r in (original,rerun)):
        raise ValueError("replay comparison inventory is incomplete")
    comparisons = {}
    for name in INVARIANT_TABLES:
        comparisons[name] = _path(root,f"original-replay/{name}.csv").read_bytes()==_path(root,f"new/results/{name}.csv").read_bytes()
    if not all(comparisons.values()):
        raise ValueError("new coordinator run changes original numeric results")
    summary = json.loads(_path(root,"new/results/summary.json").read_text())
    if summary["status"]!="fail" or summary["samples"]!=1757 or summary["rule_rows"]!=5271 or summary["seeds"]!=[42,43,44] or summary["draws"]!=2000 or summary["block_months"]!=3:
        raise ValueError("unexpected scientific verdict or evaluation settings")
    record = dict(status="complete_verified",scientific_verdict="fail",retained_method="hier_lr_dynamic",
        verified_source_commit=expected_commit,git=state,runtime=RUNTIME,command_sequence=sequence,
        original_replay_all_match=True,new_replay_all_match=True,new_vs_original_numeric_tables=comparisons,
        ledger_sha256=digest(ledger_path),original_producer_chronology="not_established_closed_limitation",
        current_coordinator_chronology="ordered_command_receipts_verified",
        verification_scope="Prediction-only rule/evaluator reproduction. No model/graph refit or unseen-data claim.",
        verifier_source_sha256=digest(Path(__file__)))
    output.parent.mkdir(parents=True,exist_ok=True)
    with output.open("x",encoding="utf-8") as stream:
        json.dump(record,stream,indent=2,allow_nan=False)
        stream.write("\n")
    return record
