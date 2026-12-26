"""Matched reply loss: compare tracker states first, frozen forecasts second."""

import json
from collections import Counter, defaultdict
from pathlib import Path
from random import Random
from statistics import mean

from reddit_sna.data.archive import digest_file
from reddit_sna.evaluation import observation_mechanism as graph_runner
from reddit_sna.evaluation.observation_mechanism import COHORTS, PROTOCOL_SHA256, replay
from reddit_sna.evaluation.observation_stress_metrics import (
    PROPOSED, CONTROLS, SEEDS, case_key, input_provenance, read_verified_rows, write_rows,
)
from reddit_sna.evaluation.research import EVENTS, KEY, score
from reddit_sna.pipelines.study_preparation import seal, verified

MECHANISMS = ("uniform", "actor")
POLICIES = ("reclustered", "fixed_partition")
ZERO = ("zero", "zero", 42)
MODEL_PAIR = (PROPOSED, CONTROLS[-1])
MONTH = KEY.index("label_month")


def index_replay(rows):
    """Use all source keys, including those on which GED abstained."""
    panels = defaultdict(dict)
    for row in rows:
        key = case_key(row)
        arm = row["mechanism"], row["condition"], int(row["mask_seed"])
        state = row["label"] or "unresolved"
        expected_status = "unresolved" if not row["label"] else "resolved"
        if (row["status"] != expected_status or (row["label"] and state not in EVENTS)
                or float(row["mask_rate"]) != (0 if arm == ZERO else 0.30)):
            raise ValueError("Inconsistent event, eligibility or mask rate")
        if key in panels[arm]:
            raise ValueError("Duplicate case within a mechanism arm")
        panels[arm][key] = state
    required = {ZERO} | {(kind, policy, seed) for kind in MECHANISMS
                          for policy in POLICIES for seed in SEEDS}
    if set(panels) != required or any(panel.keys() != panels[ZERO].keys() for panel in panels.values()):
        raise ValueError("Missing mechanism conditions or mismatched source keys")
    return panels


def frozen_forecasts(rows, original):
    """Only originally resolved cases have forecasts. Check each complete model run."""
    expected = {key for key, label in original.items() if label in EVENTS}
    forecasts = defaultdict(dict)
    for row in rows:
        if row["model"] not in MODEL_PAIR:
            continue
        unit = row["model"], int(row["seed"])
        key = case_key(row)
        if (key not in expected or row["y_true"] != original[key] or key in forecasts[unit]
                or row["y_pred"] not in EVENTS or row["fallback"] not in ("0", "1")):
            raise ValueError("Duplicate or unmatched frozen forecast")
        forecasts[unit][key] = row
    if (set(forecasts) != {(m, s) for m in MODEL_PAIR for s in SEEDS}
            or any(panel.keys() != expected for panel in forecasts.values())):
        raise ValueError("Incomplete forecast panel")
    return forecasts, expected


def block_interval(monthly):
    """Paired descriptive interval, conditional on three masks and the observed window."""
    if len(monthly) < 3:
        raise ValueError("Need at least three consecutive months")
    rng = Random(2026)
    draws = []
    for _ in range(2000):
        sample = []
        while len(sample) < len(monthly):
            first = rng.randrange(len(monthly) - 2)
            sample.extend(monthly[first:first + 3])
        draws.append(mean(sample[:len(monthly)]))
    draws.sort()

    def quantile(q):
        pos = (len(draws) - 1) * q
        i = int(pos)
        return draws[i] + (pos - i) * (draws[i + 1] - draws[i])

    return quantile(.025), quantile(.975)


def paired_changes(cohort, panels):
    """Average paired mask contrasts within months before averaging months equally."""
    months = defaultdict(list)
    zero = panels[ZERO]
    for key in sorted(zero):
        months[key[MONTH]].append(key)
    paired, summaries, transitions = [], [], []
    for policy in POLICIES:
        monthly = []
        for month, keys in sorted(months.items()):
            contrasts = []
            for seed in SEEDS:
                changes = {}
                for kind in MECHANISMS:
                    panel = panels[kind, policy, seed]
                    counts = Counter((zero[key], panel[key]) for key in keys)
                    changes[kind] = sum(n for (a, b), n in counts.items() if a != b)
                    for (before, after), n in sorted(counts.items()):
                        transitions.append(dict(cohort=cohort, policy=policy, month=month, mask_seed=seed,
                                                mechanism=kind, before=before, after=after, n=n))
                delta = 100 * (changes["actor"] - changes["uniform"]) / len(keys)
                contrasts.append(delta)
                paired.append(dict(cohort=cohort, policy=policy, month=month, mask_seed=seed,
                                   cases=len(keys), uniform_changed=changes["uniform"],
                                   actor_changed=changes["actor"], difference_pp=delta))
            monthly.append(mean(contrasts))
        lower, upper = block_interval(monthly)
        subset = [r for r in paired if r["policy"] == policy]
        summaries.append(dict(cohort=cohort, policy=policy, months=len(months), cases=len(zero),
                              uniform_pct=mean(100 * row["uniform_changed"] / row["cases"] for row in subset),
                              actor_pct=mean(100 * row["actor_changed"] / row["cases"] for row in subset),
                              difference_pp=mean(monthly), lower_pp=lower, upper_pp=upper,
                              positive_months=sum(x > 0 for x in monthly),
                              negative_months=sum(x < 0 for x in monthly)))
    return dict(paired_months=paired, contrasts=summaries, transitions=transitions)


def forecast_sensitivity(cohort, panels, forecasts, eligible):
    """Measure changes in scoring labels only, on the declared reclustered panels."""
    arms = [ZERO] + sorted(arm for arm in panels if arm[1] == "reclustered")
    resolved = {arm: {k for k, label in panels[arm].items() if label in EVENTS} for arm in arms}
    common = set.intersection(*resolved.values())
    if not common:
        raise ValueError("Empty common prediction panel")
    coverage, scores, classes = [], [], []
    for arm in arms:
        labels = panels[arm]
        condition_keys = resolved[arm] & eligible
        axis = dict(cohort=cohort, mechanism=arm[0], mask_seed=arm[2])
        coverage.append(dict(**axis, cases=len(labels), resolved=len(resolved[arm]),
                             originally_eligible=len(eligible), lost=len(eligible - resolved[arm]),
                             gained_without_forecasts=len(resolved[arm] - eligible),
                             paired=len(condition_keys), common=len(common)))
        for panel, selected in (("condition_eligible", condition_keys), ("common", common)):
            keys = sorted(selected)
            for (model, seed), rows in sorted(forecasts.items()):
                baseline = score([rows[key] for key in keys])
                after = score([dict(rows[key], y_true=labels[key]) for key in keys])
                unit = dict(**axis, panel=panel, n=len(keys), model=model, model_seed=seed)
                scores.append(dict(**unit, zero_f1=baseline["macro_f1_six"], masked_f1=after["macro_f1_six"]))
                for event in EVENTS:
                    initial, current = baseline["per_class"][event], after["per_class"][event]
                    classes.append(dict(**unit, event=event, zero_support=initial["support"],
                                        masked_support=current["support"], zero_f1=initial["f1"],
                                        masked_f1=current["f1"]))
    return dict(coverage=coverage, scores=scores, class_scores=classes)


def summarize_masks(cohort, rows, months):
    """The edge budget is matched. Weight and endpoint losses are outcomes."""
    seen = set()
    results = []
    for row in rows:
        month, mechanism, seed = row["label_month"], row["mechanism"], int(row["mask_seed"])
        key = month, mechanism, seed
        if key in seen:
            raise ValueError("Duplicate mask diagnostics")
        seen.add(key)
        pairs, removed = int(row["original_edges"]), int(row["removed_edges"])
        users, lost = int(row["original_users"]), int(row["lost_endpoints"])
        weight, dropped = float(row["original_weight"]), float(row["dropped_weight"])
        budget = 0 if mechanism == "zero" else pairs * 30 // 100
        if (float(row["mask_rate"]) != (0 if mechanism == "zero" else .30)
                or (mechanism == "zero" and (lost or dropped))
                or pairs <= 0 or users <= 0 or not 0 <= lost <= users or not 0 <= dropped <= weight
                or weight <= 0 or removed != budget or int(row["remaining_edges"]) != pairs - removed
                or int(row["remaining_users"]) != users - lost):
            raise ValueError("Invalid removal budget or exposure audit")
        results.append(dict(cohort=cohort, label_month=month, mechanism=mechanism, mask_seed=seed,
                            pairs=pairs, removed=removed, weight=weight, removed_weight=dropped,
                            removed_weight_pct=100 * dropped / weight, users=users, lost_endpoints=lost,
                            lost_endpoint_pct=100 * lost / users))
    required = {(month, kind, seed) for month in months for kind in MECHANISMS for seed in SEEDS}
    if seen != required | {(month, "zero", ZERO[2]) for month in months}:
        raise ValueError("Incomplete monthly mask diagnostics")
    for month in months:
        budgets = {(r["pairs"], r["users"], r["weight"]) for r in results if r["label_month"] == month}
        if len(budgets) != 1:
            raise ValueError("Conditions do not share the same monthly graph")
    return results


def analyze(cohort, stages, graph):
    """Join the sealed replay against the pinned source labels and prediction inventory."""
    config = COHORTS[cohort]
    samples_sha, prediction_sha = config["samples_sha256"], config["evaluation_sha256"]
    samples = stages / "evaluation-samples" / "attempt-001"
    predictions = stages / "evaluation" / "attempt-001"
    for path, expected in ((samples, samples_sha), (predictions, prediction_sha)):
        if digest_file(path / "complete.json") != expected:
            raise ValueError("Unexpected input manifest")
    inventory = verified(graph)
    metadata = json.loads((graph / "graph_mechanism.json").read_text(encoding="utf-8"))
    if (inventory.get("stage") != "observation-mechanism-graph" or inventory.get("cohort") != cohort
            or metadata["protocol_sha256"] != PROTOCOL_SHA256
            or metadata["cohort"] != cohort
            or metadata["implementation_sha256"] != digest_file(Path(graph_runner.__file__))
            or metadata["replay_helper_sha256"] != digest_file(Path(replay.__file__))
            or metadata["sample_manifest_sha256"] != samples_sha
            or metadata["evaluation_manifest_sha256"] != prediction_sha):
        raise ValueError("Unexpected graph, protocol or cohort binding")
    graph_file = graph / "case_conditions.csv"
    panels = index_replay(read_verified_rows(graph_file, {"sha256": inventory["artifact_hashes"][graph_file.name]}))
    months = set(config["months"])
    count = sum(config["support"].values())
    resolved = count - config["support"]["unresolved"]
    original = panels[ZERO]
    source = read_verified_rows(samples / "labels.csv", input_provenance(samples / "labels.csv", "labels.csv", "samples"))
    window = [r for r in source if r["label_month"] in months]
    if (len(window) != count or len(original) != count or {k[MONTH] for k in original} != months
            or {case_key(r): r["label"] or "unresolved" for r in window} != original):
        raise ValueError("Replay does not match the locked zero panel")
    provenance = input_provenance(predictions / "predictions.csv", "predictions.csv", "evaluation")
    forecasts, eligible = frozen_forecasts(read_verified_rows(predictions / "predictions.csv", provenance), original)
    if len(eligible) != resolved:
        raise ValueError("Prediction denominator drifted")
    tables = paired_changes(cohort, panels)
    rows = read_verified_rows(graph / "mask_diagnostics.csv",
                              {"sha256": inventory["artifact_hashes"]["mask_diagnostics.csv"]})
    tables["exposure"] = summarize_masks(cohort, rows, months)
    tables.update(forecast_sensitivity(cohort, panels, forecasts, eligible))
    return tables, dict(labels=samples_sha, predictions=prediction_sha,
                        graph=digest_file(graph / "complete.json"), cases=inventory["artifact_hashes"][graph_file.name])


def render_contrasts(rows, destination):
    """Draw separate descriptive ranges for each cohort on a shared signed axis."""
    from matplotlib.figure import Figure

    figure = Figure(figsize=(9, 3.9), layout="constrained")
    ax = figure.subplots()
    ax.axvline(0, color="#607483", linewidth=1.0, linestyle="--")
    ax.set_axisbelow(True)
    ax.grid(axis="x", color="#e3e9ed")
    ticks, names = [], []
    for y, row in zip((3.3, 2.5, 1.1, 0.3), rows, strict=True):
        primary = row["policy"] == "reclustered"
        color = "#155678" if primary else "#9a5521"
        point, low, high = (row[key] for key in ("difference_pp", "lower_pp", "upper_pp"))
        ax.hlines(y, low, high, color=color, linewidth=2)
        ax.scatter(point, y, color=color, s=60, marker="o" if primary else "s", zorder=3)
        ax.text(high + .05, y, f"{point:+.2f}", color=color, va="center", fontsize=10)
        name = "Original" if row["cohort"] == "original" else "ApplyingToCollege"
        ticks.append(y)
        names.append(f"{name}   /   " + ("Leiden rerun" if primary else "Fixed assignments"))
    left = min(0, *(row["lower_pp"] for row in rows))
    right = max(0, *(row["upper_pp"] for row in rows))
    margin = max(.6, (right - left) * .2)
    ax.set(xlim=(left - margin / 2, right + margin), ylim=(-.25, 3.9))
    ax.set_yticks(ticks, names)
    ax.set_xlabel("Actor minus uniform: difference in outcome changes (percentage points)")
    figure.suptitle("Which GED labels change when 30% of reply pairs are hidden?",
                    weight="bold", fontsize=13)
    for side in ("right", "top", "left"):
        ax.spines[side].set_visible(False)
    ax.tick_params(axis="y", length=0)
    figure.supxlabel("Bars show descriptive 95% intervals from paired three-month blocks.", fontsize=9)
    figure.savefig(destination, dpi=180, facecolor="white")


def export_study(artifacts: Path, run: Path, destination: Path):
    """Publish only paired counts and aggregated diagnostics, excluding case identifiers."""
    if destination.exists() or any(destination.resolve().is_relative_to(root.resolve()) for root in
                                   (artifacts, run / "original" / "graph", run / "admissions" / "graph")):
        raise ValueError("Use a fresh output outside the sealed input store")
    aggregated, provenance = defaultdict(list), {}
    for cohort, config in COHORTS.items():
        tables, provenance[cohort] = analyze(cohort, artifacts / config["stages"], run / cohort / "graph")
        for name, rows in tables.items():
            aggregated[name].extend(rows)
    destination.mkdir(parents=True, exist_ok=False)
    for name, rows in aggregated.items():
        write_rows(destination / f"{name}.csv", rows)
    render_contrasts(aggregated["contrasts"], destination / "paired_contrasts.png")
    seal(destination, {"status": "complete", "stage": "observation-mechanism-analysis",
                       "sources": provenance, "analysis_sha256": digest_file(Path(__file__)),
                       "protocol_sha256": PROTOCOL_SHA256, "mask_seeds": list(SEEDS), "bootstrap_seed": 2026,
                       "draws": 2000, "block_months": 3, "primary": "reclustered actor minus uniform pp"})
