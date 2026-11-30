# Shared history-rule inputs for Thanh and Tram

Protocol commit: `579662613bf4c435c9de72e2a4a667df99f020e1`.
Protocol SHA-256: `d951a789bd3e510f1b87968b1d9a852d4e51b2276c9272c5a4f42a2f23d39611`.

This is one identical modelling input package for both recipients. It is unblinded numeric modelling data and must NOT be sent to blind reviewers before both forms are locked. No reviewer case files, tracker answer key, user identities, raw text or raw interaction edge lists are included.

## What is delivered

- `protocol.json` is the authoritative already-observed-cohort recheck lock. Read `PROTOCOL.md` first.
- Each cohort has `features.csv`, `samples.csv`, `sample_keys.csv`, `labels_status.csv`, `development_samples.csv` and `predictions.csv`.
- `predictions_archived_lr_hgb.csv` preserves the archived full LR/HGB tables. `predictions_supplemental_no_D.csv` was generated after the lock using fixed pre-2017 fitting, not presented as an older frozen result.
- `predictions_all_cohorts.csv` combines three models, three seeds and both cohorts, with `cohort`, `window` and `prediction_origin` fields. No conditional-rule predictions are included.
- `source_manifests/` and `source_bindings.json` trace the original evidence. References to source files not shipped here are archival provenance, not an assertion that raw data is included.
- `manifest.json`, `SHA256SUMS.txt`, `preparation_audit.json` and `supplemental_fit_log.json` record the delivered bytes and fits.

## Receiving and verifying

Before extracting, compare the ZIP hash with the adjacent `SHA256SUMS.txt` in the repository handoff directory. After extraction, verify every line of the internal checksum file from the extracted root. For example, in PowerShell:

```powershell
$packageRoot = (Get-Location).Path
Get-Content SHA256SUMS.txt | ForEach-Object {
    $expected, $relative = $_ -split '  ', 2
    $actual = (Get-FileHash -LiteralPath (Join-Path $packageRoot $relative) -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($actual -ne $expected) { throw "Checksum mismatch: $relative" }
}
```

There are 843 college cases and 914 hockey cases over January 2017–September 2018. The combined prediction table has 15813 rows, not that many independent samples. Within a cohort, use all five protocol key fields and `seed` to align models. Prefixes such as `prospective-ideological-v1` in opaque reference IDs are legacy run identifiers. Never infer the corpus from that prefix or rename IDs. Corpus identities are pinned by source protocol and hashes.

## Next actions

Thanh acknowledges the protocol SHA-256, checks `context_history_missing` semantics and then implements exactly the copy-by-gate rule. Stop on malformed, duplicated or mismatched inputs. Do not tune the rule from results. Export its six probabilities and predictions using the same keys and seeds. Keep both cohorts separate in every comparison.

Tram uses these same feature rows and evaluation keys when running any additional baselines. This package supplies the three required model inputs, not the B1-B5 model fitting work. No raw dataset is needed to recompute metrics or the copy-by-gate rule from these tables.

Anh can evaluate the existing three models without fitting by running the already merged evaluator from the repository root:

```powershell
python scripts/run_locked_evaluation.py --predictions <extracted-package>/predictions_all_cohorts.csv --output artifacts/history-rule-baseline-check
```

After Thanh adds the rule predictions, run the same evaluator on the combined table in a NEW output directory. Orient each paired difference as rule minus comparator. Evaluate dissolve false alarms separately for every seed. Require all four cohort/comparator contrasts to satisfy the protocol before reporting an overall pass. No rule acceptance result has been generated in this handoff.
