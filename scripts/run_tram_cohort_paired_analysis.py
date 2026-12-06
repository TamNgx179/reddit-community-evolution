"""Run Tram's Week 7 (2026-12-06) paired error, wins/losses, representative cases,
and independent Macro-F1 reconciliation on the cohort baseline predictions.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import pandas as pd

from reddit_sna.evaluation.cohort_paired_analysis import (
    build_per_case_correctness,
    compute_grow_merge_to_dissolve,
    compute_paired_wins_losses,
    reconcile_independent_macro_f1,
    select_representative_cases,
)


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest().lower()


def _write_representative_notes(rep_df: pd.DataFrame, out_path: Path) -> None:
    lines = [
        "# Representative 12 Cases & Selection Rules (Seed 42)",
        "",
        "## Selection Rules (Pre-declared, Deterministic)",
        "From `per_case_correctness_all_models.csv` at `seed = 42`, we select **12 cases** "
        "(6 from `college-admissions-001` and 6 from `hockey-community-001`) by sorting within each "
        "cohort by `(label_month ASC, size DESC, community_id ASC)` and picking the first distinct "
        "case matching each of the following 6 diagnostic categories:",
        "",
        "1. **`1_lr_only_win_grow_merge`**: True `grow`/`merge` where `hier_lr_dynamic` predicts correctly and `hier_hgb_dynamic` fails.",
        "2. **`2_hgb_only_win_grow_merge`**: True `grow`/`merge` where `hier_hgb_dynamic` predicts correctly and `hier_lr_dynamic` fails.",
        "3. **`3_both_wrong_grow_to_dissolve`**: True `grow` misclassified as `dissolve` by both `hier_lr_dynamic` and `hier_hgb_dynamic`.",
        "4. **`4_both_wrong_merge_to_dissolve`**: True `merge` misclassified as `dissolve` by both `hier_lr_dynamic` and `hier_hgb_dynamic`.",
        "5. **`5_lr_false_alarm_on_dissolve`**: True `dissolve` where `hier_lr_dynamic` predicts a non-dissolve event.",
        "6. **`6_both_correct_grow_merge`**: True `grow`/`merge` correctly predicted by both `hier_lr_dynamic` and `hier_hgb_dynamic`.",
        "",
        "## Selected Cases (12 Cases)",
        "",
        "| # | Cohort | Category | Feature Month -> Label Month | Community ID | Size | Context Hist Missing | History Missing | True | LR Pred | HGB Pred | Flat LR | B1 Maj | B1 Pers |",
        "|---:|---|---|---|---:|---:|---:|---:|---|---|---|---|---|---|",
    ]
    for idx, (_, r) in enumerate(rep_df.iterrows(), start=1):
        lines.append(
            f"| {idx} | `{r['cohort']}` | `{r['selection_category']}` | "
            f"{r['feature_month']} -> {r['label_month']} | {r['community_id']} | "
            f"{int(r['size'])} | {int(r['context_history_missing'])} | {int(r['history_missing'])} | "
            f"**{r['y_true']}** | {r['hier_lr_dynamic_pred']} | {r['hier_hgb_dynamic_pred']} | "
            f"{r['flat_lr_dynamic_pred']} | {r['B1_majority_pred']} | {r['B1_persistence_pred']} |"
        )

    lines.extend(["", "## Case-by-Case Feature Notes (at month t)", ""])
    for idx, (_, r) in enumerate(rep_df.iterrows(), start=1):
        lines.append(
            f"### Case {idx}: `{r['cohort']}` / `{r['community_id']}` ({r['feature_month']} -> {r['label_month']}) — `{r['selection_category']}`"
        )
        lines.append(f"- **Selection rule:** {r['selection_rule']}")
        lines.append(
            f"- **Labels:** `y_true = {r['y_true']}`, `hier_lr_dynamic = {r['hier_lr_dynamic_pred']}`, "
            f"`hier_hgb_dynamic = {r['hier_hgb_dynamic_pred']}`, `A_no_dynamics_matched = {r['A_no_dynamics_matched_pred']}`"
        )
        lines.append(
            f"- **Observed features at t:** size={int(r['size'])}, density={r['density']:.4f}, "
            f"internal_edges={int(r['internal_edges'])}, community_age={int(r['community_age'])}, "
            f"predecessor_count={int(r['predecessor_count'])}, history_missing={int(r['history_missing'])}, "
            f"context_history_missing={int(r['context_history_missing'])}, "
            f"past_growth={r['past_growth']:.4f}, inflow={r['inflow_fraction']:.4f}, outflow={r['outflow_fraction']:.4f}, "
            f"active_member_frac={r['active_member_fraction']:.4f}."
        )
        lines.append("")

    out_path.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Tram's Week 7 paired cohort analysis.")
    parser.add_argument(
        "--baselines-dir",
        type=Path,
        default=Path("reports/tables/history_rule_baselines_20261130"),
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("reports/tables/tram_cohort_paired_analysis_20261206"),
    )
    args = parser.parse_args()

    preds_df = pd.read_csv(args.baselines_dir / "predictions_cohort_baselines.csv")
    cases_df = pd.read_csv(args.baselines_dir / "cohort_cases.csv")
    anh_overall_df = pd.read_csv(args.baselines_dir / "evaluation_results" / "overall.csv")

    args.output_dir.mkdir(parents=True, exist_ok=True)

    # 1. Per-case correctness across all models (per seed, never pooling seeds)
    per_case_df = build_per_case_correctness(preds_df, cases_df)
    per_case_path = args.output_dir / "per_case_correctness_all_models.csv"
    per_case_df.to_csv(per_case_path, index=False)

    # 2. Paired wins/losses: hier_lr_dynamic vs HGB and B1-B5 per cohort and seed
    wins_losses_df = compute_paired_wins_losses(per_case_df)
    wins_losses_path = args.output_dir / "paired_wins_losses_by_seed.csv"
    wins_losses_df.to_csv(wins_losses_path, index=False)

    # 3. Grow/merge predicted as dissolve summary + case-level slice
    gm_summary_df = compute_grow_merge_to_dissolve(preds_df)
    gm_summary_path = args.output_dir / "grow_merge_to_dissolve_summary.csv"
    gm_summary_df.to_csv(gm_summary_path, index=False)

    gm_cases_df = per_case_df[per_case_df["y_true"].isin(["grow", "merge"])].copy()
    gm_cases_path = args.output_dir / "grow_merge_to_dissolve_cases.csv"
    gm_cases_df.to_csv(gm_cases_path, index=False)

    # 4. Select 12 representative cases (seed 42) + write selection notes
    rep_df = select_representative_cases(per_case_df, seed=42)
    rep_csv_path = args.output_dir / "representative_12_cases.csv"
    rep_df.to_csv(rep_csv_path, index=False)

    rep_notes_path = args.output_dir / "REPRESENTATIVE_CASES_NOTES.md"
    _write_representative_notes(rep_df, rep_notes_path)

    # 5. Independent Macro-F1 reconciliation (hockey-community-001, seed 42)
    rec_df = reconcile_independent_macro_f1(
        preds_df, anh_overall_df, cohort="hockey-community-001", seed=42
    )
    rec_path = args.output_dir / "independent_macro_f1_reconciliation.csv"
    rec_df.to_csv(rec_path, index=False)

    # 6. Checksums
    files = [
        per_case_path.name,
        wins_losses_path.name,
        gm_summary_path.name,
        gm_cases_path.name,
        rep_csv_path.name,
        rep_notes_path.name,
        rec_path.name,
    ]
    sums_lines = [f"{_sha256(args.output_dir / name)}  {name}" for name in files]
    (args.output_dir / "SHA256SUMS.txt").write_text("\n".join(sums_lines) + "\n", encoding="utf-8")

    summary = {
        "output_dir": str(args.output_dir),
        "per_case_rows": len(per_case_df),
        "paired_wins_losses_rows": len(wins_losses_df),
        "grow_merge_cases_rows": len(gm_cases_df),
        "representative_cases_count": len(rep_df),
        "independent_reconciliation_all_matched": bool(rec_df["reconciled"].all()),
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
