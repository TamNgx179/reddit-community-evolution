#!/usr/bin/env python3
"""Reapply and reevaluate the exact locked history-rule closure package."""
import argparse
import json
from pathlib import Path
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from reddit_sna.evaluation.closure_replay import replay_closure


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", type=Path,
        default=ROOT / "handoffs/history-rule-closure-v1/history-rule-closure-v1.zip",
        help="the pinned closure ZIP (default: the repository handoff)")
    parser.add_argument("--output", type=Path, required=True,
        help="new output directory; an existing destination is never overwritten")
    args = parser.parse_args(argv)
    try:
        result = replay_closure(args.bundle, args.output, ROOT)
    except (FileExistsError, ImportError, KeyError, OSError, ValueError,
            zipfile.BadZipFile) as error:
        print(f"History-rule replay stopped: {error}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
