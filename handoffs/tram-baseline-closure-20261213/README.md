# Tram Week 8 Baseline Closure Bundle (2026-12-13)

This package provides a verified clean-clone replay and manifest-bound archive of Tram's baseline cohort deliverables (`college-admissions-001` and `hockey-community-001`, 1,757 cases, 7 models, seeds 42/43/44, 36,897 prediction rows).

## Contents
- `tram_baseline_closure_20261213.zip`: Self-contained archive containing `cohort_cases.csv`, `locked_configuration.json`, `predictions_cohort_baselines.csv`, `sample_key_alignment_audit.log`, `manifest.json`, and `SHA256SUMS.txt`.
- `manifest.json`: Machine-readable inventory, runtime metadata, Week 6 hash reconciliation (`all_week6_hashes_matched: true`), and file hashes.
- `baseline_replay.log`: Full execution log of the locked-configuration baseline replay and SHA-256 verification.
- `SHA256SUMS.txt`: Outer SHA-256 checksums.

## One-command replay & verification
```powershell
python scripts/package_tram_baseline_closure.py
python -m unittest tests/unit/test_cohort_baselines.py tests/unit/test_tram_baseline_closure.py -v
```
