# Thanh handoff: locked history rule and context-drift ablation

## Scope and preserved result

The history-conditional LR rule was run against the frozen 1,757-case package for both cohorts and seeds 42, 43 and 44. The immutable output is [history-rule-closure-v1.zip](../handoffs/history-rule-closure-v1/history-rule-closure-v1.zip), SHA-256 `e893fa62304129307770b09d7e6fdcdcbba61b4c4143e0ccbfb787d286fe70d5`. It contains 5,271 per-case rule rows, source-model routing, the input acknowledgement, evaluation tables and replay evidence. The three seeds produce identical predictions on these inputs; they are repeat runs, not independent samples. The failed results are retained as produced; no rule or threshold was changed after seeing them.

## Acceptance result

The rule must have a paired 95% interval above zero and must not increase true-dissolve cases predicted as another event in any seed. Neither condition was satisfied for all comparisons, so retain `hier_lr_dynamic`.

| Cohort | Comparator | Mean Macro-F1 difference, rule minus comparator | Paired 95% interval | Dissolve guard | Decision |
|---|---|---:|---:|---|---|
| ApplyingToCollege (843 cases) | Hierarchical LR | -0.003609 | [-0.008779, +0.014416] | Pass | Fail |
| ApplyingToCollege (843 cases) | Hierarchical HGB | +0.005930 | [-0.029951, +0.061209] | Fail | Fail |
| Hockey (914 cases) | Hierarchical LR | -0.000424 | [-0.009588, +0.012381] | Fail | Fail |
| Hockey (914 cases) | Hierarchical HGB | +0.010179 | [-0.026373, +0.050926] | Fail | Fail |

The comparison tables and current verdict are in [history-rule-closure-v1 results](tables/history-rule-closure-v1/current_status.json). The complete class/month tables are `per_class_month.csv` and `monthly.csv` in that directory and in the ZIP. Against hierarchical LR, the rule's monthly Macro-F1 is higher/tied/lower in 12/6/3 of 21 months for ApplyingToCollege, and 1/8/12 months for Hockey. Class F1 changes are mixed: for example, grow improves by 0.0059 in ApplyingToCollege but falls by 0.0176 in Hockey; merge improves by 0.0100 and 0.0343 respectively. Rare-class supports are small (grow: 6 and 16; merge: 6 and 24), so these differences locate where scores move but do not establish a mechanism.

An independent standard-library confusion-matrix calculation for the rule on ApplyingToCollege, seed 42, gives Macro-F1 `0.247232571187221` on 843 cases. It matches the recorded evaluator value exactly (absolute difference 0). This is a spot-check of the archived predictions and metrics, not a new experiment.

## Separate context-drift ablation

On the previously exposed original cohort's January–September 2018 final period, **omitting context drift scores 0.4255 Macro-F1 versus 0.4117 with the full model**. This is the component ablation reported in [WEEK1_REPORT.md](WEEK1_REPORT.md), not the history-conditional rule's score. Full minus no-context-drift is -0.0138, with descriptive paired interval [-0.0375, +0.0012]; the full model is higher in 1 of 9 months. The external cohort gives the reverse small point direction (+0.0033 full minus control), with interval [-0.0031, +0.0056]. The evidence is mixed and the intervals include zero, so it does not justify selecting a new primary.

The committed context-drift summary gives aggregate scores and monthly contrasts but not a class-specific paired table for that feature deletion. No class-level cause is claimed here. The 0.4255 result is a retrospective ablation on an exposed period, not an independent confirmation.

## Verification boundary

The closure bundle's recorded clean-clone replay matches all nine result groups, including all eight invariant numeric tables. The external SHA-256 matches the checksum in the handoff directory. This verifies the frozen prediction/evaluation pipeline; it does not establish unseen-data performance or historical execution chronology for the original producer record.
