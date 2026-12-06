"""Paired correctness, wins/losses, grow/merge->dissolve error analysis,
representative case selection, and independent Macro-F1 reconciliation
for Tram's Week 7 (2026-12-06) deliverable.
"""

from __future__ import annotations

from collections import Counter
import json
from pathlib import Path
from typing import Any

import pandas as pd

EVENTS: tuple[str, ...] = ("stable", "grow", "shrink", "merge", "split", "dissolve")
KEY_COLUMNS: tuple[str, ...] = (
    "cohort",
    "reference_id",
    "feature_month",
    "community_id",
    "label_month",
    "label_reference_id",
)
PROPOSED_MODEL = "hier_lr_dynamic"
COMPARATOR_MODELS: tuple[str, ...] = (
    "hier_hgb_dynamic",
    "B1_majority",
    "B1_persistence",
    "flat_lr_dynamic",
    "hier_hgb_static",
    "A_no_dynamics_matched",
)
ALL_MODELS: tuple[str, ...] = (PROPOSED_MODEL, *COMPARATOR_MODELS)

CASE_FEATURE_CONTEXT_COLS: tuple[str, ...] = (
    "size",
    "density",
    "internal_edges",
    "community_age",
    "history_missing",
    "context_history_missing",
    "predecessor_count",
    "past_growth",
    "past_retention",
    "inflow_fraction",
    "outflow_fraction",
    "active_member_fraction",
    "records_per_member_log",
    "context_drift_js",
    "past_event",
)


def build_per_case_correctness(
    predictions_df: pd.DataFrame,
    cases_df: pd.DataFrame,
) -> pd.DataFrame:
    """Pivot predictions into a per-case, per-seed correctness table across all models.

    Each row corresponds to one (cohort, sample_key, seed) observation so seeds
    are never pooled as independent samples.
    """
    join_keys = [*KEY_COLUMNS, "seed"]
    models_present = sorted(predictions_df["model"].unique())
    if PROPOSED_MODEL not in models_present:
        raise ValueError(f"Missing proposed model {PROPOSED_MODEL}")

    base = (
        predictions_df[[*KEY_COLUMNS, "seed", "y_true"]]
        .drop_duplicates()
        .sort_values(join_keys)
        .reset_index(drop=True)
    )
    if base.duplicated(join_keys).any():
        raise ValueError("Conflicting y_true values across models for the same sample/seed")

    # Attach sample-level context features from cohort_cases.csv
    avail_ctx = [c for c in CASE_FEATURE_CONTEXT_COLS if c in cases_df.columns]
    cases_sub = cases_df[[*KEY_COLUMNS, *avail_ctx]].drop_duplicates(list(KEY_COLUMNS))
    merged = base.merge(cases_sub, on=list(KEY_COLUMNS), how="left", validate="many_to_one")

    model_order = [m for m in ALL_MODELS if m in models_present] + [
        m for m in models_present if m not in ALL_MODELS
    ]

    correct_cols = []
    for model in model_order:
        sub = predictions_df[predictions_df["model"] == model][
            [*join_keys, "y_pred", "fallback"]
        ].rename(
            columns={
                "y_pred": f"{model}_pred",
                "fallback": f"{model}_fallback",
            }
        )
        merged = merged.merge(sub, on=join_keys, how="left", validate="one_to_one")
        if merged[f"{model}_pred"].isna().any():
            raise ValueError(f"Missing predictions for model {model}")
        c_col = f"{model}_correct"
        merged[c_col] = (merged[f"{model}_pred"] == merged["y_true"]).astype(int)
        correct_cols.append(c_col)

    merged["n_models_correct"] = merged[correct_cols].sum(axis=1)
    return merged


def compute_paired_wins_losses(per_case_df: pd.DataFrame) -> pd.DataFrame:
    """Compute paired wins/losses of hier_lr_dynamic vs HGB and B1-B5 per cohort and seed."""
    rows: list[dict[str, Any]] = []
    prop_col = f"{PROPOSED_MODEL}_correct"
    if prop_col not in per_case_df.columns:
        raise ValueError(f"Missing {prop_col} in per_case_df")

    comparators = [m for m in COMPARATOR_MODELS if f"{m}_correct" in per_case_df.columns]

    for (cohort, seed), group in per_case_df.groupby(["cohort", "seed"], sort=True):
        prop_ok = group[prop_col].astype(bool)
        n_cases = len(group)
        for comp in comparators:
            comp_ok = group[f"{comp}_correct"].astype(bool)
            both_correct = int((prop_ok & comp_ok).sum())
            lr_only = int((prop_ok & ~comp_ok).sum())
            comp_only = int((~prop_ok & comp_ok).sum())
            both_wrong = int((~prop_ok & ~comp_ok).sum())
            rows.append(
                {
                    "cohort": cohort,
                    "seed": int(seed),
                    "proposed_model": PROPOSED_MODEL,
                    "comparator_model": comp,
                    "n_cases": n_cases,
                    "both_correct": both_correct,
                    "lr_only_correct_wins": lr_only,
                    "comp_only_correct_losses": comp_only,
                    "both_wrong": both_wrong,
                    "net_wins": lr_only - comp_only,
                    "disagreement_cases": lr_only + comp_only,
                }
            )
    return pd.DataFrame(rows)


def compute_grow_merge_to_dissolve(predictions_df: pd.DataFrame) -> pd.DataFrame:
    """Summarize grow, merge, and combined grow+merge predicted as dissolve by cohort, model, seed."""
    rows: list[dict[str, Any]] = []
    for (cohort, model, seed), group in predictions_df.groupby(
        ["cohort", "model", "seed"], sort=True
    ):
        for target_label, mask_fn in (
            ("grow", lambda s: s == "grow"),
            ("merge", lambda s: s == "merge"),
            ("grow+merge", lambda s: s.isin(["grow", "merge"])),
        ):
            sub = group[mask_fn(group["y_true"])]
            support = len(sub)
            correct_cnt = int((sub["y_pred"] == sub["y_true"]).sum())
            dissolve_cnt = int((sub["y_pred"] == "dissolve").sum())
            other_err_cnt = support - correct_cnt - dissolve_cnt
            rows.append(
                {
                    "cohort": cohort,
                    "model": model,
                    "seed": int(seed),
                    "true_class": target_label,
                    "support": support,
                    "correct_count": correct_cnt,
                    "recall": correct_cnt / support if support else 0.0,
                    "predicted_dissolve_count": dissolve_cnt,
                    "predicted_dissolve_rate": dissolve_cnt / support if support else 0.0,
                    "other_error_count": other_err_cnt,
                }
            )
    return pd.DataFrame(rows)


def select_representative_cases(
    per_case_df: pd.DataFrame,
    seed: int = 42,
) -> pd.DataFrame:
    """Deterministically select 12 representative cases (6 per cohort) at a fixed seed.

    Selection rules (2 cohorts x 6 categories = 12 cases):
    1. LR-only win on grow/merge (hier_lr_dynamic == y_true, hier_hgb_dynamic != y_true)
    2. HGB-only win on grow/merge (hier_hgb_dynamic == y_true, hier_lr_dynamic != y_true)
    3. Both wrong: grow predicted as dissolve by both LR and HGB
    4. Both wrong: merge predicted as dissolve by both LR and HGB
    5. False alarm on true dissolve (y_true == dissolve, LR predicts non-dissolve)
    6. Both correct on grow/merge (both LR and HGB predict y_true accurately)
    """
    sub = per_case_df[per_case_df["seed"] == seed].copy()
    sub = sub.sort_values(["cohort", "label_month", "size", "community_id"], ascending=[True, True, False, True])

    selected_rows: list[dict[str, Any]] = []
    used_keys: set[tuple[str, ...]] = set()

    def _pick(cohort_df: pd.DataFrame, mask: pd.Series, category: str, rule_desc: str) -> None:
        candidates = cohort_df[mask]
        for _, row in candidates.iterrows():
            k = tuple(str(row[c]) for c in KEY_COLUMNS)
            if k not in used_keys:
                used_keys.add(k)
                item = row.to_dict()
                item["selection_category"] = category
                item["selection_rule"] = rule_desc
                selected_rows.append(item)
                return

    for cohort in sorted(sub["cohort"].unique()):
        cdf = sub[sub["cohort"] == cohort]
        lr_ok = cdf["hier_lr_dynamic_correct"] == 1
        hgb_ok = cdf["hier_hgb_dynamic_correct"] == 1
        is_gm = cdf["y_true"].isin(["grow", "merge"])

        _pick(
            cdf,
            is_gm & lr_ok & ~hgb_ok,
            "1_lr_only_win_grow_merge",
            "True grow/merge where hier_lr_dynamic is correct and hier_hgb_dynamic fails (largest size, earliest month).",
        )
        _pick(
            cdf,
            is_gm & ~lr_ok & hgb_ok,
            "2_hgb_only_win_grow_merge",
            "True grow/merge where hier_hgb_dynamic is correct and hier_lr_dynamic fails (largest size, earliest month).",
        )
        _pick(
            cdf,
            (cdf["y_true"] == "grow")
            & (cdf["hier_lr_dynamic_pred"] == "dissolve")
            & (cdf["hier_hgb_dynamic_pred"] == "dissolve"),
            "3_both_wrong_grow_to_dissolve",
            "True grow misclassified as dissolve by both hier_lr_dynamic and hier_hgb_dynamic.",
        )
        _pick(
            cdf,
            (cdf["y_true"] == "merge")
            & (cdf["hier_lr_dynamic_pred"] == "dissolve")
            & (cdf["hier_hgb_dynamic_pred"] == "dissolve"),
            "4_both_wrong_merge_to_dissolve",
            "True merge misclassified as dissolve by both hier_lr_dynamic and hier_hgb_dynamic.",
        )
        _pick(
            cdf,
            (cdf["y_true"] == "dissolve") & ~lr_ok,
            "5_lr_false_alarm_on_dissolve",
            "True dissolve where hier_lr_dynamic raises a false non-dissolve event alarm.",
        )
        _pick(
            cdf,
            is_gm & lr_ok & hgb_ok,
            "6_both_correct_grow_merge",
            "True grow/merge correctly predicted by both hier_lr_dynamic and hier_hgb_dynamic.",
        )

    return pd.DataFrame(selected_rows)


def independent_six_class_macro_f1(y_true: list[str], y_pred: list[str]) -> tuple[float, dict[str, dict[str, float]]]:
    """Pure-Python independent computation of 6-class Macro-F1 (zero_division=0.0).

    Deliberately avoids reusing locked_metrics._f1_from_confusion so it serves
    as an independent verification against Anh's evaluator.
    """
    if len(y_true) != len(y_pred) or not y_true:
        raise ValueError("y_true and y_pred must be non-empty and of equal length")

    tp = Counter()
    fp = Counter()
    fn = Counter()
    support = Counter()

    for t, p in zip(y_true, y_pred):
        support[t] += 1
        if t == p:
            tp[t] += 1
        else:
            fp[p] += 1
            fn[t] += 1

    per_class: dict[str, dict[str, float]] = {}
    f1_sum = 0.0
    for cls in EVENTS:
        c_tp = tp[cls]
        c_fp = fp[cls]
        c_fn = fn[cls]
        prec = c_tp / (c_tp + c_fp) if (c_tp + c_fp) > 0 else 0.0
        rec = c_tp / (c_tp + c_fn) if (c_tp + c_fn) > 0 else 0.0
        f1 = (2.0 * prec * rec) / (prec + rec) if (prec + rec) > 0 else 0.0
        per_class[cls] = {
            "support": int(support[cls]),
            "precision": prec,
            "recall": rec,
            "f1": f1,
        }
        f1_sum += f1

    return f1_sum / len(EVENTS), per_class


def reconcile_independent_macro_f1(
    predictions_df: pd.DataFrame,
    anh_overall_df: pd.DataFrame,
    cohort: str = "hockey-community-001",
    seed: int = 42,
) -> pd.DataFrame:
    """Independently compute Macro-F1 for one cohort and one seed across all models
    and reconcile against Anh's locked overall.csv.
    """
    sub = predictions_df[
        (predictions_df["cohort"] == cohort) & (predictions_df["seed"] == seed)
    ]
    anh_sub = anh_overall_df[
        (anh_overall_df["cohort"] == cohort) & (anh_overall_df["seed"] == seed)
    ].set_index("model")

    rows: list[dict[str, Any]] = []
    for model, group in sub.groupby("model", sort=True):
        ind_f1, per_cls = independent_six_class_macro_f1(
            group["y_true"].tolist(),
            group["y_pred"].tolist(),
        )
        anh_f1 = float(anh_sub.loc[model, "macro_f1_six"])
        abs_diff = abs(ind_f1 - anh_f1)
        rows.append(
            {
                "cohort": cohort,
                "seed": int(seed),
                "model": model,
                "n_cases": len(group),
                "independent_macro_f1": ind_f1,
                "anh_locked_macro_f1": anh_f1,
                "abs_diff": abs_diff,
                "reconciled": abs_diff < 1e-12,
                "grow_f1": per_cls["grow"]["f1"],
                "merge_f1": per_cls["merge"]["f1"],
                "dissolve_f1": per_cls["dissolve"]["f1"],
            }
        )
    return pd.DataFrame(rows)
