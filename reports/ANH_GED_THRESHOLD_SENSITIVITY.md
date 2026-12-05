# GED Threshold Sensitivity Analysis

## 1. Objective and Scope

The GED threshold sensitivity analysis was conducted to investigate how changes in GED thresholds affect community evolution labels and model evaluation results.

The experiment covered two cohorts:

- `college-admissions-001`
- `hockey-community-001`

The analysis used the previously generated frozen predictions stored in `predictions_cohort_baselines.csv`. The prediction dataset included seven models and three random seeds (42, 43, and 44), resulting in 21 model-seed groups per cohort.

The experiment focused on varying GED thresholds using the available aggregate GED handoff evidence and reevaluating the existing predictions. Models were not retrained, new predictions were not generated, and graph partitioning was not rerun. The graph snapshots and membership snapshots required to reproduce the complete graph partitioning process were unavailable in the input data used for this analysis.

## 2. Experimental Configurations

Five GED configurations were evaluated:

| Configuration | Alpha | Beta | Dissolve Threshold |
|---|---:|---:|---:|
| baseline | 0.50 | 0.50 | 0.10 |
| link_low | 0.45 | 0.45 | 0.10 |
| link_high | 0.55 | 0.55 | 0.10 |
| dissolve_low | 0.50 | 0.50 | 0.05 |
| dissolve_high | 0.50 | 0.50 | 0.15 |

The alpha and beta thresholds control the acceptance conditions for inclusion relationships between communities at consecutive time points. A pair is accepted if its forward inclusion value reaches alpha or its backward inclusion value reaches beta. The dissolve threshold was varied independently to examine its effect on community dissolution classification.

The evaluation used a fixed six-class label order:

`stable`, `grow`, `shrink`, `merge`, `split`, and `dissolve`.

## 3. Baseline Reproduction Validation

Before evaluating alternative configurations, the baseline was reproduced using the provided inclusion-pair evidence and labels.

| Cohort | Label Rows | Inclusion Pairs | Baseline Accepted Pairs | Recomputed Accepted Pairs | Mismatches |
|---|---:|---:|---:|---:|---:|
| college-admissions-001 | 2,209 | 13,285 | 109 | 109 | 0 |
| hockey-community-001 | 2,914 | 14,813 | 181 | 181 | 0 |

Both cohorts passed the baseline validation, with zero mismatches between the original and recomputed accepted-pair counts. This confirms that the baseline reproduction was consistent with the supplied GED evidence.

## 4. Effects of GED Threshold Changes on Evaluation Coverage and Labels

Changing GED thresholds can affect both the evolution labels and the number of eligible cases included in evaluation.

| Cohort | Configuration | Baseline Cases | Cases Under Configuration |
|---|---|---:|---:|
| College | baseline | 1,407 | 1,407 |
| College | link_low | 1,407 | 1,408 |
| College | link_high | 1,407 | 1,402 |
| College | dissolve_low | 1,407 | 1,331 |
| College | dissolve_high | 1,407 | 1,430 |
| Hockey | baseline | 1,588 | 1,588 |
| Hockey | link_low | 1,588 | 1,592 |
| Hockey | link_high | 1,588 | 1,573 |
| Hockey | dissolve_low | 1,588 | 1,394 |
| Hockey | dissolve_high | 1,588 | 1,703 |

The number of cases whose labels changed relative to the baseline was:

| Cohort | link_low | link_high | dissolve_low | dissolve_high |
|---|---:|---:|---:|---:|
| College | 1 | 7 | 76 | 23 |
| Hockey | 5 | 22 | 194 | 115 |

The results indicate that changes to the dissolve threshold produced larger changes in evaluation coverage, particularly under `dissolve_low`. In the Hockey cohort, the number of eligible cases decreased from 1,588 to 1,394. In the College cohort, it decreased from 1,407 to 1,331.

Some cases may become ineligible or newly eligible when thresholds change. However, newly eligible cases without corresponding frozen predictions were not scored. Therefore, the evaluation only reflects cases for which predictions were already available and which satisfied the eligibility conditions of the corresponding scoring view.

## 5. Effects on Macro-F1

Macro-F1 was calculated over the fixed set of six classes. If a class had no samples or no corresponding predictions, its F1-score was defined as zero and remained included in the Macro-F1 calculation.

The following values represent descriptive averages across the 21 model-seed groups in each cohort:

| Cohort | Baseline | link_low | link_high | dissolve_low | dissolve_high |
|---|---:|---:|---:|---:|---:|
| College | 0.210294 | 0.210294 | 0.209529 | 0.211464 | 0.210294 |
| Hockey | 0.289706 | 0.295185 | 0.290664 | 0.291425 | 0.289706 |

For the College cohort, the alternative configurations produced only small differences relative to the baseline. `dissolve_low` showed a slightly higher average Macro-F1, while `link_high` showed a slightly lower value.

For the Hockey cohort, `link_low` achieved a higher average Macro-F1 than the baseline. However, this difference cannot be interpreted directly as an improvement in model prediction performance. Changing GED thresholds also changes the reference labels and the set of cases included in evaluation.

Consequently, the observed Macro-F1 differences reflect the sensitivity of evaluation results to GED label construction and case selection, rather than evidence of improved predictive capability.

## 6. Per-Class and Monthly Analysis

The detailed analysis used three scoring views:

- `original`: the original case universe with baseline labels.
- `common_original`: the shared retained case universe with baseline labels.
- `alternative`: the same shared retained case universe with alternative GED labels.

These views separate the effect of changing the evaluation case universe from the effect of changing the reference labels.

The per-class results showed that sensitivity varied across the six evolution classes. Classes with low support, such as `stable`, `grow`, `merge`, and `split`, were particularly susceptible to F1 fluctuations when only a small number of cases changed labels or eligibility.

Several notable changes were observed:

- In Hockey, `link_high` increased the F1-score of `shrink` by approximately 0.02848 in total effect, while decreasing the F1-score of `split` by approximately 0.02276.
- In Hockey, `link_low` increased the F1-score of `split` by approximately 0.02704.
- In College, `link_high` decreased the F1-score of `grow` by approximately 0.01834.
- Under `dissolve_low`, the support of `dissolve` decreased from approximately 781 to 754 in College and from approximately 828 to 725 in Hockey.

The per-class F1 values are descriptive aggregates across model-seed groups. They should be interpreted together with class support, particularly for rare classes.

The monthly analysis also identified several notable fluctuations. The most prominent case occurred in the Hockey cohort during April 2017 under the `link_high` configuration:

| Scoring View | Mean Macro-F1 | Mean Number of Cases |
|---|---:|---:|
| original | 0.32314 | 33 |
| common_original | 0.32581 | 32 |
| alternative | 0.19882 | 32 |

The decrease was primarily associated with label changes. Under the `alternative` scoring view, the `split` class had no remaining support and therefore received an F1-score of zero. The F1-score of `shrink` also decreased from approximately 0.42857 to 0.28571. Meanwhile, `dissolve` maintained a relatively high F1-score of approximately 0.90723.

Because Macro-F1 averages the F1-scores of all six classes, the disappearance of a rare class still affects the overall score. Therefore, this monthly decrease reflects changes in the reference labels and class distribution within the evaluation set. It does not provide sufficient evidence that the model's predictive capability suddenly deteriorated.

## 7. Paired Block Bootstrap

Paired block bootstrap was used to estimate the uncertainty of Macro-F1 differences. The procedure used the following parameters:

| Parameter | Value |
|---|---|
| Number of bootstrap draws | 2,000 |
| Block length | 3 consecutive months |
| Random seed | 2026 |
| Confidence interval | 95% percentile |
| Time unit | Calendar month |
| Paired sampling scope | Identical sampled blocks within each cohort |

The time axis was standardized to a continuous monthly calendar from January 2017 to September 2018, covering 21 months per cohort. Months without observations were retained on the calendar axis with zero confusion matrices.

For each bootstrap replicate, the same sampled block sequence was applied across configurations, models, seeds, and scoring views within the same cohort. The six-class confusion matrices were aggregated across sampled months. Macro-F1 was calculated separately for each seed and then averaged across the three seeds to obtain the model score. Paired differences were subsequently calculated between configurations.

Three components of the differences were examined:

- Selection effect = common_original − original.
- Label effect = alternative − common_original.
- Total effect = alternative − original.

The bootstrap analysis produced 210 paired comparison rows. All reported label-effect confidence intervals contained zero in the summarized comparisons. Some selection-effect and total-effect confidence intervals did not contain zero, indicating that changes in the evaluation case universe, or the combined effects of case selection and label changes, can influence evaluation results.

However, these comparisons were conducted using frozen predictions and the specific GED configurations examined in this experiment. No multiple-comparison adjustment was applied. Therefore, comparisons with confidence intervals excluding zero should be treated as exploratory findings rather than definitive general conclusions.

## 8. Experimental Limitations

The experiment has several limitations:

1. Complete graph snapshots and membership snapshots were unavailable, preventing graph partitioning and the full GED process from being reproduced from the original graph data.
2. The analysis used aggregate GED handoff evidence rather than rerunning the complete community detection pipeline.
3. Predictions were kept fixed; models were not retrained using the alternative GED labels.
4. Newly eligible cases without corresponding frozen predictions were excluded from scoring.
5. Classes with low support were more susceptible to substantial F1 fluctuations when only a small number of cases changed.
6. Bootstrap comparisons covered multiple configurations and models, but no multiple-comparison adjustment was applied.

## 9. Conclusion

The experiment successfully reproduced the GED baseline for both cohorts. Changes in GED thresholds affected the number of eligible cases, evolution labels, and evaluation results. Dissolve threshold changes produced particularly noticeable coverage variations, while link threshold changes affected selected classes, including `grow`, `shrink`, and `split`.

The paired block bootstrap showed that some selection-effect and total-effect differences had confidence intervals excluding zero. However, these findings do not demonstrate improved predictive performance. Instead, they indicate that evaluation results are sensitive to GED label construction rules and the set of cases included in scoring.

Given the lack of graph and membership snapshots, these findings should be interpreted as a sensitivity analysis based on the supplied GED evidence and frozen predictions, rather than a complete reproduction of the community detection and model training pipeline.