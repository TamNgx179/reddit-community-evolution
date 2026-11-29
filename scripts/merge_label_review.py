"""Merge two locked reviewer CSVs after coordinator hash checks."""

import argparse
import json
from pathlib import Path

from reddit_sna.reporting.label_review_agreement import merge_label_review


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", type=Path, required=True)
    parser.add_argument("--reviewer-a", type=Path, required=True)
    parser.add_argument("--reviewer-b", type=Path, required=True)
    parser.add_argument("--answer-key", type=Path)
    parser.add_argument("--reviewer-a-sha256")
    parser.add_argument("--reviewer-b-sha256")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    result = merge_label_review(
        args.cases, args.reviewer_a, args.reviewer_b, args.output,
        answer_key=args.answer_key,
        reviewer_a_sha256=args.reviewer_a_sha256,
        reviewer_b_sha256=args.reviewer_b_sha256,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
