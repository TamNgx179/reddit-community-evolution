#!/usr/bin/env python3
"""Verify the explicit committed-clone and ordered-command rule-delivery receipt."""
import argparse
import json
from pathlib import Path
import sys

from reddit_sna.evaluation.rule_delivery import verify_delivery


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("checkout","evidence-root","ledger","output"):
        parser.add_argument("--"+name,type=Path,required=True)
    parser.add_argument("--expected-commit",required=True)
    args=parser.parse_args()
    try:
        result=verify_delivery(args.checkout,args.expected_commit,args.evidence_root,args.ledger,args.output)
    except (ValueError,OSError,KeyError) as error:
        print(f"Delivery not verified: {error}",file=sys.stderr)
        return 2
    print(json.dumps(result,indent=2))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
