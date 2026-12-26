"""Render one pre/post-mask focal community without exposing account IDs."""

import argparse
import csv
import json
import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


def read_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        yield from csv.DictReader(stream)


def community_key(row):
    return row["feature_month"], row["community_id"], row["label_month"]


def focal_members(path, community_id):
    return sorted(row["user_id"] for row in read_rows(path) if row["community_id"] == community_id)


def focal_graph(path, members):
    """Read focal edges and retain visibility through any reply edge."""
    member_set = set(members)
    visible, edges = set(), set()
    for row in read_rows(path):
        left, right = row["source_user_id"], row["target_user_id"]
        visible.update(member_set.intersection((left, right)))
        if left in member_set and right in member_set:
            edges.add(tuple(sorted((left, right))))
    return visible, edges


def choose_example(rows, excluded):
    """Choose a compact example with a changed outcome and fewer visible ties."""
    baseline = {community_key(row): row for row in rows if row["condition"] == "zero"}
    examples = []
    for row in rows:
        key = community_key(row)
        if (row["condition"] != "reclustered" or float(row["mask_rate"]) != 0.30
                or int(row["mask_seed"]) != 42 or key in excluded
                or not 3 <= int(row["size"]) <= 10):
            continue
        original = baseline[key]
        clean = int(original["observed_internal_edges"])
        remaining = int(row["observed_internal_edges"])
        if original["label"] != row["label"] and clean > remaining:
            examples.append((original, row))
    if not examples:
        raise ValueError("No non-review focal example meets the graph figure criteria")
    return min(examples, key=lambda pair: (
        pair[1]["status"] != "unresolved", int(pair[1]["size"]), community_key(pair[1])
    ))


def draw_case(path, members, panels):
    positions = {
        member: (math.cos(angle), math.sin(angle))
        for index, member in enumerate(members)
        for angle in [math.pi / 2 - 2 * math.pi * index / len(members)]
    }
    figure, axes = plt.subplots(1, 3, figsize=(9.3, 3.5), layout="constrained")
    for axis, (title, description, (visible, edges)) in zip(axes, panels, strict=True):
        for left, right in sorted(edges):
            x, y = zip(positions[left], positions[right], strict=True)
            axis.plot(x, y, color="#215d83", linewidth=2.6, zorder=1)
        for index, member in enumerate(members, 1):
            x, y = positions[member]
            seen = member in visible
            axis.scatter(x, y, s=360, c="#215d83" if seen else "#ffffff",
                         edgecolors="#215d83" if seen else "#687684", linewidths=1.5, zorder=2)
            axis.text(x, y, str(index), ha="center", va="center", size=10,
                      color="white" if seen else "#354451", zorder=3)
        axis.set(xlim=(-1.35, 1.35), ylim=(-1.35, 1.35), aspect="equal")
        axis.set_title(f"{title}\n{description}", fontsize=10, color="#183247")
        axis.axis("off")
    figure.suptitle("Observed replies within one original community", fontsize=15, weight="bold")
    figure.supxlabel("Filled nodes are visible in the reply graph. Lines are replies among focal members.",
                     fontsize=9, color="#354451")
    figure.savefig(path, dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(figure)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stages", type=Path, required=True)
    parser.add_argument("--graph", type=Path, required=True)
    parser.add_argument("--exclude", type=Path, required=True,
                        help="Private coordinator answer_key.json used only to exclude review cases")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    review = json.loads(args.exclude.read_text(encoding="utf-8"))
    original, masked = choose_example(list(read_rows(args.graph / "case_conditions.csv")),
                                      {community_key(answer["original_key"]) for answer in review})
    source, community, target = community_key(original)

    def frozen(month):
        return args.stages / f"month-{month}" / "attempt-001"

    members = focal_members(frozen(source) / "memberships" / source / "membership-seed0.csv", community)
    source_graph = focal_graph(frozen(source) / "snapshots" / source / "R.csv", members)
    clean_graph = focal_graph(frozen(target) / "snapshots" / target / "R.csv", members)
    mask_graph = focal_graph(args.graph / "monthly" / target / "seed-42" / "mask-30"
                             / "snapshots" / target / "R.csv", members)
    if (len(members) != int(original["size"]) or
            len(source_graph[1]) != int(original["source_internal_edges"]) or
            len(clean_graph[1]) != int(original["observed_internal_edges"]) or
            len(mask_graph[1]) != int(masked["observed_internal_edges"]) or
            not mask_graph[1] <= clean_graph[1]):
        raise ValueError("Figure evidence differs from graph study")
    args.output.mkdir(parents=True, exist_ok=True)
    labels = [original["label"] or original["status"], masked["label"] or masked["status"]]
    draw_case(args.output / "focal_edge_loss.png", members, [
        (f"Source month ({source})", "Original membership", source_graph),
        (f"Target month ({target})", f"Tracker outcome: {labels[0]}", clean_graph),
        ("Same target month, 30% edges removed", f"Tracker outcome: {labels[1]}", mask_graph),
    ])
    summary = dict(feature_month=source, label_month=target, source_members=len(members),
                   tracker_outcomes=labels, visible_members=[len(graph[0]) for graph in
                   (source_graph, clean_graph, mask_graph)], internal_edges=[len(graph[1]) for graph in
                   (source_graph, clean_graph, mask_graph)], mask_rate=0.30, mask_seed=42)
    (args.output / "focal_edge_loss.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
