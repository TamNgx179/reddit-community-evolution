"""Replay both cohorts and produce a sealed, aggregate-only measurement comparison."""

import argparse
from pathlib import Path

from reddit_sna.data.archive import digest_file
from reddit_sna.evaluation.observation_mechanism import COHORTS, PROTOCOL_SHA256, run_observation_mechanism
from reddit_sna.evaluation.observation_mechanism_metrics import export_study


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifacts", required=True, type=Path)
    parser.add_argument("--protocol", required=True, type=Path)
    parser.add_argument("--run", required=True, type=Path, help="Private directory for graph replays")
    parser.add_argument("--output", required=True, type=Path, help="New aggregate analysis directory")
    parser.add_argument("--workers", type=int, choices=(1, 2, 3), default=3)
    parser.add_argument("--score-only", action="store_true", help="Verify and score two completed graphs")
    args = parser.parse_args()
    if digest_file(args.protocol) != PROTOCOL_SHA256:
        parser.error("Protocol digest differs from the approved design")
    root, run, output = (p.resolve() for p in (args.artifacts, args.run, args.output))
    if (output.exists() or run.is_relative_to(root) or root.is_relative_to(run)
            or output.is_relative_to(root) or output.is_relative_to(run)):
        parser.error("Keep sealed artifacts, local graph replay and fresh aggregate output separate")
    if not args.score_only:
        run.mkdir(parents=True, exist_ok=False)
        for cohort in COHORTS:
            run_observation_mechanism(root, run / cohort / "graph", cohort,
                                      workers=args.workers, protocol=args.protocol)
    export_study(root, run, output)


if __name__ == "__main__":
    main()
