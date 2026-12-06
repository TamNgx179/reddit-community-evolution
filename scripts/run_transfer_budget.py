#!/usr/bin/env python3
"""Run the fixed source-domain budget study with sealed inputs and explicit outputs."""
import argparse
import json
from pathlib import Path

from reddit_sna.pipelines.transfer_budget import prepare, run_study, package, replay


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command",required=True)
    prep = commands.add_parser("prepare")
    for name in ("bundle","headlines","config","output"):
        prep.add_argument("--"+name,type=Path,required=True)
    run = commands.add_parser("run")
    run.add_argument("--prepared",type=Path,required=True)
    run.add_argument("--output",type=Path,required=True)
    pack = commands.add_parser("package")
    for name in ("prepared","results","output"):
        pack.add_argument("--"+name,type=Path,required=True)
    rep = commands.add_parser("replay")
    rep.add_argument("--bundle",type=Path,required=True)
    rep.add_argument("--output",type=Path,required=True)
    rep.add_argument("--refit",action="store_true")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    try:
        if args.command=="prepare":
            result = prepare(args.bundle,args.headlines,args.config,args.output,root)
        elif args.command=="run":
            result = run_study(args.prepared,args.output,root)
        elif args.command=="package":
            result = package(args.prepared,args.results,args.output)
        else:
            result = replay(args.bundle,args.output,root,args.refit)
    except (OSError,ValueError,KeyError) as error:
        print(f"Transfer study stopped: {error}")
        return 2
    print(json.dumps(result,indent=2,allow_nan=False))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
