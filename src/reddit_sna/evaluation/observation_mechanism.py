"""Locked, matched-budget destination masks for two sealed Reddit cohorts.

Only graph replay lives here. Scores and inferential summaries are downstream.
Detailed snapshots contain local identifiers and must remain local.
"""

import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
from math import fsum
from pathlib import Path
import random

from reddit_sna.contracts import Event, shift_month
from reddit_sna.data.archive import digest_file
from reddit_sna.evaluation import observation_stress_graph as replay
from reddit_sna.graphs.provenance import ORDERED_GRAPH_PROTOCOL
from reddit_sna.pipelines.study_preparation import seal, verified
from reddit_sna.pipelines.study_resources import json_write
from reddit_sna.pipelines.study_samples import load_month, read_csv, write_csv
from reddit_sna.tracking.ged import importance

COHORTS = {
    "original": {
        "stages": "temporal/activity-study-001/stages",
        "months": replay.LABEL_MONTHS,
        "support": replay.FROZEN_SUPPORT,
        "samples_sha256": "7729535bd610d59154e849b4893b3dfb274db4001115e5d27219bcef17977a0c",
        "evaluation_sha256": "29ae05c85a884a74465eb6b67ebd001f3bfed0823fc6425ab37d34546d7302ac",
    },
    "admissions": {
        "stages": "prospective/college-admissions-001/stages",
        "months": tuple(f"{year}-{month:02d}" for year in (2017, 2018)
                        for month in range(1, 13) if year == 2017 or month <= 9),
        "support": {"dissolve": 781, "grow": 6, "merge": 6, "shrink": 42,
                    "split": 6, "stable": 2, "unresolved": 440},
        "samples_sha256": "404f38704744e8a27a92e7d801f82c8f213e86b501d430dd098ce98cb70fc7e3",
        "evaluation_sha256": "85f42e9cba74d3424b272c975a2658b356de0a1b036dc4addff5b73ec04cb386",
    },
}
PRIOR_GRAPH_SHA256 = "a923f905cef808af6973829bac7d53936fc61d43c2ad6c5f56fa5a13c59279b9"
PROTOCOL_SHA256 = "d5e45688435677d5e3fc44143bac13fce5e2c67d97b207fb8bd85c69edaeeeb2"


def actor_edge_order(edges, month, seed):
    """Rank each pair by its earliest shuffled endpoint, then independent tie order.

    Canonical pair sorting and the shipped duplicate check precede randomization.
    Namespaced streams fix the account permutation independently of edge ties.
    """
    ties = replay.edge_order(edges, month, f"{seed}:actor:ties")
    actors = sorted(replay.active_users(ties))
    random.Random(f"{month}:{seed}:actor:accounts").shuffle(actors)
    rank = {uid: index for index, uid in enumerate(actors)}
    # Python's stable sort preserves the independently randomized tie order.
    return sorted(ties, key=lambda edge: min(rank[uid] for uid in replay.edge_pair(edge)))


def mask_diagnostics(original, retained, percent):
    """Check exact pair loss and untouched weights; separate endpoint/weight loss."""
    before = {replay.edge_pair(edge): edge.weight for edge in original}
    after = {replay.edge_pair(edge): edge.weight for edge in retained}
    if len(before) != len(original) or len(after) != len(retained):
        raise ValueError("Masks require unique undirected edges")
    if (len(before) - len(after) != len(before) * percent // 100
            or any(pair not in before or before[pair] != weight for pair, weight in after.items())):
        raise ValueError("Mask budget or surviving weights differ")
    total_weight = fsum(before.values())
    dropped_weight = fsum(weight for pair, weight in before.items() if pair not in after)
    original_users, remaining_users = replay.active_users(original), replay.active_users(retained)
    return {
        "original_edges": len(before), "removed_edges": len(before) - len(after),
        "remaining_edges": len(after), "original_weight": total_weight,
        "dropped_weight": dropped_weight, "remaining_weight": fsum(after.values()),
        "dropped_weight_fraction": dropped_weight / total_weight if total_weight else 0.0,
        "original_users": len(original_users), "remaining_users": len(remaining_users),
        "lost_endpoints": len(original_users - remaining_users),
    }


def canonical_cases(samples, config):
    """Retain the full observable source population, including unresolved cases."""
    info = verified(samples)
    canonical = {month: {} for month in config["months"]}
    support = Counter()
    for row in read_csv(samples / "labels.csv"):
        if row["label_month"] not in canonical:
            continue
        month, cid, label = row["label_month"], row["community_id"], row["label"]
        if (not all(row[key] for key in replay.KEY) or cid in canonical[month]
                or row["feature_month"] != shift_month(month, -1)
                or row["reference_id"] != info["reference_id"]
                or row["label_reference_id"] != info["label_reference_id"]
                or row["eligible"] != str(int(bool(label)))
                or (label and label not in Event._value2member_map_)
                or row["reason"] == "final_snapshot_censored"):
            raise ValueError("Invalid frozen observable case key or eligibility")
        canonical[month][cid] = row
        support[label or "unresolved"] += 1
    if dict(support) != config["support"] or any(not rows for rows in canonical.values()):
        raise ValueError("Frozen cohort support differs")
    return canonical


def verify_inputs(root, cohort):
    """Verify locked manifests, complete payloads and every relevant monthly binding."""
    config = COHORTS[cohort]
    stages = root / config["stages"]
    inputs = {}
    for name in ("samples", "evaluation"):
        directory = stages / ("evaluation-samples" if name == "samples" else name) / "attempt-001"
        expected = config[f"{name}_sha256"]
        if digest_file(directory / "complete.json") != expected:
            raise ValueError(f"Locked {name} manifest differs")
        inputs[name] = verified(directory)
    if inputs["evaluation"]["sample_manifest_sha256"] != config["samples_sha256"]:
        raise ValueError("Evaluation sample binding differs")
    months = sorted(set(config["months"]) | {shift_month(m, -1) for m in config["months"]})
    binding = {}
    for month in months:
        directory = stages / f"month-{month}" / "attempt-001"
        actual = digest_file(directory / "complete.json")
        if inputs["samples"]["input_month_manifests"].get(month) != actual:
            raise ValueError(f"Frozen monthly binding differs for {month}")
        info = verified(directory)
        if info.get("month") != month:
            raise ValueError("Frozen monthly key differs")
        binding[month] = actual
    # This is provenance verification only: no prior mask output is reused.
    if digest_file(root / "observation-stress-study/graph-v1/complete.json") != PRIOR_GRAPH_SHA256:
        raise ValueError("Locked prior graph manifest differs")
    return binding


def snapshot_path(output, month, mechanism, seed):
    return Path(output) / "monthly" / month / mechanism / f"seed-{seed}" / "mask-30"


def study_month(stages, output, month, canonical):
    """Replay zero, uniform and actor masks through the unchanged graph/GED helpers."""
    source_month = shift_month(month, -1)
    source_path = stages / f"month-{source_month}" / "attempt-001"
    target_path = stages / f"month-{month}" / "attempt-001"
    source_groups, source_edges = load_month(source_path, source_month)
    target_groups, target_edges = load_month(target_path, month)
    graph = json.loads((target_path / "snapshots.json").read_text(encoding="utf-8"))
    if graph["graph_protocol"] != ORDERED_GRAPH_PROTOCOL:
        raise ValueError("Mechanism replay requires the frozen node-order protocol")
    node_order = read_csv(target_path / "snapshots" / month / "node_order.csv")
    source_weights = importance(source_groups, source_edges)
    source_internal = replay.internal_edges(source_groups, source_edges)

    def evidence(groups, edges):
        return replay.evidence_rows(source_groups, source_weights, source_internal, groups, edges)

    zero_path = Path(output) / "monthly" / month / "zero"
    zero_path.mkdir(parents=True)
    versions, graph_hash = replay.run_leiden(target_path / "snapshots", zero_path / "memberships", month, graph)
    zero_groups = replay.read_memberships(zero_path / "memberships" / month / "membership-seed0.csv", target_edges)
    zero = evidence(zero_groups, target_edges)
    replay.verify_zero_mask(canonical, target_groups, zero_groups, zero)
    rows = [dict(row, mechanism="zero") for row in replay.month_case_rows(canonical, zero, "zero", 0, 42)]
    diagnostics = [dict(label_month=month, mechanism="zero", mask_seed=42, mask_rate="0.00",
                        graph_sha256=graph_hash, **mask_diagnostics(target_edges, target_edges, 0))]
    for seed in replay.MASK_SEEDS:
        for mechanism, order_fn in (("uniform", replay.edge_order), ("actor", actor_edge_order)):
            order = order_fn(target_edges, month, seed)
            if order != order_fn(reversed(target_edges), month, seed):
                raise ValueError("Mask depends on input row order")
            edges = replay.masked_edges(order, 30)
            diagnostic = mask_diagnostics(target_edges, edges, 30)
            path = snapshot_path(output, month, mechanism, seed)
            replay.write_masked_snapshot(path, month, edges, node_order)
            _, graph_hash = replay.run_leiden(path / "snapshots", path / "memberships", month, graph)
            groups = replay.read_memberships(path / "memberships" / month / "membership-seed0.csv", edges)
            for condition, membership in (("reclustered", groups),
                                           ("fixed_partition", replay.fixed_membership(target_groups, edges))):
                rows.extend(dict(row, mechanism=mechanism) for row in replay.month_case_rows(
                    canonical, evidence(membership, edges), condition, 30, seed))
            diagnostics.append(dict(label_month=month, mechanism=mechanism, mask_seed=seed,
                                    mask_rate="0.30", graph_sha256=graph_hash, **diagnostic))
    print(f"Complete graph month {month}: zero verified, six fresh masks", flush=True)
    return rows, diagnostics, {"label_month": month, "feature_month": source_month,
        "zero_mask_verified": True, "input_row_order_verified": True, "versions": versions,
        "source_manifest_sha256": digest_file(source_path / "complete.json"),
        "target_manifest_sha256": digest_file(target_path / "complete.json")}


def run_observation_mechanism(root, output, cohort, *, workers=3, protocol):
    """Create a fresh sealed 13-condition panel after verifying the locked inputs."""
    root, output, protocol = Path(root).resolve(), Path(output).resolve(), Path(protocol)
    if output == root or output.is_relative_to(root) or root.is_relative_to(output):
        raise ValueError("Output must be separate from read-only input artifacts")
    if workers not in (1, 2, 3):
        raise ValueError("Expected one to three workers")
    if digest_file(protocol) != PROTOCOL_SHA256:
        raise ValueError("Locked CP1 protocol differs")
    binding = verify_inputs(root, cohort)
    config = COHORTS[cohort]
    stages = root / config["stages"]
    canonical = canonical_cases(stages / "evaluation-samples/attempt-001", config)
    output.mkdir(parents=True, exist_ok=False)
    print(f"Start {cohort}: sealed inputs verified, {len(binding)} bound snapshots, {workers} workers", flush=True)
    rows, diagnostics, months = [], [], []
    with ProcessPoolExecutor(max_workers=workers) as pool:
        jobs = [pool.submit(study_month, stages, output, month, canonical[month]) for month in config["months"]]
        for job in as_completed(jobs):
            month_rows, month_diagnostics, inventory = job.result()
            rows.extend(month_rows)
            diagnostics.extend(month_diagnostics)
            months.append(inventory)
    if len(rows) != sum(config["support"].values()) * 13:
        raise ValueError("Incomplete case condition population")
    if verify_inputs(root, cohort) != binding or digest_file(protocol) != PROTOCOL_SHA256:
        raise ValueError("Frozen inputs changed during replay")
    rows.sort(key=lambda row: tuple(str(row[k]) for k in (*replay.KEY, "mechanism", "condition", "mask_seed")))
    diagnostics.sort(key=lambda row: (row["label_month"], row["mechanism"], row["mask_seed"]))
    write_csv(output / "case_conditions.csv", rows)
    write_csv(output / "mask_diagnostics.csv", diagnostics)
    json_write(output / "graph_mechanism.json", {
        "cohort": cohort, "protocol_sha256": PROTOCOL_SHA256, "workers": workers,
        "scope": "Synthetic observation loss on operational GED labels; detailed graphs remain local",
        "uniform_rng": "Shipped edge_order(month, seed), unchanged",
        "actor_rng": {"accounts": "{month}:{seed}:actor:accounts", "ties": "{month}:{seed}:actor:ties"},
        "actor_order": "Minimum shuffled endpoint rank, then independently shuffled pair rank",
        "mask_seeds": replay.MASK_SEEDS, "mask_percent": 30, "case_condition_rows": len(rows),
        "frozen_support": config["support"], "input_month_manifests": binding,
        "sample_manifest_sha256": config["samples_sha256"],
        "evaluation_manifest_sha256": config["evaluation_sha256"],
        "prior_graph_manifest_sha256": PRIOR_GRAPH_SHA256, "prior_results_reused": False,
        "reclustered": "Shipped weighted Leiden RBConfiguration gamma 1, seed 0",
        "fixed_partition": "Original destination memberships restricted to surviving endpoints",
        "tracker": {"alpha": 0.5, "beta": 0.5, "dissolve": 0.1},
        "months": sorted(months, key=lambda row: row["label_month"]),
        "implementation_sha256": digest_file(Path(__file__)),
        "replay_helper_sha256": digest_file(Path(replay.__file__)),
    })
    result = seal(output, {"status": "complete", "stage": "observation-mechanism-graph",
                           "cohort": cohort, "months": config["months"]})
    print(f"Sealed {cohort}: {len(rows)} case rows", flush=True)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifacts", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--cohort", choices=tuple(COHORTS), required=True)
    parser.add_argument("--workers", type=int, choices=(1, 2, 3), default=3)
    parser.add_argument("--protocol", type=Path, required=True)
    args = parser.parse_args()
    run_observation_mechanism(args.artifacts, args.output, args.cohort, workers=args.workers, protocol=args.protocol)


if __name__ == "__main__":
    main()
