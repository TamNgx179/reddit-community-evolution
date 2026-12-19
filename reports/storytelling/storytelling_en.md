# Interaction History and Two-Stage Architecture in Forecasting Reddit Community Evolution

## Part A: Data Story

On Reddit, a subreddit is merely an activity context defined by the platform and can contain several interaction communities. When monthly reply graphs are built from direct account-to-account replies and partitioned with the Leiden algorithm, the resulting clusters represent operational interaction communities. Tracking member and edge changes across these groups month by month helps characterize how the conversation network shifts over time. These groups change over time as accounts enter, leave, or redirect replies across discussions. Consequently, the forecasting unit is one source community at the end of month `t`, not a whole subreddit or an individual user. Given such a community, the task is to predict its next-month transition at `t+1` across six structural events: `stable`, `grow`, `shrink`, `merge`, `split`, or `dissolve`. Under the monthly tracker—an adaptation of Group Evolution Discovery (GED) based on shared-member fraction and internal weighted-degree importance—`dissolve` indicates only that no sufficiently strong successor was found, not that a social group ceased to exist offline.

### Over One-Third of Transitions Remain Unresolved and 91.96% of Final Cases Are Dissolve

Evaluating this problem realistically requires checking label coverage across all 45 months of the main cohort (`full-study`) and class skew in the final evaluation window (Figure 1). Across 45 months, the tracker records 11,562 community-month transitions, of which 7,490 (64.78%) resolve into the six event labels. The remaining 4,072 transitions (35.22%) stay `unresolved`, alongside 183 end-of-horizon `censored` cases. Within the final evaluation window (9 months, 1,269 cases across 2018-01..09), 1,167 cases carry `dissolve` (91.96%), whereas `grow` has 19 cases and `merge` has 15.

![Label resolution coverage and six-class imbalance](figures/en/fig1_scale_and_coverage.png)

*Figure 1. Label resolution coverage across four community-size bands over all 45 months (left, with 183 censored cases separated) and six-class distribution in the final evaluation window of 1,269 cases across 9 months from 2018-01 to 2018-09 (right).*

In the left panel of Figure 1, communities larger than 20 members (`>20`) show the lowest coverage at 60.2% (374/621 transitions), while size-2 pairs account for 7,580 transitions at 63.5% coverage. On the right, `dissolve` accounts for a very large share of final-window labels. Consequently, overall Accuracy is insufficient for evaluation: a trivial majority baseline predicting `dissolve` reaches 91.96% Accuracy yet scores only 0.1597 on six-class `Macro-F1`. Conversely, this 91.96% rate characterizes only the final window (9 months, 1,269 cases) and not all communities.

### How Much Do Interaction History and Two-Stage Architecture Contribute?

Given this imbalance, the research question asks how much a two-stage architecture and nine dynamic history features contribute using only information observed through the current month without future leakage. To ensure a fair comparison, the proposed **two-stage dynamic LR** (`hier_lr_dynamic`, separating `dissolve` in stage one and classifying five active events in stage two) is evaluated on identical sample keys and training cutoffs. It uses 37 cutoff-safe fields and is compared against five declared baselines. Within those five baselines, `HGB` (`HistGradientBoostingClassifier`, a nonlinear tree family) is the model family used in two baselines: the static (`B4`) and dynamic (`B5`) hierarchical variants. Static features comprise 28 structural, contextual, current-activity, and prior-lineage fields, whereas dynamic features add nine dynamic history features measured over up to three prior months. All pairwise contrasts use paired moving-block bootstrap (2,000 three-month contiguous block draws across training random seeds 42, 43, and 44) to estimate 95% confidence intervals (`95% CI`) without treating three seeds as independent samples.

### Two-Stage Architecture Shows Favorable Gains While History's Contribution Remains Uncertain

On the final evaluation window (9 months, 1,269 cases), controlled contrasts separate architectural gains from the nine dynamic history features (Figure 2). Two-stage dynamic LR reaches 0.4117 `Macro-F1`, exceeding the majority baseline (0.1597), persistence baseline (0.1562), **static two-stage HGB** (`hier_hgb_static`, 0.3728), and two flat LR variants. Specifically, the development-tuned flat LR (`flat_lr_dynamic`) scores 0.3616 (point difference `+0.0501`, no bootstrap CI computed), while the matched flat LR (`A_flat_matched`) scores 0.3321. Between the two flat variants, only matched flat LR shares identical hyperparameters with the primary model and therefore serves as the fair architectural control.

![Baseline comparison and matched contrast confidence intervals](figures/en/fig2_baselines_and_ablation.png)

*Figure 2. Mean six-class Macro-F1 across three seeds on the final evaluation window (9 months, 1,269 cases, left) and 95% CIs from 2,000 three-month-block bootstrap draws (right). Hyperparameter note: tuned flat LR (`flat_lr_dynamic`) uses C = 0.1 without class weighting, whereas matched flat LR (`A_flat_matched`) matches the primary model at C = 1.0 and class_weight = balanced.*

In the right panel of Figure 2, the difference over matched flat LR on the main cohort is `+0.0796` with a 95% CI above zero (`[+0.0291, +0.1106]`), while the difference over the static two-stage HGB reference is `+0.0390` (`[+0.0056, +0.0744]`). However, the gain over matched flat LR carries a rare-event trade-off: true `dissolve` predictions rise from 664 to 1,103 of 1,167 cases, whereas `grow` recall drops from 52.6% to 15.8%. Extending this matched flat LR contrast yields positive point differences in all five cohorts, with 95% CIs strictly above zero on the main cohort, admissions, and Hockey.

Conversely, the contribution of dynamic history remains uncertain. When keeping the two-stage architecture fixed and removing only the nine dynamic history features (`A_no_dynamics_matched`, 0.3643), `Macro-F1` on the main cohort drops by 0.0474 while the 95% CI (`[-0.0124, +0.0955]`) still includes zero. Moreover, removing the nine dynamic history features on the political cohort raises `Macro-F1` from 0.3690 to 0.3777. Current evidence is therefore insufficient to establish an independent contribution of the nine dynamic history features.

### No Consistent Advantage of LR over HGB Is Established Across Five Cohorts

When two-stage dynamic LR is compared against the attribute-matched **dynamic two-stage HGB** comparator (`hier_hgb_dynamic`, 0.3880 on the final evaluation window), the paired 95% CI (`[-0.0828, +0.0984]`) already includes zero. This raises the question of whether rankings hold across distinct topical domains (Figure 3). The extended check covers five cohorts: the main cohort (1,269 cases), political (286 cases), and ideological (493 cases) over nine months, plus admissions (ApplyingToCollege, 843 cases) and Hockey (914 cases) over 21 months.

![Cross-cohort comparison between hierarchical LR and dynamic HGB](figures/en/fig3_cross_cohort_lr_vs_hgb.png)

*Figure 3. Mean Macro-F1 of two-stage dynamic LR and dynamic two-stage HGB (left) and 95% CIs for LR minus HGB from 2,000 paired three-month-block bootstrap draws across five cohorts (right).*

In the right panel of Figure 3, LR achieves higher point estimates in four cohorts (`+0.0237`, `+0.0190`, `+0.0095`, `+0.0106`) but reverses to `-0.0398` on the ideological cohort (0.3646 vs. 0.4044 for HGB). Crucially, all five 95% CIs cross zero. Month by month, two-stage dynamic LR outperforms dynamic two-stage HGB in only 5 of 9 months on the main cohort and 7 of 21 months each on admissions and Hockey. No consistent advantage of LR over dynamic HGB is established across cohorts, and all five evaluations remain retrospective checks on already observed data.

### History-Conditional Model Selection Fails All Four Acceptance Checks

To test whether history helps only when communities are active in both the current and prior months, the team conducted a pre-locked retrospective check of a history-conditional selection rule (`history_conditional_lr_v1`) on `admissions` (843 cases) and `Hockey` (914 cases) (Figure 4). The rule selects two-stage dynamic LR when activity occurs in both months and the variant without the nine dynamic history features otherwise. Acceptance required a 95% CI lower bound strictly above zero and no increase in `dissolve` false alarms across any seed.

![Retrospective check outcomes for the history-conditional rule](figures/en/fig4_history_rule_check.png)

*Figure 4. Four paired 95% CIs for history_conditional_lr_v1 minus comparators (left) and count of true dissolve cases mispredicted at seed 42 (right; seeds 42, 43, and 44 are identical; the non-increasing dissolve false-alarm guard failed in three of four contrasts).*

Figure 4 shows that the conditional rule fails all four retrospective checks. Point differences relative to two-stage dynamic LR are slightly negative (`-0.0036` on `admissions` and `-0.0004` on `Hockey`), and all four CIs include zero. Furthermore, `dissolve` false alarms increase in three of four contrasts, rising from 80 to 110 cases against LR on `Hockey`. Empirical evidence therefore does not support replacing two-stage dynamic LR with this selection rule.

### Many Grow and Merge Cases Are Predicted as Dissolve

Mispredictions into `dissolve` can be observed in illustrative cases sampled at `seed 42` (to inspect error types only, not to estimate frequencies). First, in admissions (`2017-02` to `2017-03`), `c26`—a community of 2 members—has true label `grow`, yet both dynamic models predict `dissolve` (selected under `3_both_wrong_grow_to_dissolve` as the earliest `grow` case misclassified as `dissolve` by both models). In a contrasting model-disagreement example, `c26`—a community of 3 members in Hockey (`2017-07` to `2017-08`)—also carries true label `grow`: two-stage dynamic LR predicts `grow`, whereas dynamic two-stage HGB predicts `dissolve` (selected under `1_lr_only_win_grow_merge` as the largest-size, earliest-month `grow`/`merge` case where LR succeeds and HGB fails). To quantify population frequencies, Figure 5 presents six-class performance on the final evaluation window (9 months, 1,269 cases) alongside `grow+merge` mispredictions as `dissolve` across three cohorts.

![Per-class F1 and rate of grow/merge cases predicted as dissolve](figures/en/fig5_rare_class_dissolve_errors.png)

*Figure 5. Six-class F1 on the 1,269 final-window cases over 9 months (left) and percentage of grow plus merge cases predicted as dissolve at seed 42 across three cohorts (right; identical across seeds 42, 43, and 44).*

In the left panel of Figure 5, both models score 0.0000 `F1` on `stable` (4 cases). Dynamic HGB scores higher on `grow` (0.1277 vs. 0.0968), `shrink` (0.4667 vs. 0.4444), and `dissolve` (0.9640 vs. 0.9587), whereas two-stage LR scores higher on `merge` (0.2308 vs. 0.1132) and `split` (0.7397 vs. 0.6567). In the right panel, `grow+merge` predictions as `dissolve` are high on the main cohort final window (LR: 22/34 = 64.7%; HGB: 21/34 = 61.8%) and `Hockey` (LR: 30/40 = 75.0%; HGB: 34/40 = 85.0%), while LR is lower on `admissions` (5/12 = 41.7% vs. HGB 9/12 = 75.0%). Additionally, lowering the tracker's `dissolve` threshold from 0.10 to 0.05 across all 11,562 transitions shifts 623 cases to `unresolved`; within the final evaluation window, only 68 cases leave the scored set and Macro-F1 on the retained 1,201 cases barely changes (from 0.4117 to 0.4136). However, no experiment yet isolates the separate effects of threshold sensitivity and first-stage `dissolve` predictions.

### Retaining Two-Stage LR as the Primary Model with Conditional Scope

Taken together, two-stage dynamic LR (0.4117 `Macro-F1`) is retained as the primary model. This decision reflects positive bootstrap intervals over matched flat LR (`+0.0796`) and the static two-stage HGB reference (`+0.0390`), while avoiding adoption of a history-conditional rule that failed retrospective checks. Still, the conclusion carries clear boundaries: no consistent advantage over dynamic two-stage HGB is established across five cohorts. Rare-event detection for `grow` and `merge` remains constrained by high `dissolve` predictions and the 35.22% unresolved transition rate.

---

## Part B: Deliverables

### Storyboard Table

| Stage | Section in Part A | Message | Figure |
| :--- | :--- | :--- | :--- |
| Context | Over One-Third of Transitions Remain Unresolved and 91.96% of Final Cases Are Dissolve | Only 64.78% of transitions resolve across 45 months (lowest in `>20`, 60.2%) and 91.96% of final cases are `dissolve`. | `figures/en/fig1_scale_and_coverage.png` |
| Question & Approach | How Much Do Interaction History and Two-Stage Architecture Contribute? | Compare `hier_lr_dynamic` against five baselines and matched ablations on identical sample keys via 2,000 three-month-block bootstrap draws. | None |
| Evidence 1 | Two-Stage Architecture Shows Favorable Gains While History's Contribution Remains Uncertain | Two-stage LR reaches `0.4117` with positive CIs over matched flat LR and static HGB (trading lower `grow` recall), while `political` scores higher without dynamic history. | `figures/en/fig2_baselines_and_ablation.png` |
| Evidence 2 | No Consistent Advantage of LR over HGB Is Established Across Five Cohorts | LR leads 4/5 cohorts in point estimate, reverses on `ideological` (`-0.0398`), yields CIs spanning zero, and leads only 5/9 or 7/21 months. | `figures/en/fig3_cross_cohort_lr_vs_hgb.png` |
| Evidence 3 | History-Conditional Model Selection Fails All Four Acceptance Checks | The retrospective check for `history_conditional_lr_v1` fails all four tests on `admissions` and `Hockey` as all CIs include zero. | `figures/en/fig4_history_rule_check.png` |
| Insight | Many Grow and Merge Cases Are Predicted as Dissolve | Misclassification of `grow+merge` as `dissolve` is high on the main cohort (`64.7%` LR, `61.8%` HGB) and `Hockey` (`75.0%` LR, `85.0%` HGB); threshold shift leaves F1 nearly unchanged. | `figures/en/fig5_rare_class_dissolve_errors.png` |
| Conclusion | Retaining Two-Stage LR as the Primary Model with Conditional Scope | Retain two-stage LR as primary without claiming superiority over dynamic HGB across domains; address rare-event bias and coverage. | None |

### Message–Evidence Provenance Table

| Message | Source | Cohort | Cases | Months | Metric | Comparison Condition |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Over one-third of transitions remain unresolved (lowest in >20, 60.2%) and most final cases are dissolve. | S1, S2 | main cohort | 11,562; 1,269 | 45; 9 | Coverage; Support | 183 censored cases excluded |
| Proposed model exceeds matched flat LR across all 5 cohorts (CI>0 on main, admissions, Hockey; lower grow recall). | S2, S3, S4, S9, S14 | 5 cohorts | 286–1,269 | 9; 21 | Macro-F1; Recall; 95% CI | Identical keys, 2,000 bootstrap draws |
| Removing the nine dynamic history features lowers point score on main cohort (CI spans 0) yet raises political from 0.3690 to 0.3777. | S4, S11 | main cohort; political | 1,269; 286 | 9 | Delta Macro-F1; 95% CI | Two-stage architecture kept fixed |
| Linear model leads four cohorts, reverses on ideological, spans zero in all CIs, and leads 5/9 or 7/21 months. | S4, S5, S12 | 5 cohorts | 286–1,269 | 9; 21 | Delta Macro-F1; 95% CI | Retrospective evaluation, 3 seeds |
| History-conditional selection fails all four retrospective acceptance tests. | S6, S7 | admissions; Hockey | 843; 914 | 21 | Delta; Dissolve guard | Lower CI > 0 across all seeds |
| Rare-class collapse into dissolve concentrates in main cohort and Hockey; 0.10→0.05 shifts F1 0.4117→0.4136. | S2, S8, S10, S13 | main cohort; admissions; Hockey | 34; 12; 40; 68 | 9; 21 | Class F1; Collapse rate | Unique cases at seed 42; 1,201 common |

**Source file paths:**
- `S1`: `docs/RESULTS.md` and `reports/combined-midterm2-20261111/B_coverage_by_size.csv`
- `S2`: `reports/tables/report-evidence-closure/per_class_mean.csv`
- `S3`: `reports/tables/report-evidence-closure/overall.csv`
- `S4`: `reports/tables/report-evidence-closure/cohort_contrasts.csv`
- `S5`: `reports/tables/report-evidence-closure/cohort_inventory.csv`
- `S6`: `reports/tables/history-rule-closure-v1/decisions.csv`
- `S7`: `reports/tables/history-rule-closure-v1/event_diagnostics.csv`
- `S8`: `reports/tables/tram_cohort_paired_analysis_20261206/grow_merge_to_dissolve_summary.csv`
- `S9`: `reports/tables/report-evidence-closure/method_details.json`
- `S10`: `reports/tables/tram_cohort_paired_analysis_20261206/representative_12_cases.csv` (rows 3 and 7)
- `S11`: `reports/tables/sna-feedback-20261111/external_history_replication_results.json` and `notebooks/core/05_temporal_activity_study.ipynb`
- `S12`: `reports/tables/week4-comparison-20261111/per_month_macro_f1.csv` and `reports/tables/history_rule_baselines_20261130/evaluation_results/monthly.csv`
- `S13`: `reports/tables/sna-feedback-20261111/ged_frozen_prediction_sensitivity.csv`
- `S14`: `reports/tables/cross-cohort-evidence/comparisons.csv`

### Core Result Summary: Three Observations, Two Insights, and One Conclusion

Across the 1,269 cases of the main cohort final evaluation window, `hier_lr_dynamic` achieves a Macro-F1 score of 0.4117, outperforming the flat model configured with identical features by 0.0796 points (95% CI `[+0.0291, +0.1106]`). When the nine dynamic history features are removed, Macro-F1 drops by 0.0474, yet the 95% confidence interval (`[-0.0124, +0.0955]`) still includes zero. Compared with `hier_hgb_dynamic`, the point difference of 0.0237 is likewise accompanied by a confidence interval containing zero (`[-0.0828, +0.0984]`).

These results indicate that empirical support for the two-stage architecture is clearer than evidence for an independent contribution of the nine dynamic history features, even though the two-stage head trades rare-event `grow` recall (true `dissolve` predictions rise from 664 to 1,103 of 1,167 cases while `grow` recall drops from 52.6% to 15.8%). At the same time, obtaining a higher point estimate is insufficient to establish superiority of the linear model over a nonlinear model supplied with identical information.

Consequently, `hier_lr_dynamic` is an appropriate choice to retain as the primary model, but it should neither be claimed as superior to `hier_hgb_dynamic` nor treated as proof that the nine dynamic history features reliably improve forecasting.

### Appendix: Key Cross-Check Fields for Illustrative Cases (`S10`)

Selected cross-check columns for the two illustrative transitions (rows 3 and 7 in `reports/tables/tram_cohort_paired_analysis_20261206/representative_12_cases.csv`; the complete 47-column CSV stays in the repository):

| Cohort | Transition Months | Community ID | Seed | True Label (`y_true`) | LR Prediction | HGB Prediction | Selection Rule (`selection_rule`) |
| :--- | :--- | :--- | ---: | :--- | :--- | :--- | :--- |
| `college-admissions-001` | `2017-02 -> 2017-03` | `c26` | 42 | `grow` | `dissolve` | `dissolve` | True grow misclassified as dissolve by both hier_lr_dynamic and hier_hgb_dynamic. |
| `hockey-community-001` | `2017-07 -> 2017-08` | `c26` | 42 | `grow` | `grow` | `dissolve` | True grow/merge where hier_lr_dynamic is correct and hier_hgb_dynamic fails (largest size, earliest month). |
