"""Run graph stress, frozen scoring, blinded review preparation and case rendering."""

import argparse
from pathlib import Path
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stages", type=Path, required=True)
    parser.add_argument("--token-key-file", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--workers", type=int, choices=(1, 2, 3), default=1)
    args = parser.parse_args()
    stages, output = args.stages.resolve(), args.output.resolve()
    key_file = args.token_key_file.resolve()
    if output.is_relative_to(stages) or stages.is_relative_to(output):
        parser.error("Output must be separate from the sealed source stages")
    if len(key_file.read_bytes()) < 32:
        parser.error("Token key file must hold at least 32 private random bytes")
    graph, metrics, review, figures = (output / name for name in ("graph", "metrics", "review", "figures"))
    output.mkdir(parents=True, exist_ok=False)
    scripts = Path(__file__).resolve().parent
    predictions = stages / "evaluation" / "attempt-001" / "predictions.csv"
    commands = [
        ["-m", "reddit_sna.evaluation.observation_stress_graph", "--stages", stages,
         "--output", graph, "--workers", str(args.workers)],
        ["-m", "reddit_sna.evaluation.observation_stress_metrics", "--case-conditions",
         graph / "case_conditions.csv", "--predictions", predictions, "--output", metrics],
        [scripts / "prepare_observation_stress_review.py", "--stages", stages, "--stress-output", graph,
         "--token-key-file", key_file, "--mask-seed", "42", "--output", review],
        [scripts / "render_observation_stress_case.py", "--stages", stages, "--graph", graph,
         "--exclude", review / "coordinator" / "answer_key.json", "--output", figures],
    ]
    for command in commands:
        subprocess.run([sys.executable, *command], check=True)


if __name__ == "__main__":
    main()
