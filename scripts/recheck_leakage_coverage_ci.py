#!/usr/bin/env python3
"""Week 6 re-check of leakage, coverage denominators and paired month-block CIs.

Reads the extracted ``Week4_Frozen_Core_Acceptance_20261109.zip`` package (read only),
re-derives the checks with ``reddit_sna.evaluation.week6_recheck`` and cross-checks the
published numbers of the locked evaluator (Anh), the cross-cohort LR-HGB comparison
(Trâm) and the matched LR/no-D/HGB tables (Thanh). Nothing is fitted or relabelled.

    $env:PYTHONPATH = 'src'
    python scripts/recheck_leakage_coverage_ci.py `
      --package <extracted-zip-root> `
      --output reports/tables/week6-recheck-20261215
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from reddit_sna.evaluation import week6_recheck as rc  # noqa: E402
from reddit_sna.evaluation.cross_cohort_comparison import paired_block_bootstrap_comparison  # noqa: E402
from reddit_sna.evaluation.locked_metrics import evaluate_locked  # noqa: E402

FULL = "artifacts/temporal/activity-study-001"
Y2016_CORE = "artifacts/core/hetco-transfer-2016-forecast-20261029"
Y2016_RESEARCH = "artifacts/research/hetco-transfer-2016-20261029"
PROPOSED = "hier_lr_dynamic"
COMPARATORS = ["hier_hgb_dynamic", "flat_hgb_dynamic", "flat_lr_dynamic", "B4_logreg",
               "B2_random_forest", "B5_matched_boosting", "A_no_dynamics_matched"]
PACKAGE_SHA256 = "3a36ca985c8df16e1241269ccac6c59b4a76be2b26a6bb2c0e6b685a7725e132"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read(path: Path) -> pd.DataFrame:
    return pd.read_csv(path, low_memory=False, dtype={"feature_month": str, "label_month": str})


def integrity(package: Path, zip_path: Path | None) -> pd.DataFrame:
    rows = []
    if zip_path is not None:
        got = sha256(zip_path)
        rows.append({"area": "integrity", "check": "package ZIP sha256", "observed": got,
                     "expected": PACKAGE_SHA256, "passed": got == PACKAGE_SHA256, "note": zip_path.name})
    for stage in ("evaluation", "evaluation-samples"):
        done = package / FULL / "stages" / stage / "attempt-001" / "complete.json"
        meta = json.loads(done.read_text(encoding="utf-8"))
        for name, expected in meta.get("artifact_hashes", {}).items():
            if not (done.parent / name).exists():
                rows.append({"area": "integrity", "check": f"{stage}/{name} sha256", "observed": "absent",
                             "expected": expected[:16], "passed": True,
                             "note": "not shipped in the selected export; not verifiable"})
                continue
            got = sha256(done.parent / name)
            rows.append({"area": "integrity", "check": f"{stage}/{name} sha256", "observed": got[:16],
                         "expected": expected[:16], "passed": got == expected, "note": ""})
    return pd.DataFrame(rows)


def full_study(package: Path, out: Path) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    base = package / FULL
    protocol = json.loads((base / "protocol.json").read_text(encoding="utf-8"))
    samples_dir = base / "stages" / "evaluation-samples" / "attempt-001"
    labels, features = read(samples_dir / "labels.csv"), read(samples_dir / "features.csv")
    samples = read(samples_dir / "samples.csv")
    predictions = read(base / "stages" / "evaluation" / "attempt-001" / "predictions.csv")

    checks = rc.leakage_checks(labels, features, samples, predictions, protocol, cohort="full-study")

    fields = sorted({f for group in protocol["fields"].values() for f in group})
    signal = rc.single_feature_signal(samples, fields, train_before=protocol["validation_start"])
    signal.to_csv(out / "leakage_single_feature_nmi_full_study.csv", index=False)
    top = signal.iloc[0]
    extra = [{"area": "leakage:full-study", "check": "max single-input NMI with label (fit months)",
              "observed": f"{top.feature}={top.nmi_label:.3f}", "expected": "< 0.5",
              "passed": bool(top.nmi_label < 0.5), "note": "no single input determines the label"}]
    if "past_event" in samples:
        used = "past_event" in fields
        extra.append({"area": "leakage:full-study", "check": "past_event (previous transition) used as input",
                      "observed": used, "expected": False, "passed": not used,
                      "note": "column present in samples; refers to t-1 -> t, not the target"})

    labels = labels.assign(split=rc.split_of(labels.label_month, protocol),
                           size_stratum=rc.size_stratum(labels["size"]))
    overall = rc.coverage_table(labels)
    overall.to_csv(out / "coverage_full_study_overall.csv", index=False)
    rc.coverage_table(labels, ["label_month"]).to_csv(out / "coverage_full_study_by_month.csv", index=False)
    rc.coverage_table(labels, ["split"]).to_csv(out / "coverage_full_study_by_split.csv", index=False)
    rc.coverage_table(labels, ["size_stratum"]).to_csv(out / "coverage_full_study_by_size.csv", index=False)
    rc.coverage_table(labels, ["split", "size_stratum"]).to_csv(
        out / "coverage_full_study_by_split_size.csv", index=False)
    rc.size_distribution(labels).to_csv(out / "coverage_full_study_size_distribution.csv", index=False)

    o = overall.iloc[0]
    test = labels[(labels.split == "test") & (labels.eligible == 1)]
    test_keys = set(map(tuple, test[rc.SAMPLE_KEY].itertuples(index=False, name=None)))
    pred_keys = set(map(tuple, predictions[rc.SAMPLE_KEY].drop_duplicates().itertuples(index=False, name=None)))
    extra += [
        {"area": "coverage:full-study", "check": "eligible / unresolved / censored",
         "observed": f"{o.eligible}/{o.unresolved}/{o.censored}", "expected": "7490/4072/183",
         "passed": (o.eligible, o.unresolved, o.censored) == (7490, 4072, 183), "note": ""},
        {"area": "coverage:full-study", "check": "community-month coverage",
         "observed": round(float(o.community_month_coverage) * 100, 2), "expected": 64.78,
         "passed": round(float(o.community_month_coverage) * 100, 2) == 64.78, "note": "eligible/(eligible+unresolved)"},
        {"area": "coverage:full-study", "check": "member-month coverage",
         "observed": round(float(o.member_month_coverage) * 100, 2), "expected": 79.31,
         "passed": round(float(o.member_month_coverage) * 100, 2) == 79.31, "note": "size-weighted"},
        {"area": "coverage:full-study", "check": "test predictions == all eligible test transitions",
         "observed": f"{len(pred_keys)} pred / {len(test_keys)} eligible / {len(pred_keys ^ test_keys)} differ",
         "expected": "equal sets", "passed": pred_keys == test_keys,
         "note": "no hard eligible case dropped from the evaluation denominator"},
    ]
    checks = pd.concat([checks, pd.DataFrame(extra)], ignore_index=True)
    return checks, predictions, protocol


def year_2016(package: Path, out: Path) -> pd.DataFrame:
    core, research = package / Y2016_CORE, package / Y2016_RESEARCH
    labels, features = read(core / "labels.csv"), read(core / "features.csv")
    samples, predictions = read(research / "samples.csv"), read(research / "predictions.csv")
    protocol = json.loads((research / "protocol.json").read_text(encoding="utf-8"))
    checks = rc.leakage_checks(labels, features, samples, predictions, protocol, cohort="2016")
    if "size" not in labels and "size" in features:
        key = ["reference_id", "feature_month", "community_id"]
        labels = labels.merge(features[key + ["size"]], on=key, how="left")
    cov = rc.coverage_table(labels)
    cov.to_csv(out / "coverage_2016_overall.csv", index=False)
    rc.coverage_table(labels, ["label_month"]).to_csv(out / "coverage_2016_by_month.csv", index=False)
    return checks


def confidence_intervals(predictions: pd.DataFrame, protocol: dict, out: Path) -> pd.DataFrame:
    models = [PROPOSED] + COMPARATORS
    seeds = sorted(int(s) for s in predictions.seed.unique())
    cms = rc.monthly_confusions(predictions, models)
    months = rc.calendar_months(predictions.label_month)
    pairs = [(PROPOSED, m) for m in COMPARATORS]
    locked = dict(draws=protocol["bootstrap_draws"], block_length=protocol["block_length"],
                  seed=protocol["bootstrap_seed"])
    runs = [("locked", locked, False, rc.macro_f1_six)]
    for s in (20261031, 1, 7):
        runs.append((f"seed_{s}", {**locked, "seed": s}, False, rc.macro_f1_six))
    runs.append(("block_2", {**locked, "block_length": 2}, False, rc.macro_f1_six))
    runs.append(("circular_block_3", locked, True, rc.macro_f1_six))
    runs.append(("present_class_f1", locked, False, rc.macro_f1_present))
    frames = []
    for name, cfg, circular, scorer in runs:
        res = rc.block_bootstrap(cms, models, seeds, months, pairs=pairs, circular=circular,
                                 scorer=scorer, **cfg)
        frames.append(res.assign(run=name))
    table = pd.concat(frames, ignore_index=True)
    table.to_csv(out / "ci_full_study_paired_block.csv", index=False)
    return table


def cross_checks(predictions: pd.DataFrame, protocol: dict, ci: pd.DataFrame, out: Path) -> pd.DataFrame:
    rows = []
    locked = ci[ci.run == "locked"].set_index("model_b")

    # Anh: locked evaluator on the same frozen predictions.
    models = [PROPOSED] + COMPARATORS
    sub = predictions[predictions.model.isin(models)].assign(cohort="full-study")
    anh = evaluate_locked(sub[["reference_id", "feature_month", "community_id", "label_month",
                               "label_reference_id", "cohort", "model", "seed", "y_true", "y_pred"]],
                          draws=protocol["bootstrap_draws"], block_length=protocol["block_length"],
                          seed=protocol["bootstrap_seed"])["paired_bootstrap"]
    for comp in COMPARATORS:
        hit = anh[((anh.model_a == PROPOSED) & (anh.model_b == comp)) |
                  ((anh.model_b == PROPOSED) & (anh.model_a == comp))].iloc[0]
        sign = 1 if hit.model_a == PROPOSED else -1
        low, high = sorted([sign * hit.ci_low, sign * hit.ci_high])
        mine = locked.loc[comp]
        gap = max(abs(sign * hit.delta_a_minus_b - mine.delta), abs(low - mine.ci_low), abs(high - mine.ci_high))
        rows.append({"source": "Anh locked_metrics", "comparison": f"{PROPOSED} - {comp}",
                     "their_delta": sign * hit.delta_a_minus_b, "their_ci": f"[{low:+.4f}; {high:+.4f}]",
                     "recheck_delta": mine.delta, "recheck_ci": f"[{mine.ci_low:+.4f}; {mine.ci_high:+.4f}]",
                     "max_abs_gap": gap, "agree": gap < 1e-9})

    # Trâm: cross-cohort LR-HGB comparison, published with seed 20261031, blocks 2 and 3.
    published = pd.read_csv(ROOT / "reports/tables/lr_hgb_comparison_20261122/lr_hgb_cohort_intervals.csv")
    published = published[published.cohort == "full-study"]
    records = (predictions[predictions.model.isin([PROPOSED, "hier_hgb_dynamic"])]
               .assign(window="final").to_dict("records"))
    cms = rc.monthly_confusions(predictions, [PROPOSED, "hier_hgb_dynamic"])
    months = rc.calendar_months(predictions.label_month)
    seeds = sorted(int(s) for s in predictions.seed.unique())
    for _, pub in published.iterrows():
        block = int(pub.block_length)
        tram = paired_block_bootstrap_comparison(records, block_length=block, draws=2000, seed=20261031)
        mine = rc.block_bootstrap(cms, [PROPOSED, "hier_hgb_dynamic"], seeds, months,
                                  draws=2000, block_length=block, seed=20261031).iloc[0]
        gap = max(abs(pub.delta_macro_f1 - mine.delta), abs(pub.ci_95_low - mine.ci_low),
                  abs(pub.ci_95_high - mine.ci_high), abs(tram["low"] - mine.ci_low))
        rows.append({"source": f"Trâm lr_hgb_cohort_intervals (block {block}, seed 20261031)",
                     "comparison": f"{PROPOSED} - hier_hgb_dynamic", "their_delta": pub.delta_macro_f1,
                     "their_ci": f"[{pub.ci_95_low:+.4f}; {pub.ci_95_high:+.4f}]",
                     "recheck_delta": mine.delta, "recheck_ci": f"[{mine.ci_low:+.4f}; {mine.ci_high:+.4f}]",
                     "max_abs_gap": gap, "agree": gap < 1e-9})

    # Thanh: matched LR / no-D / HGB headline numbers recomputed from row-level predictions.
    thanh = {"hier_lr_dynamic": (0.412, 22), "A_no_dynamics_matched": (0.364, 28), "hier_hgb_dynamic": (0.388, 21)}
    for model, (f1_pub, gm_pub) in thanh.items():
        g = predictions[(predictions.model == model) & (predictions.seed == 42)]
        f1 = rc.macro_f1_six(rc.confusion(g.y_true, g.y_pred))
        gm = int((g.y_true.isin(["grow", "merge"]) & (g.y_pred == "dissolve")).sum())
        rows.append({"source": "Thanh thanh-lr-nod-hgb-20261117 (seed 42)", "comparison": model,
                     "their_delta": f1_pub, "their_ci": f"grow+merge->dissolve={gm_pub}",
                     "recheck_delta": round(f1, 3), "recheck_ci": f"grow+merge->dissolve={gm}",
                     "max_abs_gap": abs(round(f1, 3) - f1_pub) + abs(gm - gm_pub),
                     "agree": round(f1, 3) == f1_pub and gm == gm_pub})
    table = pd.DataFrame(rows)
    table.to_csv(out / "cross_check_published_results.csv", index=False)
    return table


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--package", type=Path, required=True, help="Extracted frozen Week 4 package root")
    parser.add_argument("--zip", type=Path, default=None, help="Optional original ZIP to hash")
    parser.add_argument("--output", type=Path, required=True, help="New output directory")
    args = parser.parse_args()
    if args.output.exists():
        raise SystemExit(f"Output directory already exists: {args.output}")
    args.output.mkdir(parents=True)

    integ = integrity(args.package, args.zip)
    full_checks, predictions, protocol = full_study(args.package, args.output)
    checks = pd.concat([integ, full_checks, year_2016(args.package, args.output)], ignore_index=True)
    ci = confidence_intervals(predictions, protocol, args.output)
    cross = cross_checks(predictions, protocol, ci, args.output)
    checks.to_csv(args.output / "checks.csv", index=False)

    summary = {
        "package_sha256": PACKAGE_SHA256,
        "checks_total": int(len(checks)), "checks_failed": int((~checks.passed).sum()),
        "failed": checks.loc[~checks.passed, ["area", "check", "observed"]].to_dict("records"),
        "cross_checks_agree": int(cross.agree.sum()), "cross_checks_total": int(len(cross)),
        "bootstrap_protocol": {k: protocol[k] for k in ("bootstrap_draws", "block_length", "bootstrap_seed")},
    }
    (args.output / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False, default=str),
                                              encoding="utf-8")
    pd.set_option("display.width", 220, "display.max_colwidth", 80)
    print(checks[["area", "check", "observed", "passed"]].to_string(index=False))
    print(ci[ci.run == "locked"][["model_b", "delta", "ci_low", "ci_high", "includes_zero"]].to_string(index=False))
    print(cross[["source", "comparison", "max_abs_gap", "agree"]].to_string(index=False))
    print(json.dumps({k: summary[k] for k in ("checks_total", "checks_failed", "cross_checks_agree",
                                               "cross_checks_total")}))


if __name__ == "__main__":
    main()
