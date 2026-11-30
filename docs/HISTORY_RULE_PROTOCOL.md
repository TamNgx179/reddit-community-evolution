# History-conditional LR: locked retrospective recheck

## Purpose and status

This experiment checks one fixed rule on **already observed cohorts**. It is not an untouched-cohort test. The rule uses full hierarchical LR when member-activity history is available and matched no-D hierarchical LR otherwise. Full LR and HGB remain the two comparators. No primary model is replaced by preparing this protocol.

The authoritative machine-readable lock is [history-rule-recheck-20261130-v1.json](../configs/history-rule-recheck-20261130-v1.json). Its SHA-256 is recorded in [the checksum file](history-rule-recheck-20261130-v1.sha256). Commit this lock before generating the missing no-D baseline and before Thanh runs the conditional rule. Do not amend the lock after inspecting the new rule's results. Corrections require a separately versioned protocol and an explicit record of prior exposure.

## What was already known

Week 4–5 history and error analysis motivated the rule. On the main cohort's 1,269 cases from January–September 2018, full LR minus no-D was +0.0569 Macro-F1 in the activity-history stratum and −0.0053 without history. A conditional replay on that exposed sample had already been inspected. On 286 political-cohort cases from the same months, its difference was approximately −0.0017 against full LR and +0.0173 against HGB, with intervals containing zero. These results are motivation, not confirmation.

The selected college and hockey windows have also been scored previously: LR minus HGB was +0.0095 and +0.0106 respectively. The lock includes hashes of the prior evidence. Administrative week numbers do not prove chronological preregistration. Any candidate runs already performed by teammates must be declared when submitting the new results.

## Fixed cohorts and windows

| Cohort ID | Source corpora | Training labels | Evaluation labels | Cases | Activity history available / unavailable |
|---|---|---|---|---:|---:|
| `college-admissions-001` | Cornell, ApplyingToCollege | Before January 2017, 564 cases | January 2017–September 2018, 21 months | 843 | 578 / 265 |
| `hockey-community-001` | hockey, hockeyplayers | Before January 2017, 674 cases | January 2017–September 2018, 21 months | 914 | 608 / 306 |

Evaluation feature months are December 2016–August 2018. Features stop at month t and labels describe t→t+1. Seeds are exactly **42, 43, 44**. Keep every frozen resolved key in both windows. Preserve unresolved and censored statuses separately, without adding them to six-class Macro-F1.

## Exact history definition

Use only `context_history_missing`, as defined in `src/reddit_sna/features/activity.py`. For the fixed member set of community C_t, the value is zero when at least one authored record is observed in **both t and t−1**. It is one when either month's authored-record total is zero. This gate is available at t.

This is member-activity history, not accepted community lineage. It is not the `history_missing` flag, a nonzero predecessor count, a persistent reply edge, or a guarantee that every member was fully observed. A community can have no accepted predecessor and still have activity history. Zero historical internal replies do not imply absent authored activity. Missing or invalid gate values must stop the run rather than silently select a model.

This code-grounded definition is frozen for handoff. Thanh must acknowledge the exact protocol hash before running the conditional rule. Preparation does not record an acknowledgement on Thanh's behalf.

## One rule and fixed models

For each evaluation sample and seed:

1. If `context_history_missing == 0`, copy the six probabilities and prediction from `hier_lr_dynamic`.
2. Otherwise, copy them from `A_no_dynamics_matched`.

Do not fit a new gate, tune a threshold, blend probabilities, select by true label, or modify the rule after seeing its results. The model and feature definitions are pinned in the JSON lock. Full LR has 37 features. Matched no-D retains 28 features by removing exactly the nine D fields, while keeping two-tier LR, StandardScaler, C=1 and balanced class weights. HGB retains its archived fixed definition.

The two archives contain full LR and HGB predictions but **no archived no-D predictions**. After the protocol commit, generate the missing baseline using only each cohort's archived pre-2017 development samples. Clearly identify these as new supplemental baseline predictions. Before packaging them, refit fixed full LR and HGB and require every saved prediction to reproduce for all three seeds. No conditional-rule scores are generated during this preparation.

## Evaluation and acceptance

Use the evaluator in `src/reddit_sna/evaluation/locked_metrics.py` at the pinned base commit. Score all six classes in the fixed order, including absent classes with F1=0. The primary score is the mean of the three seed-level Macro-F1 scores on the complete window, not an average of monthly scores and not three independent datasets.

Use paired moving-block bootstrap with **2,000 draws, contiguous three-month blocks and RNG seed 2026**. Sample non-circular block starts uniformly, concatenate enough blocks and truncate to the original number of months. Use the same sampled months across models and seeds. Compute F1 from summed confusion matrices per seed, average seed scores, then obtain the 2.5th and 97.5th percentiles of the paired score difference.

Evaluate four contrasts separately: new rule minus full LR and new rule minus HGB in each of the two cohorts. A contrast passes only when:

- The lower bound of its 95% Macro-F1 difference interval is strictly greater than zero.
- In **each seed**, the count `y_true == dissolve AND y_pred != dissolve` does not exceed that of the comparator on the same keys.

Report each cohort/comparator decision, including failure or unavailable results. Overall acceptance requires all four contrasts to pass. These are descriptive unadjusted intervals. They do not establish independent replication or a multiplicity-controlled general superiority claim.

Also export Macro-F1 by seed, class support/F1/recall, monthly errors, correct grow/merge counts, grow/merge predicted as dissolve, and dissolve false alarms. Do not confuse a false event alarm on a true dissolve with predicting dissolve for a true event. Rare-class results remain diagnostic and must be reported even if the main criterion passes.

## Shared input contract

Use the exact same package for Thanh and Trâm. Join by `cohort` plus `reference_id`, `feature_month`, `community_id`, `label_month`, `label_reference_id`, then add `model` and `seed` for predictions. `community_id` alone is never a valid join key. Preserve legacy opaque reference strings even if their prefix looks like another cohort name. The corpus mapping and content hashes identify the actual cohort.

The package must contain evaluation features, operational labels/statuses, resolved sample keys, archived full LR/HGB predictions, supplemental no-D predictions, pre-2017 development samples, source manifests, freeze records, a manifest and SHA-256 checksums. It must exclude raw users, review-case evidence, the 31-case tracker answer key and all reviewer submissions. The answer key remains under coordinator control until both real submissions have been locked.

Thanh returns rule predictions and a protocol-hash acknowledgement. Trâm uses the same sealed keys for baseline comparisons. The new rule must not be described as validated before those results exist.

## Prepared input delivery

The protocol was committed at `579662613bf4c435c9de72e2a4a667df99f020e1` before the supplemental fits. The shared [input handoff](../handoffs/history-rule-recheck-20261130-v1/README.md) now contains a 3,072,101-byte ZIP, a manifest, external SHA-256 checksums and an independent verification record. Download the [ZIP](../handoffs/history-rule-recheck-20261130-v1/history-rule-recheck-20261130-v1.zip) and [checksums](../handoffs/history-rule-recheck-20261130-v1/SHA256SUMS.txt) together.

All 10,542 archived full LR/HGB predictions reproduced with zero prediction mismatches. The package contains 15,813 aligned prediction rows across three models, three seeds and 1,757 evaluation cases. Supplemental no-D fits use only archived development labels before January 2017. The conditional-rule execution and Thanh's protocol acknowledgement are still separate next actions, not claimed as completed by preparing these inputs.
