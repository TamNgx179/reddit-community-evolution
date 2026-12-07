# History-conditional LR: locked retrospective recheck

## Purpose and status

This experiment checks one fixed rule on **already observed cohorts**. It is not an untouched-cohort test. The rule uses full hierarchical LR when member-activity history is available and matched no-D hierarchical LR otherwise. Full LR and HGB remain the two comparators. No primary model is replaced by preparing this protocol.

For the one-command replay from the versioned result package, see [HISTORY_RULE_REPLAY.md](HISTORY_RULE_REPLAY.md). That guide reproduces the fixed copy rule and locked evaluation without fitting or tuning models.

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

## Prepared input delivery (historical preparation record)

The protocol was committed at `579662613bf4c435c9de72e2a4a667df99f020e1` before the supplemental fits. The shared [input handoff](../handoffs/history-rule-recheck-20261130-v1/README.md) now contains a 3,072,101-byte ZIP, a manifest, external SHA-256 checksums and an independent verification record. Download the [ZIP](../handoffs/history-rule-recheck-20261130-v1/history-rule-recheck-20261130-v1.zip) and [checksums](../handoffs/history-rule-recheck-20261130-v1/SHA256SUMS.txt) together.

All 10,542 archived full LR/HGB predictions reproduced with zero prediction mismatches. The package contains 15,813 aligned prediction rows across three models, three seeds and 1,757 evaluation cases. Supplemental no-D fits use only archived development labels before January 2017. At this preparation stage, rule execution was a separate next action. The completed coordinator execution and reproduction are now recorded in the current delivery state below.

## Coordinator input acceptance — 1 December 2026 (historical)

This dated section preserves the responsibilities and pre-execution state of the initial handoff. Current evaluation and clean-clone tasks are complete. Use the current delivery state below for task tracking.

The merged history-rule implementation and Trâm's expanded baseline tables were checked at main commit `b4006e0`. See the [acceptance record](../reports/tables/core-acceptance-20261201/acceptance.json), [three-model reconciliation](../reports/tables/core-acceptance-20261201/three_model_input_reconciliation.csv) and [evaluation replay comparison](../reports/tables/core-acceptance-20261201/evaluation_replay_comparison.csv).

- The recipient ZIP passed CRC and every internal SHA-256 check. All four baseline input checksum entries also matched.
- All 15,813 overlapping full LR, no-D LR and HGB prediction rows matched Trâm's expanded table on the full cohort/key/model/seed contract, true labels and predicted labels.
- The expanded table contains 36,897 rows for seven model IDs, three seeds and 1,757 cases. It represents five baselines, the primary LR and the no-D ablation, not seven distinct baseline methods. `B1_persistence` is the legacy code identifier for report baseline B2.
- Forty-two overall model/seed Macro-F1 values were recomputed using a standard-library confusion calculation independent of the producer and evaluator. The largest absolute difference was below 6e-17.
- Replaying the merged evaluator reproduced all six saved evaluation tables, including all 42 pairwise bootstrap rows, without numeric differences. These are reproducibility checks on existing predictions, not another independent cohort experiment.
- The real-input history counts matched both cohort locks, with no missing gates. Twenty-five targeted tests passed after extracting the supplied ZIP at the documented recipient path. The first test invocation had one missing-input error before that setup. No source or test was changed to obtain the pass.

### Exact recipient setup and responsibilities

From a clean checkout of main, create the project environment as described in RUNBOOK and extract the supplied ZIP into `artifacts/handoff/history-rule-recheck-20261130-v1`. Verify the ZIP and internal checksums before running any command. The folder name is singular `handoff` because the currently merged scripts and data-dependent acceptance test use that path.

```powershell
Expand-Archive -LiteralPath handoffs/history-rule-recheck-20261130-v1/history-rule-recheck-20261130-v1.zip -DestinationPath artifacts/handoff/history-rule-recheck-20261130-v1
python scripts/run_history_rule.py count --package artifacts/handoff/history-rule-recheck-20261130-v1 --output artifacts/acceptance/history-counts-new
python -m unittest tests.unit.test_history_rule tests.unit.test_cohort_baselines tests.unit.test_locked_evaluation -v
```

Thanh acknowledges the protocol hash before a real `apply` run. The coordinator has checked input integrity and tests but has not supplied an acknowledgement on Thanh's behalf or run the conditional rule on real predictions. Thanh retains the rule implementation task and must disclose any prior candidate-result exposure. Preserve the rule's `source_model` and `history_state` columns when returning results.

Trâm's seven-model predictions, fixed configurations, case table and saved evaluation are already on main under `reports/tables/history_rule_baselines_20261130`. Their full LR/no-D/HGB rows have now been reconciled with the shared ZIP. Use those same keys for the additional baselines and do not refit or tune from final performance.

Anh can use the already merged locked evaluator and these baseline outputs now. Once Thanh's rule table exists, join only the **new rule rows** to the seven-model table, without duplicating its three shared model rows. Check key and truth equality first. Evaluate each of the four locked cohort/comparator decisions separately, retaining failures. The six-class metric, per-seed dissolve false alarms and rare-class counts all remain required.

### Research claim boundary

This acceptance closes core input preparation, existing baseline integration and numerical replay. It does not establish that the history-conditional rule improves performance. The two cohorts were already observed when the rule was chosen. Research value comes from testing the mechanism on the fixed samples, recording all outcomes and relating them to the error analysis, not from relabelling this recheck as an untouched-cohort result.

## Locked coordinator evaluator and replay

`scripts/run_core_rule_acceptance.py` provides four prediction-only commands: `freeze`, `evaluate`, `package` and `replay`. It never fits a model or generates the producer's predictions. The new coordinator module checks the original archive, protocol, exact frozen keys, labels, references, months, three seeds and all six probabilities before calling the existing locked metric engine. Combined submissions may contain the three original source models, but only the audited new rule rows are appended to the frozen sources. Unknown models, duplicate rows or undeclared columns stop the run.

The evaluator checks all four cohort/comparator contrasts separately. A contrast passes only when its paired 95% interval has a lower bound strictly above zero and its dissolve false-alarm count does not increase in **any** seed. Here the locked error is a true dissolve predicted as another event. Grow/merge predicted as dissolve is recorded separately. Winning against LR alone cannot establish a win against HGB. All four contrasts must pass for overall acceptance.

The lock records source hashes and the actual Python, NumPy and pandas versions. Source hashes normalize CRLF to LF and make no other transformation. Data, protocol and archive hashes use the original bytes. Source or runtime drift stops evaluation. The currently checked environment is Python 3.13.3 with NumPy 2.3.3 and pandas 2.3.3. An exact replay must use the versions recorded in its own lock. This version check protects the month-bootstrap stream rather than treating a seed alone as sufficient reproducibility evidence.

### Freeze and execute

Install the project into a dedicated environment, then freeze the evaluator before receiving the new rule output. Use a new destination for each lock and result. The supplied preparation lock under `reports/tables/core-acceptance-20261201/evaluator_lock.json` records a local software freeze. Its base commit identifies the surveyed source and is not a claim that the newly added evaluator was committed at that base.

```powershell
python -m pip install -e . --no-deps
python -m pip install numpy==2.3.3 pandas==2.3.3
python scripts/run_core_rule_acceptance.py freeze --archive handoffs/history-rule-recheck-20261130-v1/history-rule-recheck-20261130-v1.zip --output artifacts/acceptance/evaluator-lock-new.json
Get-FileHash artifacts/acceptance/evaluator-lock-new.json -Algorithm SHA256
```

The producer returns `rule_predictions.csv` or `predictions_with_rule.csv`, preserving `source_model`, `history_state`, probabilities and full keys, plus the existing producer CLI's `rule_run.json`. The record must bind the original protocol acknowledgement, rule ID, input prediction hash and row count. An acknowledgement in a producer file is retained as a supplied record, not fabricated by the coordinator. The current producer record does not establish execution chronology, so the deviation log states that boundary explicitly.

Replace `LOCK_HASH` with the SHA-256 of the exact lock used. Paths below assume the submitted producer output was placed in `artifacts/submissions/history-rule`.

```powershell
python scripts/run_core_rule_acceptance.py evaluate --archive handoffs/history-rule-recheck-20261130-v1/history-rule-recheck-20261130-v1.zip --lock artifacts/acceptance/evaluator-lock-new.json --lock-sha256 LOCK_HASH --submission artifacts/submissions/history-rule/rule_predictions.csv --producer-record artifacts/submissions/history-rule/rule_run.json --output artifacts/acceptance/rule-results-new
python scripts/run_core_rule_acceptance.py package --archive handoffs/history-rule-recheck-20261130-v1/history-rule-recheck-20261130-v1.zip --lock artifacts/acceptance/evaluator-lock-new.json --submission artifacts/submissions/history-rule/rule_predictions.csv --producer-record artifacts/submissions/history-rule/rule_run.json --results artifacts/acceptance/rule-results-new --output artifacts/acceptance/rule-evidence-new.zip
Get-FileHash artifacts/acceptance/rule-evidence-new.zip -Algorithm SHA256
```

### Outputs and clean-clone verification

The result directory contains six metric tables from the existing engine, `decisions.csv`, `event_diagnostics.csv`, the aligned `predictions.csv`, `summary.json`, `deviations.json`, `run_log.json`, the evaluator lock, a manifest and SHA-256 checksums. Each cohort keeps seed-level Macro-F1, class/month metrics, confusion matrices and the two correctly oriented rule-minus-comparator intervals. A failed acceptance is a completed scientific result and is packaged with the same evidence as a pass. Keep full hierarchical LR as the current method unless every original acceptance condition passes.

The package includes only explicit modelling inputs and outputs. It excludes reviewer forms, identity mappings and tracker answer keys. ZIP members are inspected and checksummed before use. Paths are never extracted directly from arbitrary archive names. Existing destinations are never overwritten.

After committing the evaluator, create a separate Git clone at that exact delivery commit, install its package and locked runtime, and run:

```powershell
python -m unittest tests.unit.test_core_rule_acceptance tests.integration.test_core_rule_replay -v
python scripts/run_core_rule_acceptance.py replay --bundle PATH_TO_RULE_EVIDENCE_ZIP --output artifacts/acceptance/clean-clone-replay-new
git rev-parse HEAD
git status --short
```

Retain the clone commit, clean tracked-source status, command output and exit codes beside `replay.json`. Replay verifies the bundled checksums, validates inputs again and compares every numeric metric table, decision, event diagnostic and summary. A synthetic source-snapshot rehearsal proves software behavior only. It is not a real-cohort result or a committed clean-clone certificate.

### Current delivery state

The original 1,757-case frozen inputs pass coordinator preflight. The coordinator subsequently executed the fixed rule on the real inputs. All four cohort/comparator acceptance decisions failed, so full hierarchical LR remains the current method. No baseline result was substituted for a rule score. A separate bounded investigation of missingness interactions and historical training support is documented in `reports/OBSERVATION_HISTORY_STUDY.md`. Its portable inputs, model locks and results are in `handoffs/observation-history-v1/`. The original frozen protocol and failed-rule evidence are preserved.

Both coordinator delivery tasks are complete. A fresh clone at main commit `85c6ecd7c78f14cb84c84c5d020c4674265b810d` passed 38 existing targeted tests in the original metric runtime and reproduced all nine result groups from the original bundle. A new ordered freeze/apply/evaluate/package/replay run also passed all nine groups and produced the same eight invariant numeric tables as the original run.

The [complete delivery package](../handoffs/history-rule-closure-v1/README.md) includes both bundles, protocol and frozen inputs, rule predictions, all metric/CI/error tables, deviations, command logs, Git/runtime provenance and SHA-256 inventories. The [current status](../reports/tables/history-rule-closure-v1/current_status.json) supersedes the preserved pre-execution `core-acceptance-20261201/week7_week8_status.json` for tracking. There is no outstanding producer input needed for these two coordinator tasks. The failed scientific verdict remains unchanged.

The new command receipt establishes locally recorded coordinator order, not Thanh's historical execution or an unseen-data test. Original producer chronology is not independently attested by the original record and is retained as a documented evidence boundary. The committed evaluator source and the new provenance verifier have separate hashes.
