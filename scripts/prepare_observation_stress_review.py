#!/usr/bin/env python3
"""Prepare separate blank observation-stress review packets and a private key."""

import argparse
import csv
import json
from pathlib import Path
import sys

from reddit_sna.benchmarks.io import read_edges
from reddit_sna.data.archive import digest_file
from reddit_sna.pipelines.study_preparation import verified
from reddit_sna.reporting.observation_stress_review import prepare_observation_stress_review
from reddit_sna.tracking.membership import group_memberships, read_memberships


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stages", type=Path, required=True)
    parser.add_argument("--stress-output", type=Path, required=True)
    parser.add_argument("--token-key-file", type=Path, required=True,
                        help="Private file containing at least 32 random bytes")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--mask-seed", type=int, required=True)
    parser.add_argument("--sampling-seed", type=int, default=20261218)
    args = parser.parse_args()

    if any(args.output.resolve().is_relative_to(path.resolve()) for path in (args.stages, args.stress_output)):
        parser.error("Review output must be outside the frozen inputs")
    condition_path = args.stress_output / "case_conditions.csv"
    hashes = {}
    source_manifests = {}

    def load_snapshot(month, rate, seed):
        if rate == 0:
            root = args.stages / f"month-{month}" / "attempt-001"
            prefix = f"source/{month}"
            manifest = root / "complete.json"
            manifest_hash = digest_file(manifest)
            if manifest_hash != source_manifests[month]:
                raise ValueError("Source snapshot differs from the audited stress run")
            inventory = json.loads(manifest.read_text(encoding="utf-8"))["artifact_hashes"]
            hashes[f"{prefix}/complete.json"] = manifest_hash
        else:
            percent = round(rate * 100)
            root = args.stress_output / "monthly" / month / f"seed-{seed}" / f"mask-{percent}"
            prefix = f"masked/{month}/{seed}/{percent}"
        memberships_path = root / "memberships" / month / "membership-seed0.csv"
        edges_path = root / "snapshots" / month / "R.csv"
        for path in (memberships_path, edges_path):
            actual_hash = digest_file(path)
            if rate == 0 and actual_hash != inventory[path.relative_to(root).as_posix()]:
                raise ValueError("Source snapshot payload differs from its inventory")
            hashes[f"{prefix}/{path.name}"] = actual_hash
        groups = group_memberships(read_memberships(memberships_path), month=month)
        users = set().union(*groups.values())
        edges = read_edges(edges_path, expected_month=month, expected_users=users)
        return groups, ((edge.source_user_id, edge.target_user_id, edge.weight) for edge in edges)

    try:
        verified(args.stress_output)
        audit_path = args.stress_output / "graph_stress.json"
        for month in json.loads(audit_path.read_text(encoding="utf-8"))["months"]:
            source_manifests[month["feature_month"]] = month["source_manifest_sha256"]
        hashes["graph_stress.json"] = digest_file(audit_path)
        hashes["case_conditions.csv"] = digest_file(condition_path)
        with condition_path.open(encoding="utf-8", newline="") as stream:
            summary = prepare_observation_stress_review(
                csv.DictReader(stream), load_snapshot, args.output,
                token_key=args.token_key_file.read_bytes(), mask_seed=args.mask_seed,
                sampling_seed=args.sampling_seed, source_hashes=hashes,
            )
    except (OSError, ValueError, KeyError) as error:
        print(f"Review preparation stopped: {error}", file=sys.stderr)
        return 2
    print(json.dumps({"status": summary["status"], "cases": summary["case_count"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
