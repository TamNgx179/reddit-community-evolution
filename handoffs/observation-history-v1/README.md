# Observation-history study handoff

`observation-history-v1.zip` contains the verified flat inputs, prior failed-rule evidence and complete results from the original model runtime. `runtime-sensitivity-1.7.2.zip` preserves the earlier run under a different scikit-learn version. It is a runtime sensitivity record, not a selected competing result.

Verify SHA256SUMS.txt before use. These are unblinded modelling inputs and must not be given to blind label assessors.

Use Python 3.13.3 in an isolated environment, install requirements-replay.txt, then install this repository with `python -m pip install --no-deps -e .`.

```powershell
python scripts/run_observation_history.py replay --bundle handoffs/observation-history-v1/observation-history-v1.zip --output artifacts/observation-replay-new --refit
```

Use a new output directory. The command checks archive checksums, protocol, source hashes, runtime and predictions. The completed verification used a separate base clone with an explicit feature-source overlay. A committed feature-clone certificate can only be produced after publishing the feature commit.

Read reports/OBSERVATION_HISTORY_STUDY.md and notebooks/core/09_observation_history_study.ipynb for the analysis. The notebook has saved tables and five charts. Full per-case, class/month and confusion tables are inside the primary ZIP. No raw corpus download is needed to replay this study.
