# Reply-edge observation stress study

For the original January–September 2018 final window, we held the source graph, community membership, model inputs and predictions fixed. We removed 15% and 30% of unique undirected reply pairs from the destination graph using three nested mask permutations (42, 43 and 44). Retained pairs kept their original weights. We reran weighted Leiden and the unchanged GED tracker for each masked graph. A second condition retained the original destination assignments for users still observed after masking and reran GED, so the results can be compared with and without reassignment by Leiden.

The zero-mask check requires exact equality of community membership sets, source keys, label, eligibility, reason and source size. All six classes contribute to Macro-F1. `common_resolved` holds the evaluation population constant across all masked conditions and the clean condition. `condition_eligible` uses each condition's intersection with the original prediction inventory. Newly resolved cases enter coverage counts because frozen predictions are unavailable for them. The six repeated masks measure sensitivity to random deletion on this historical cohort. They provide neither a confidence interval for population effects nor an estimate of naturally missing replies.

The 12 diagnostic cases form a separate blinded worksheet. Both files were prepared with empty annotation fields. The public figure uses a different focal community. Case mappings, reviewer evidence and account aliases are kept outside this directory.

## Reproduce

Use the sealed original `artifacts/temporal/activity-study-001/stages` data, Python with the project installed and the graph, research and notebook dependencies. Keep the output directory and private token file outside the source stages. Generate a private file with at least 32 random bytes before running the study. Byte-for-byte replay of the reviewer archives requires the original private token file. A new key keeps the selected cases and creates new aliases.

```powershell
python scripts/run_observation_stress_study.py --stages 'C:\path\to\activity-study-001\stages' --token-key-file 'C:\path\to\private\token-key.bin' --output 'C:\path\to\new-output' --workers 3
```

`graph/graph_stress.json` records the verified monthly inputs and graph conditions. `metrics/coverage.csv`, `metrics/scores.csv`, `metrics/class_scores.csv`, `metrics/comparisons.csv` and `metrics/label_transitions.csv` back the aggregate results. `metrics/complete.json` seals these tables and their provenance. The published copy is `metrics_manifest.json`. Each rerun uses a fresh output directory. Share only the assigned reviewer archive with each reviewer. Keep `review/coordinator/` private until both annotations are received and sealed.

## Results

The original window contained 1,832 observable source community-month cases, of which 1,269 (69.3%) received a six-class tracker label. Scoring the original eligible set reproduced Macro-F1 of 0.4117 for two-stage LR, 0.3321 for matched flat LR and 0.3880 for dynamic HGB. The same 1,213 cases were eligible in all 13 replay conditions. The table reports that fixed population for every score. Scores are means over the configured model seeds and, for nonzero masks, the three mask seeds. Counts are shown as ranges over mask seeds. Label changes include movements into and out of `unresolved`.

| Destination condition | Resolved out of 1,832 | Tracker outcomes changed | Two-stage LR | Matched flat LR | Dynamic HGB |
| --- | ---: | ---: | ---: | ---: | ---: |
| No edges removed | 1,269 | 0 | 0.4235 | 0.3115 | 0.3597 |
| 15% removed, fixed assignments | 1,291–1,301 | 39–48 | 0.4292 | 0.3154 | 0.3616 |
| 15% removed, Leiden rerun | 1,294–1,304 | 59–65 | 0.4189 | 0.3090 | 0.3627 |
| 30% removed, fixed assignments | 1,326–1,330 | 97–103 | 0.4299 | 0.3173 | 0.3866 |
| 30% removed, Leiden rerun | 1,329–1,342 | 127–132 | 0.4252 | 0.3120 | 0.3951 |

Rerunning Leiden yielded more label movement than keeping destination assignments on the same masked graphs. At 30% removal, 65–69 previously unresolved cases per mask changed to `dissolve` with fixed assignments and 68–70 with reclustering. The tracker produced more eligible cases even as information was removed, which makes the resolution rate alone an unreliable measure of label quality. Two-stage LR led matched flat LR in all masks. Its mean lead over dynamic HGB decreased from 0.0638 at zero mask to 0.0301 after 30% removal and reclustering, with differences from −0.0033 to +0.0528 across mask seeds.

The common evaluation set retained 1,150 of the 1,167 original `dissolve` cases, 7 of 19 `grow`, 12 of 25 `shrink` and 9 of 15 `merge`. The two-stage LR lead over dynamic HGB before masking was +0.0237 for the 1,269 original eligible cases and +0.0638 for these 1,213 common cases. In the separate condition-eligible comparison at 30% removal with reclustering, the paired margins for the three mask seeds were +0.0449 to +0.0476, +0.0261 to −0.0079 and +0.0309 to +0.0126. The direction of change therefore depends on the mask and the evaluation set.

The January 2018 rerun reproduced 2,808 paired rows and 19 per-month CSVs byte for byte, including the zero-mask partition. Aggregates, provenance, the figure and the two blank worksheets also reproduced byte for byte on independent reruns. The per-month replay checks are recorded in `january_reproducibility.json`.
