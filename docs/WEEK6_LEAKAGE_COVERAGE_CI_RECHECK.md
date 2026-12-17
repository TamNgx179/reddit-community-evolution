# Week 6 Re-check: Leakage, Coverage Denominators and Paired Month-Block CIs

**Responsible:** Đăng · **Planned window:** Week 6 (19–25/11/2026) · **Executed:** 15/12/2026 (late, retroactive)
**Plan item:** `PHAN-CONG-SNA-8-TUAN.md` §7 — "Đăng tái kiểm tra leakage, coverage và CI".
**Previous audit:** [AUDIT_LEAKAGE_DENOMINATOR.md](AUDIT_LEAKAGE_DENOMINATOR.md) (Week 4, 11/11/2026).

This re-check was carried out after the planned week. It uses only the frozen Week 4 package. Nothing was refitted, relabelled or re-selected, so running it late cannot have influenced the predictions or the evaluation protocol. It does **not** cover work locked after Week 6 (history-rule protocol, core acceptance from 01/12 onward).

## 1. Inputs and reproduction

| Item | Value |
|---|---|
| Package | `Week4_Frozen_Core_Acceptance_20261109.zip`, SHA-256 `3a36ca98…5e132` (verified) |
| Full study | `activity-study-001`: 11,745 label rows; 72,333 prediction rows = 19 models × 3 seeds × 1,269 |
| 2016 replication | `hetco-transfer-2016-20261029`: main (3 months) and rolling (6 months) windows |
| Code | `src/reddit_sna/evaluation/week6_recheck.py`, `scripts/recheck_leakage_coverage_ci.py`, tests `tests/unit/test_week6_recheck.py` |
| Outputs | `reports/tables/week6-recheck-20261215/` (aggregates only, no member IDs) |

```powershell
$env:PYTHONPATH = 'src'
python scripts/recheck_leakage_coverage_ci.py `
  --package <extracted Week 4 ZIP root> `
  --zip notebooks/core/Week4_Frozen_Core_Acceptance_20261109.zip `
  --output reports/tables/week6-recheck-20261215
```

Two runs into separate directories gave byte-identical CSVs. Result: **49/49 checks passed, 12/12 cross-checks against published team results agree.**

## 2. Leakage

The checks were re-implemented independently of the Week 4 acceptance code. All of the following passed for the full study and for 2016 (`checks.csv`):

- `label_month = feature_month + 1` for every label row and every prediction row.
- `available_through_month <= feature_month` for every feature row.
- Declared model inputs (all `fields`/`variants` in each protocol) contain no outcome column (`label`, `eligible`, `reason`, `label_month`, …) and all exist in `samples.csv`.
- Feature values in `samples.csv` equal the month-*t* feature table for all shared columns, so samples were not rebuilt with later information.
- Temporal ordering: the last fit/validation label month equals the first test feature month (full study 2017-12, 2016: 2016-09). Labels used for fitting and selection were observable before the first test forecast.
- Join integrity: no duplicate prediction rows or label keys, no prediction without a label, 0 `y_true` values differing from the frozen label, 0 predictions on unresolved or censored rows.
- Matched samples: exactly one sample set across all model × seed groups (full study) and one per window (2016 main and rolling).
- `past_event` (the *t−1 → t* event) is present in `samples.csv` but is not a declared input of any model.
- Single-input signal: on fit months only, the largest normalized mutual information between one input and the label is 0.238 (`previous_reply_missing`), followed by `density`, `size` and `internal_edges` (≈0.22). No single input nearly determines the label. This is a screening heuristic, not proof of absence of leakage.

**Not verifiable from this package:** the rows actually used inside each fit (no fitting logs), and the hashes of eight artifacts listed in `complete.json` but not shipped in the selected export (`evaluation.json`, `tracking.csv`, review files, …). These remain the same limitation as in Week 4.

## 3. Coverage and denominators

Definition unchanged: community-month coverage = eligible / (eligible + unresolved); censored rows are counted separately and excluded from the denominator; member-month coverage weights each row by community size (users repeat across months).

| Full study | Eligible | Unresolved | Censored | Community-month | Member-month |
|---|---:|---:|---:|---:|---:|
| All label months | 7,490 | 4,072 | 183 | **64.78%** | **79.31%** |
| Fit (< 2017-07) | 5,295 | 3,076 | 0 | 63.25% | 80.26% |
| Validation (2017-07…12) | 926 | 433 | 0 | 68.14% | 78.33% |
| Test (2018-01…09) | 1,269 | 563 | 183 (all 2018-10) | 69.27% | 75.72% |

- The Week 4 totals and both coverage rates are reproduced exactly.
- The 1,269 evaluated test samples are **exactly** the set of eligible test transitions (0 differences). No hard eligible case was dropped from the Macro-F1 denominator, and unresolved/censored rows were not turned into `dissolve`.
- By size, community-month coverage is 63.5% (size 2), 65.5% (3–4), 76.5% (5–20) and 60.2% (> 20). Large groups are the least often resolved even though they dominate member-month coverage.
- Member-month coverage falls sharply in some test months, 2018-02 (56.8%) and 2018-09 (62.7%), and in validation 2017-11 (62.9%), because a few large communities are unresolved in those months. Monthly Macro-F1 in these months describes a smaller share of observed members.
- Eligible and unresolved communities have the same median size (2) and the same q10–q75, but their means differ (189.3 vs 90.8) and the q99 differs (5,751 vs 2,618). Equal medians therefore do not show that the two groups are alike.
- **2016:** 2,721 eligible, 1,678 unresolved, community-month 61.85%, member-month 82.99%. The 2016 label table contains no censored row (its last label month is 2016-12), so a 2016 censored count cannot be reported from this package.

Tables: `coverage_full_study_{overall,by_split,by_month,by_size,by_split_size,size_distribution}.csv`, `coverage_2016_{overall,by_month}.csv`.

## 4. Paired month-block confidence intervals

Re-checked under the **locked protocol** of `activity-study-001/protocol.json`, which matches Anh's locked evaluator: paired non-circular calendar blocks of 3 months, 2,000 draws, RNG seed 2026, six-class Macro-F1 averaged over seeds 42–44, 9 test months. The Week 4 audit had used 2-month blocks and 1,000 draws; that is now a sensitivity run.

| `hier_lr_dynamic` minus | ΔMacro-F1 | 95% CI (locked) | Draws > 0 | CI includes 0? |
|---|---:|---|---:|---|
| `hier_hgb_dynamic` | +0.0237 | [−0.0828; +0.0984] | 58% | Yes |
| `flat_hgb_dynamic` | +0.0476 | [−0.0410; +0.1082] | 73% | Yes |
| `flat_lr_dynamic` | +0.0502 | [−0.0375; +0.1163] | 75% | Yes |
| `B4_logreg` | +0.0806 | [−0.0292; +0.1359] | 86% | Yes |
| `A_no_dynamics_matched` (no D) | +0.0474 | [−0.0124; +0.0955] | 84% | Yes |
| `B2_random_forest` | +0.1552 | [+0.0630; +0.2100] | 100% | No |
| `B5_matched_boosting` | +0.1788 | [+0.0618; +0.2434] | 100% | No |

**Sensitivity:** seven variants: the locked run, bootstrap seeds 20261031, 1 and 7, 2-month blocks, circular 3-month blocks, and Macro-F1 over present classes only. For every comparison they agree on whether the CI includes zero (`ci_full_study_paired_block.csv`).

Interpretation:

- The proposed model's score advantage over HGB, flat models and LR is **not** month-robust. Only the advantages over RF and matched boosting exclude zero. This confirms Week 4 finding C04: say "highest point estimate", not "significantly better".
- The D-group ablation (+0.0474) is positive in 84% of draws but its CI includes zero. Thanh's statement that D helps (`thanh-lr-nod-hgb-20261117`) is correct as a point estimate. It should not be presented as stable across months, consistent with his own month table (gain concentrated in 2018-07…09).
- With 9 months and 3-month blocks there are only 7³ = 343 distinct resamples, so percentile bounds are coarse. The intervals describe variation over these observed months only, not generalization to other periods.

## 5. Cross-check of teammates' Week 5–6 results

| Source | What was compared | Result |
|---|---|---|
| Anh, `locked_metrics.evaluate_locked` (#37) | Δ and CI for the 7 pairs above, same frozen predictions | Identical (max gap 5e-17) |
| Trâm, `lr_hgb_cohort_intervals.csv` (#35), full study | LR−HGB Δ and CI, blocks 2 and 3, seed 20261031 | Identical, and her function reproduces its own published bounds |
| Thanh, `thanh-lr-nod-hgb-20261117` (#34) | Macro-F1 0.412 / 0.364 / 0.388 and grow+merge→dissolve 22 / 28 / 21 from row-level predictions | Identical |

Note for reporting: Trâm's published intervals use bootstrap seed 20261031, while the locked protocol and Anh's evaluator use 2026. At 3-month blocks the bounds happen to coincide. Reports should still state which seed was used.

## 6. Status and what remains

- Week 6 leakage, coverage and CI re-check: **done (late)** on the frozen Week 4 reference. No leakage, denominator or join error was found. The published CIs and the Week 5–6 numbers of Anh, Trâm and Thanh reproduce.
- The CI re-check for the 2016 rolling window and the external cohorts was not repeated here. External-cohort predictions are not in the local package, and the 2016 main window has only 3 months.
- No label version changed between Week 4 and this re-check, so no version comparison was needed. If labels change (e.g. after the 31-case review adjudication), rerun this script on the new reference.
- Still open: fitting logs (training-set cutoff), and the human agreement for the 31-case review. Reviewer A is not locked, and reviewer B is AI-assisted.
