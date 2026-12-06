#!/usr/bin/env python3
"""Prepare and run the fixed observation-history study without changing earlier runs."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from reddit_sna.pipelines.observation_history import prepare, run_study, bundle, replay


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    commands=parser.add_subparsers(dest="command",required=True)
    prep=commands.add_parser("prepare")
    for name in ("config","frozen-archive","artifact-root","output"):
        prep.add_argument("--"+name,type=Path,required=True)
    run=commands.add_parser("run")
    run.add_argument("--inputs",type=Path,required=True)
    run.add_argument("--output",type=Path,required=True)
    pack=commands.add_parser("package")
    for name in ("inputs","results","output"):
        pack.add_argument("--"+name,type=Path,required=True)
    rep=commands.add_parser("replay")
    rep.add_argument("--bundle",type=Path,required=True)
    rep.add_argument("--output",type=Path,required=True)
    rep.add_argument("--refit",action="store_true")
    args=parser.parse_args()
    try:
        if args.command=="prepare":
            result=prepare(args.config,args.frozen_archive,args.artifact_root,args.output)
        elif args.command=="run":
            result=run_study(args.inputs,args.output,Path(__file__).resolve().parents[1])
        elif args.command=="package":
            result={"sha256":bundle(args.inputs,args.results,args.output)}
        else:
            result=replay(args.bundle,args.output,Path(__file__).resolve().parents[1],refit=args.refit)
    except (OSError,ValueError,KeyError) as error:
        print(f"Study stopped: {error}",file=sys.stderr)
        return 2
    print(json.dumps(result,indent=2,allow_nan=False))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
