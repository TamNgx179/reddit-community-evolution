# Transfer-budget study handoff

This package contains sealed inputs, original model anchors, five new fixed study cells, per-head loss/scaler audits, predictions and metric tables. It is unblinded modelling data and must not be given to blind label assessors. Verify SHA256SUMS.txt before use.

Use Python 3.13.3, install requirements-replay.txt in an isolated environment, then install this repository using `python -m pip install --no-deps -e .`.

```powershell
python scripts/run_transfer_budget.py replay --bundle handoffs/transfer-budget-v1/transfer-budget-v1.zip --output artifacts/transfer-replay-new --refit
```

Use a new output directory. Omit --refit for metric-only replay. The full replay checks source/runtime/input locks, repeats eight original-anchor preflight fits and all 210 declared new fits, and compares predictions, probabilities, selection, decisions and six metric tables.

The verified prepublication replay used a separate base clone with an explicit feature overlay. It is not a clean clone certificate for an uncommitted feature. See reports/TRANSFER_BUDGET_STUDY.md and notebooks/core/10_transfer_budget_study.ipynb. The notebook already displays five figures and can run directly from this archive without private local artifact paths. Analysis uses matplotlib 3.10.7, nbclient 0.11.0 and nbformat 5.11.1. It does not refit models.

Previous history-rule and observation-history evidence is preserved in its original versioned handoffs. This study does not replace the current primary model automatically.
