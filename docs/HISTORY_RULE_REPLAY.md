# Re-run the locked history rule

This command reproduces the existing history-conditional LR result from the
versioned closure ZIP. It does not tune or refit models. It reapplies the fixed
copy-by-gate rule, reruns the locked evaluation, and compares the resulting
predictions and tables with the checksummed exports.

## Inputs and locked settings

- Package: `handoffs/history-rule-closure-v1/history-rule-closure-v1.zip`
- Required package SHA-256: `e893fa62304129307770b09d7e6fdcdcbba61b4c4143e0ccbfb787d286fe70d5`
- Embedded frozen input SHA-256: `2fb669cad77f9e773db16c7340af3fc8f6f331fb0c5dcbfd07b8cc82557479dd`
- Cohorts: ApplyingToCollege and Hockey; seeds: 42, 43 and 44
- Locked evaluator runtime: Python 3.13.3, NumPy 2.3.3 and pandas 2.3.3. Install the pinned dependencies from `handoffs/history-rule-closure-v1/requirements.txt` in that runtime.

The rule selects the archived hierarchical LR prediction when
`context_history_missing=0`, and the archived no-dynamics LR prediction when it
is `1`. Missing or invalid gate values stop the run. The evaluation keeps the
six event classes and the locked paired-month bootstrap settings.

## One-command replay

From the repository root, choose a new output directory and run:

```powershell
python scripts/replay_history_rule_closure.py --output artifacts/acceptance/history-rule-closure-replay-new
```

The bundle path may be overridden with `--bundle`. The command verifies the
outer ZIP hash and complete member inventory before reading it. It writes only
to a new directory and stops rather than overwriting an existing output.

## Outputs and conclusion

- `rule/rule_predictions.csv`: regenerated per-case predictions; must match the
  locked export byte for byte.
- `results/`: seed, class, month, confusion, paired-bootstrap, decision and
  event-diagnostic tables; each is compared byte for byte with the locked
  result. The scientific failure is preserved.
- `replay.json`, `manifest.json` and `SHA256SUMS.txt`: replay status, bound
  hashes and output inventory.

The accepted decision rule requires the paired 95% interval's lower bound to
exceed zero and the dissolve false-alarm guard to pass in every seed. The
delivered result fails all four cohort/comparator decisions; retain
`hier_lr_dynamic`. A successful replay verifies the package computation, not
unseen-data performance or the historical time of the original producer run.
