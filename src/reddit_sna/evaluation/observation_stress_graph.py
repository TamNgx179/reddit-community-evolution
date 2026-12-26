"""Replay frozen GED labels under seeded destination reply-edge removal."""

import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import csv
from hashlib import sha256
import json
from pathlib import Path
import random

from reddit_sna.contracts import Event, SnapshotEdge, shift_month
from reddit_sna.data.archive import digest_file
from reddit_sna.detection.leiden import detect_snapshots
from reddit_sna.graphs.provenance import EDGE_COLUMNS, ORDERED_GRAPH_PROTOCOL
from reddit_sna.pipelines.study_preparation import seal, verified
from reddit_sna.pipelines.study_resources import json_write
from reddit_sna.pipelines.study_samples import load_month, read_csv, write_csv
from reddit_sna.tracking.ged import importance, transitions

MASK_SEEDS = (42, 43, 44)
MASK_PERCENTS = (15, 30)
LABEL_MONTHS = tuple(f"2018-{month:02d}" for month in range(1, 10))
KEY = ("reference_id", "feature_month", "community_id", "label_month", "label_reference_id")
FROZEN_SUPPORT = {
    "dissolve": 1167, "grow": 19, "merge": 15, "shrink": 25, "split": 39,
    "stable": 4, "unresolved": 563,
}
EDGE_FIELDS = (*EDGE_COLUMNS,)
ORDER_FIELDS = ("month", "user_id", "order_key")


def edge_pair(edge):
    return tuple(sorted((edge.source_user_id, edge.target_user_id)))


def edge_order(edges, month, seed):
    """Assign a single reproducible removal order for the two nested masks."""
    ordered = sorted(edges, key=edge_pair)
    if len({edge_pair(edge) for edge in ordered}) != len(ordered):
        raise ValueError("Nested masks require unique undirected edges")
    random.Random(f"{month}:{seed}").shuffle(ordered)
    return ordered


def masked_edges(ordered, percent):
    """Remove floor(percent × edge count / 100) pairs with their full weight."""
    return sorted(ordered[len(ordered) * percent // 100:], key=edge_pair)


def active_users(edges):
    return {uid for edge in edges for uid in edge_pair(edge)}


def fixed_membership(groups, edges):
    """Keep original assignments for users with at least one surviving reply."""
    observed = active_users(edges)
    return {cid: remaining for cid, users in groups.items() if (remaining := users & observed)}


def internal_edges(groups, edges):
    owners = {uid: cid for cid, users in groups.items() for uid in users}
    result = defaultdict(set)
    for edge in edges:
        left, right = edge_pair(edge)
        cid = owners.get(left)
        if cid is not None and cid == owners.get(right):
            result[cid].add((left, right))
    return result


def evidence_rows(source_groups, source_weights, source_internal, target_groups, edges):
    """Track transitions and retain compact counts for paired case diagnostics."""
    endpoints = active_users(edges)
    observed_internal = internal_edges(source_groups, edges)
    links, labels, reasons, pairs = transitions(
        source_groups, target_groups, source_weights, importance(target_groups, edges)
    )
    overlap = Counter()
    for pair in pairs:
        cid = pair["source_community_id"]
        overlap[cid] = max(overlap[cid], pair["shared_members"])
    results = {}
    for cid, members in source_groups.items():
        baseline_edges = source_internal.get(cid, set())
        current_edges = observed_internal.get(cid, set())
        label = labels[cid]
        results[cid] = {
            "size": len(members),
            "status": "resolved" if label else "unresolved",
            "label": label.value if label else "",
            "reason": reasons[cid],
            "observed_members": len(members & endpoints),
            "retained_internal_edges": len(baseline_edges & current_edges),
            "accepted_successors": len(links[cid]),
            "largest_overlap_members": overlap[cid],
            "source_internal_edges": len(baseline_edges),
            "observed_internal_edges": len(current_edges),
        }
    return results


def partition_signature(groups):
    """Compare memberships independently of Leiden's local community IDs."""
    return {frozenset(users) for users in groups.values()}


def verify_zero_mask(expected, original_groups, replay_groups, actual):
    if partition_signature(original_groups) != partition_signature(replay_groups):
        raise ValueError("Zero-mask Leiden partition differs from sealed membership")
    if set(expected) != set(actual):
        raise ValueError("Zero-mask case keys differ from sealed cases")
    for cid, row in expected.items():
        result = actual[cid]
        eligible = str(int(result["status"] == "resolved"))
        if (row["label"], row["reason"], row["eligible"], int(row["size"])) != (
            result["label"], result["reason"], eligible, result["size"]
        ):
            raise ValueError(f"Zero-mask label, eligibility, reason, or size differs for {cid}")


def read_memberships(path, edges):
    groups = defaultdict(set)
    seen = set()
    for row in read_csv(path):
        uid = row["user_id"]
        if uid in seen or row["month"] != path.parent.name:
            raise ValueError("Invalid replayed membership")
        seen.add(uid)
        groups[row["community_id"]].add(uid)
    if seen != active_users(edges):
        raise ValueError("Replayed membership must cover the retained reply endpoints")
    return dict(groups)


def snapshot_path(output, month, mask_percent, seed):
    return Path(output) / "monthly" / month / f"seed-{seed}" / f"mask-{mask_percent}"


def load_condition_snapshot(output, month, mask_rate, seed):
    """Read local positive-mask evidence for a selected diagnostic case."""
    percent = round(float(mask_rate) * 100)
    if percent not in MASK_PERCENTS or int(seed) not in MASK_SEEDS:
        raise ValueError("Expected a configured positive-mask snapshot")
    path = snapshot_path(output, month, percent, int(seed))
    edges = [
        SnapshotEdge(month, row["source_user_id"], row["target_user_id"], float(row["weight"]))
        for row in read_csv(path / "snapshots" / month / "R.csv")
    ]
    return read_memberships(path / "memberships" / month / "membership-seed0.csv", edges), edges


def write_masked_snapshot(path, month, edges, original_order):
    month_path = path / "snapshots" / month
    month_path.mkdir(parents=True)
    observed = active_users(edges)
    write_csv(
        month_path / "R.csv",
        (dict(zip(EDGE_FIELDS, (month, *edge_pair(edge), edge.weight))) for edge in edges),
        EDGE_FIELDS,
    )
    write_csv(
        month_path / "node_order.csv",
        (row for row in original_order if row["user_id"] in observed),
        ORDER_FIELDS,
    )


def run_leiden(snapshots, memberships, month, graph):
    detection = detect_snapshots(
        snapshots, memberships, graph["identity_scope"], seeds=(0,), gamma=1.0,
        graph_protocol=graph["graph_protocol"], expected_months=[month],
    )
    return detection["versions"], detection["month_graphs"][0]["graph_sha256"]


def month_case_rows(canonical, evidence, condition, percent, seed):
    return [
        {
            **{key: canonical[cid][key] for key in KEY},
            "condition": condition,
            "mask_rate": f"{percent / 100:.2f}",
            "mask_seed": seed,
            **counts,
        }
        for cid, counts in sorted(evidence.items())
    ]


def study_month(stages, output, month, canonical):
    source_month = shift_month(month, -1)
    source_path = stages / f"month-{source_month}" / "attempt-001"
    target_path = stages / f"month-{month}" / "attempt-001"
    target_snapshot = target_path / "snapshots" / month
    source_groups, source_edges = load_month(source_path, source_month)
    target_groups, target_edges = load_month(target_path, month)
    graph = json.loads((target_path / "snapshots.json").read_text(encoding="utf-8"))
    if graph["graph_protocol"] != ORDERED_GRAPH_PROTOCOL:
        raise ValueError("Observation stress requires the frozen node-order protocol")
    ordered_nodes = read_csv(target_snapshot / "node_order.csv")
    source_weights = importance(source_groups, source_edges)
    source_internal = internal_edges(source_groups, source_edges)

    def summarize(groups, edges):
        return evidence_rows(source_groups, source_weights, source_internal, groups, edges)

    def source_digest(path):
        return digest_file(path / "complete.json")

    zero_path = snapshot_path(output, month, 0, MASK_SEEDS[0])
    zero_path.mkdir(parents=True)
    versions, graph_hash = run_leiden(target_path / "snapshots", zero_path / "memberships", month, graph)
    replay = read_memberships(zero_path / "memberships" / month / "membership-seed0.csv", target_edges)
    zero_evidence = summarize(replay, target_edges)
    verify_zero_mask(canonical, target_groups, replay, zero_evidence)
    rows = month_case_rows(canonical, zero_evidence, "zero", 0, MASK_SEEDS[0])
    inventory = [{
        "mask_rate": 0, "mask_seed": MASK_SEEDS[0], "graph_sha256": graph_hash,
        "removed_edges": 0, "remaining_edges": len(target_edges),
        "remaining_users": len(active_users(target_edges)),
    }]

    for seed in MASK_SEEDS:
        order = edge_order(target_edges, month, seed)
        for percent in MASK_PERCENTS:
            path = snapshot_path(output, month, percent, seed)
            edges = masked_edges(order, percent)
            write_masked_snapshot(path, month, edges, ordered_nodes)
            _, graph_hash = run_leiden(path / "snapshots", path / "memberships", month, graph)
            replay = read_memberships(path / "memberships" / month / "membership-seed0.csv", edges)
            for condition, groups in (
                ("fixed_partition", fixed_membership(target_groups, edges)), ("reclustered", replay)
            ):
                rows.extend(month_case_rows(canonical, summarize(groups, edges), condition, percent, seed))
            inventory.append({
                "mask_rate": percent / 100, "mask_seed": seed, "graph_sha256": graph_hash,
                "removed_edges": len(target_edges) - len(edges), "remaining_edges": len(edges),
                "remaining_users": len(active_users(edges)),
            })
    return rows, {
        "label_month": month, "feature_month": source_month, "versions": versions,
        "source_manifest_sha256": source_digest(source_path),
        "target_manifest_sha256": source_digest(target_path),
        "original_target_edges": len(target_edges), "zero_mask_verified": True,
        "conditions": inventory,
    }


def canonical_cases(samples):
    """Fail closed on incomplete, duplicated, or out-of-domain frozen cases."""
    verified(samples)
    canonical = {month: {} for month in LABEL_MONTHS}
    references = set()
    support = Counter()
    for row in read_csv(samples / "labels.csv"):
        month = row["label_month"]
        if month not in canonical:
            continue
        cid = row["community_id"]
        label = row["label"]
        if (cid in canonical[month] or not cid or row["feature_month"] != shift_month(month, -1)
                or row["eligible"] != str(int(bool(label)))
                or (label and label not in Event._value2member_map_)):
            raise ValueError("Invalid frozen final-window case")
        canonical[month][cid] = row
        references.add((row["reference_id"], row["label_reference_id"]))
        support[label or "unresolved"] += 1
    if (len(references) != 1 or any(not value for value in next(iter(references)))
            or dict(support) != FROZEN_SUPPORT or any(not values for values in canonical.values())):
        raise ValueError("Frozen final-window support or reference differs")
    return canonical


def run_observation_stress(stages, output, *, workers=1):
    stages, output = Path(stages).resolve(), Path(output).resolve()
    if output == stages or output.is_relative_to(stages) or stages.is_relative_to(output):
        raise ValueError("Output must be separate from the input stages")
    samples = stages / "evaluation-samples" / "attempt-001"
    canonical = canonical_cases(samples)
    output.mkdir(parents=True, exist_ok=False)
    rows, inventory = [], []
    if workers == 1:
        results = (
            study_month(stages, output, month, canonical[month]) for month in LABEL_MONTHS
        )
        for month_rows, month_inventory in results:
            rows.extend(month_rows)
            inventory.append(month_inventory)
            print(f"Complete {month_inventory['label_month']}", flush=True)
    else:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            jobs = [
                pool.submit(study_month, stages, output, month, canonical[month])
                for month in LABEL_MONTHS
            ]
            for job in jobs:
                month_rows, month_inventory = job.result()
                rows.extend(month_rows)
                inventory.append(month_inventory)
                print(f"Complete {month_inventory['label_month']}", flush=True)
    write_csv(output / "case_conditions.csv", rows)
    json_write(output / "graph_stress.json", {
        "scope": "Retrospective stress of operational labels, not social ground truth",
        "masking": "Destination undirected reply pairs, nested uniform order per label month and seed",
        "fixed_partition": "Original target assignments restricted to remaining reply endpoints",
        "reclustered": "Weighted Leiden RBConfiguration at gamma 1 and seed 0",
        "tracker": {"alpha": 0.5, "beta": 0.5, "dissolve": 0.1},
        "frozen_support": FROZEN_SUPPORT, "mask_seeds": MASK_SEEDS, "mask_percents": MASK_PERCENTS,
        "label_artifact_sha256": digest_file(samples / "complete.json"),
        "case_condition_rows": len(rows), "months": inventory,
    })
    return seal(output, {"status": "complete", "stage": "observation-stress", "months": LABEL_MONTHS})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stages", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--workers", type=int, choices=(1, 2, 3), default=1)
    args = parser.parse_args()
    run_observation_stress(args.stages, args.output, workers=args.workers)


if __name__ == "__main__":
    main()
