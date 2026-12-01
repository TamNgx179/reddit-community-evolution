#!/usr/bin/env python3
"""Freeze, evaluate, package or replay coordinator-owned core acceptance."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import zipfile

from reddit_sna.evaluation import core_rule_acceptance as acceptance


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    freeze = sub.add_parser("freeze")
    freeze.add_argument("--archive", type=Path, required=True)
    freeze.add_argument("--output", type=Path, required=True)
    evaluate = sub.add_parser("evaluate")
    for name in ("archive", "lock", "submission", "producer-record", "output"):
        evaluate.add_argument("--" + name, type=Path, required=True)
    evaluate.add_argument("--lock-sha256", required=True)
    package = sub.add_parser("package")
    for name in ("archive", "lock", "submission", "producer-record", "results", "output"):
        package.add_argument("--" + name, type=Path, required=True)
    replay = sub.add_parser("replay")
    replay.add_argument("--bundle", type=Path, required=True)
    replay.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    root = Path(__file__).resolve().parents[1]
    try:
        if args.command == "freeze":
            result = acceptance.freeze(root, args.archive, args.output)
            result = {**result, "lock_sha256": acceptance.digest_file(args.output)}
        elif args.command == "evaluate":
            result = acceptance.evaluate(root, args.archive, args.lock, args.lock_sha256,
                                         args.submission, args.producer_record, args.output)
        elif args.command == "package":
            result = {"sha256": acceptance.package_result(
                args.archive, args.lock, args.submission, args.producer_record, args.results, args.output)}
        else:
            result = acceptance.replay(root, args.bundle, args.output)
    except (ValueError, OSError, KeyError, zipfile.BadZipFile) as error:
        print(f"Acceptance stopped: {error}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
