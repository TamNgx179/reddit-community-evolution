# Cross-cohort forecast evidence

This retrospective comparison uses the original, political, ideological, admissions and hockey cohorts. Each cohort's original training cutoff, final keys, tracker truth and feature set are preserved. Hierarchical LR is refit as a verification step and its class predictions must match the frozen predictions. The matched flat LR uses the same features and LR configuration. The dynamic HGB predictions come from the verified frozen evaluation.

Run from an installed checkout with the existing forecast dependencies and the original local artifact tree:

```shell
python scripts/replay_cross_cohort_architecture.py --artifacts <artifact-root> --input-manifest reports/tables/report-evidence-closure/manifest.json --output <output-directory>
```

The script verifies sample and prediction hashes, checks development rows against the verified chronological prefix and requires complete paired keys, labels and community sizes. It checks Macro-F1 against scikit-learn and uses 2,000 paired moving-block draws with three-month blocks and seed 2026. Fits use model seeds 42, 43 and 44. The aggregate [CSV](comparisons.csv) and [manifest](manifest.json) contain no individual predictions. The [event table](by_class.csv) shows support once per event and the mean precision, recall and F1 over seeds. The [monthly table](by_month.csv) reports fixed-six-class Macro-F1 on the original monthly evaluation cases. An event absent in a cohort has zero support. Intervals are descriptive and unadjusted.

The matched contrast favors hierarchical LR by its point estimate in all five cohorts, with intervals above zero in three. For dynamic HGB, the five intervals contain zero. To confirm the latter contrast, register an unseen evaluation window before inspecting its outcomes, freeze the two current model definitions and label rules, and set the minimum event support and window length prospectively. Use fixed-six-class Macro-F1 and report the paired interval, event supports and coverage on the new window. Keep an inconclusive result if the support or uncertainty is inadequate.
