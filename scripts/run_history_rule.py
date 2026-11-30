#!/usr/bin/env python3
"""Locked history-conditional LR rule (history-rule-recheck-20261130-v1).

count : count cases per history state on an extracted package (features only,
        no labels or predictions are opened).
apply : copy full-LR / no-D predictions by the gate; requires the protocol hash
        acknowledgement and stops on any malformed or mismatched input.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
src = ROOT / "src"
if str(src) not in sys.path:
    sys.path.insert(0, str(src))

from reddit_sna.evaluation.history_rule import write_rule_predictions, write_state_counts


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    count = commands.add_parser("count", help="Count cases per history state (features only)")
    count.add_argument("--package", required=True, help="Extracted history-rule package root")
    count.add_argument("--output", required=True, help="New output directory; must not exist")
    apply = commands.add_parser("apply", help="Apply the locked copy-by-gate rule")
    apply.add_argument("--package", required=True, help="Extracted history-rule package root")
    apply.add_argument("--predictions", help="Prediction CSV (default: <package>/predictions_all_cohorts.csv)")
    apply.add_argument("--output", required=True, help="New output directory; must not exist")
    apply.add_argument("--acknowledge-protocol-sha256", required=True,
                       help="SHA-256 of the locked protocol, typed by the person running the rule")
    args = parser.parse_args()
    if args.command == "count":
        summary = write_state_counts(args.package, args.output)
    else:
        predictions = args.predictions or Path(args.package) / "predictions_all_cohorts.csv"
        summary = write_rule_predictions(args.package, predictions, args.output,
                                         args.acknowledge_protocol_sha256)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
