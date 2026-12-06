# Completed history-rule acceptance

This handoff closes the coordinator's locked evaluation and committed-clone replay tasks. The fixed history-conditional rule was executed on the original 1,757 cases, with three seed records per case. Its four acceptance comparisons failed. Keep full hierarchical LR as the current method. Completion of the engineering checks does not promote the rule.

Download [the complete ZIP](history-rule-closure-v1.zip) and [SHA-256 checksums](SHA256SUMS.txt). The ZIP is about 15.7 MiB and contains 69 verified members. No separate local artifact transfer is required. Current machine-readable state is [current_status.json](../../reports/tables/history-rule-closure-v1/current_status.json).

## What is included

| Path inside the ZIP | Purpose |
|---|---|
| `original-evidence.zip` | Original complete result bundle, unchanged |
| `frozen-inputs.zip` | Original protocol, modelling features, labels/statuses, keys and source predictions |
| `original-replay/` | Real replay of the original bundle from committed source |
| `new/evaluator_lock.json` | Coordinator lock created before the new rule export |
| `new/rule/` | Fixed-rule predictions, combined source/rule predictions and input acknowledgement |
| `new/results/` | Seed, class, month and confusion tables, paired intervals, decisions, event diagnostics, deviations and manifests |
| `new/rule-evidence.zip` and `new/replay/` | New self-contained result bundle and its exact replay |
| `environment.json`, `ledger.json`, `logs/`, `verification.json` | Installed module location, actual Git state, eight ordered commands, exits and bound output hashes |
| `requirements.txt`, `manifest.json`, `SHA256SUMS.txt` | Exact evaluator dependencies and integrity inventory |

The archive excludes reviewer forms, tracker answer keys, raw user identity data, source checkout, virtual environments and agent infrastructure. Numeric inputs retain the original opaque community/reference keys needed for matching.

## Result

Macro-F1 uses the same six classes and frozen samples. The interval is for rule minus comparator, using 2,000 paired moving-block draws of three consecutive label months, bootstrap seed 2026. Acceptance is evaluated separately for each cohort and comparator. It requires a lower interval bound above zero and no increase in true dissolve cases predicted as another event in any seed.

| Cohort | Comparator | Mean seed delta | 95% interval | Dissolve guard, every seed | Decision |
|---|---|---:|---|---|---|
| ApplyingToCollege, 843 cases | Full hierarchical LR | -0.003609 | [-0.008779, 0.014416] | Pass | Fail |
| ApplyingToCollege, 843 cases | Hierarchical HGB | +0.005930 | [-0.029951, 0.061209] | Fail | Fail |
| Hockey, 914 cases | Full hierarchical LR | -0.000424 | [-0.009588, 0.012381] | Fail | Fail |
| Hockey, 914 cases | Hierarchical HGB | +0.010179 | [-0.026373, 0.050926] | Fail | Fail |

All seeds 42/43/44 have identical predictions in these frozen inputs. They are three seed records, not three independent datasets or independent replications. The 5,271 rule rows represent 1,757 unique cases. `event_diagnostics.csv` keeps grow/merge correct counts and grow/merge predicted as dissolve separately from the acceptance guard.

## Reproduce from committed source

The actual clean-clone run used commit `85c6ecd7c78f14cb84c84c5d020c4674265b810d`, Python 3.13.3, NumPy 2.3.3 and pandas 2.3.3. All five scientific source hashes match that committed tree. Thirty-eight existing targeted tests passed in the clone. Both the original and new bundles matched all nine replay groups. Eight invariant CSV tables also matched byte for byte between the original and new runs.

Start in a separate checkout at that exact commit. Extract this ZIP into a new `artifacts/acceptance/closure-received` folder after checking its external hash. Install `requirements.txt` into a Python 3.13.3 virtual environment and install this checkout with `python -m pip install --no-deps --no-build-isolation -e .`. Do not reuse a newer NumPy/pandas environment. The evaluator intentionally rejects version drift.

```powershell
Get-FileHash handoffs/history-rule-closure-v1/history-rule-closure-v1.zip -Algorithm SHA256
Expand-Archive -LiteralPath handoffs/history-rule-closure-v1/history-rule-closure-v1.zip -DestinationPath artifacts/acceptance/closure-received
Expand-Archive -LiteralPath artifacts/acceptance/closure-received/frozen-inputs.zip -DestinationPath artifacts/handoff/history-rule-recheck-20261130-v1
python -m unittest tests.unit.test_core_rule_acceptance tests.integration.test_core_rule_replay tests.unit.test_history_rule tests.unit.test_cohort_baselines tests.unit.test_locked_evaluation -v
python scripts/run_core_rule_acceptance.py replay --bundle artifacts/acceptance/closure-received/original-evidence.zip --output artifacts/acceptance/closure-original-replay-new
python scripts/run_core_rule_acceptance.py replay --bundle artifacts/acceptance/closure-received/new/rule-evidence.zip --output artifacts/acceptance/closure-new-replay-new
git rev-parse HEAD
git status --short
```

Always use new output directories. `replay` validates the complete inner archive inventory and hashes before scoring. For a new coordinator run, use the existing `freeze`, `apply`, `evaluate`, `package` and `replay` commands in [the protocol](../../docs/HISTORY_RULE_PROTOCOL.md). Keep their order, arguments, exits and hashes. The supplied ledger records the actual run paths as provenance, so its old absolute command paths are not commands to paste on another computer.

`scripts/verify_history_rule_delivery.py` belongs to the closure delivery, rather than to the older verified scientific-source commit. It checks a live clone and its captured ledger. Its own hash is recorded separately in `verification.json`, so it is not misrepresented as part of the earlier committed evaluator. The new verifier's 14 tests cover dirty/wrong Git state, command/log/output drift, runtime/import/lock mismatch, incomplete replay, numeric drift and overwrite refusal.

## Interpretation and chronology

The two cohorts had already been observed when the rule was proposed. This is a retrospective mechanism check and a prediction-only reproduction, with no graph/model refit or unseen-cohort claim. The original producer record binds the input acknowledgement but has no signed execution timestamp. That historical timing limitation is closed and documented, not a pending request for another person. The new coordinator ledger proves the locally recorded lock/export/evaluation order of this run. It does not establish historical authorship or retrospective preregistration.

Original result bytes and the old dated status snapshot remain unchanged. The old snapshot describes a pre-execution state and is superseded for current task tracking by `current_status.json`. The rule's failed acceptance must not be replaced with later observation-history or transfer-study results.
