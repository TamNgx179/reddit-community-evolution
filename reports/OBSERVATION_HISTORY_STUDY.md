# Observation-aware history and training-support study

## Problem and questions

The task predicts one of six structural community-evolution events in the next month from observations available at the current cutoff. The labels remain tracker-derived stable, grow, shrink, merge, split and dissolve. They describe the observed graph and are not verified social outcomes.

A previous fixed rule discarded dynamic features whenever context_history_missing was set. That flag concerns current/previous activity availability and does not imply that all historical evidence is absent. Among 571 flagged evaluation cases, 302 still have nonzero returning-member history and all 571 have nonzero growth fields. We test whether retaining that information with explicit missingness interactions helps, and whether limited training support explains the errors better than representation alone.

## Data and fixed controls

College admissions has 564 local training rows and 843 evaluation cases. Hockey has 674 training rows and 914 evaluation cases. Evaluation label months are January 2017 through September 2018. The verified historical source contributes 4,179 rows strictly before January 2017. It has 35 grow, 181 merge, 75 split and nine stable rows. Local college training has no split examples, eight grow and two merge examples. Hockey has ten split, 15 grow and four merge examples.

Source and target graph construction, feature fields, tracker thresholds and reference IDs were checked before augmentation. Source corpora are disjoint by name, not certified user-disjoint. Entropy normalization uses the declared corpus count, which differs between source and target. No graph, tracker label, previous experiment or teammate model implementation was changed.

The pinned full-study source itself contains 15 political subreddits. It is therefore cross-domain augmentation. Separate political/ideological cohort studies were not added. Early planning prose saying political rows were excluded was ambiguous and does not describe this pinned source. The received source and actual corpus inventory are preserved in input_audit.json. Any transfer effect belongs to this specific source mixture and is not proof of generic sample-size benefit.

## Methods and evaluation

The 37 original fields are retained. Exactly four additional fields multiply context_history_missing by returning-member fraction, past-active-month fraction, record growth and reply growth. The study crosses local/augmented training with fixed LR37, LR41 and HGB37. Local LR28, local LR31 and augmented HGB41 are mechanism controls. These nine study cells do not replace the project's five headline baseline roles.

The existing two-head estimator is reused with fixed settings. Six development origins from July through December 2016 use only training labels preceding each origin, including historical-source labels. The study runs 378 configuration fits across two cohorts and seeds 42, 43 and 44. No parameter search is performed. Development selection requires strict improvement over equally trained LR/HGB with grow/merge and dissolve error guards. Failure retains same-data LR37. Final predictions and model fingerprints are sealed before joining evaluation truth.

Evaluation uses the unchanged six-class Macro-F1 and paired month-block bootstrap with 2,000 draws, three-month non-circular blocks and RNG seed 2026. Seeds with identical predictions are retained as reproducibility checks, not independent samples. These windows were already exposed in earlier work. Results are retrospective and cannot certify performance on an untouched cohort.

## Results

| Study cell | College admissions | Hockey |
|---|---:|---:|
| local_lr28 | 0.2041 | 0.3319 |
| local_lr31 | 0.2124 | 0.3255 |
| local_lr37 | 0.2508 | 0.3584 |
| local_hgb37 | 0.2413 | 0.3478 |
| local_lr41 | 0.2320 | 0.3509 |
| augmented_lr37 | 0.2320 | 0.3272 |
| augmented_hgb37 | 0.2443 | 0.3667 |
| augmented_hgb41 | 0.2259 | 0.3669 |
| augmented_lr41 | 0.2253 | 0.3619 |

The table averages seed-level Macro-F1. Detailed class/month errors, confusion tables and paired intervals are in the portable archive and notebook.

On college admissions, local LR37 remains strongest among the nine cells at 0.2508. Adding four interactions reduces its score to 0.2320. On hockey, augmented LR41 reaches 0.3619 versus 0.3272 for augmented LR37, a difference of +0.0347 with interval [0.0048, 0.0726]. However, augmented HGB37 reaches 0.3667 and matched HGB41 reaches 0.3669. This favorable LR contrast therefore does not establish superiority over the strongest equally trained baseline.

Retaining only observation flags alongside static fields does not recover the full-history result. LR31 scores 0.2124 on college and 0.3255 on hockey, below LR37 on both. Augmentation lowers LR37 on both targets while improving HGB37 slightly on college and more on hockey. These are effects of the specific transferred source mixture, not a controlled proof that more examples alone help. Class charts show gains and losses across rare events and dissolve, which explains why a single overall increase is insufficient for promotion.

| Cohort | Training regime | Development choice | Reason |
|---|---|---|---|
| college-admissions-001 | local | local_lr37 | candidate_rejected |
| college-admissions-001 | augmented | augmented_lr37 | candidate_rejected |
| hockey-community-001 | local | local_lr37 | candidate_rejected |
| hockey-community-001 | augmented | augmented_lr37 | candidate_rejected |

All four development selections reject LR41. The primary method is therefore retained. A favorable retrospective contrast in one cohort does not override those decisions. Neither the interactions nor augmentation establish consistent superiority over the strongest matched baseline.

![Overall scores](tables/observation-history-v1/figures/02_overall_macro_f1.png)

Figure 1. Fixed study cells on both cohorts. Source: verified study outputs.

![Paired intervals](tables/observation-history-v1/figures/03_paired_intervals.png)

Figure 2. Paired differences with month-block intervals. Source: verified study outputs.

## Reproducibility and interpretation

The reference runtime is scikit-learn 1.9.1, NumPy 2.5.4 and pandas 3.0.6. An initial isolated environment used scikit-learn 1.7.2, which reproduced LR but changed some HGB predictions. Both runs are preserved. Reference runtime was selected because it exactly reproduces archived model predictions, not because it produces higher scores. A recorded declaration preceded the repeat run and acknowledges earlier score exposure.

The reference run reproduces every frozen LR37, HGB37 and LR28 label and probability on both cohorts. Independent counting reproduces all 54 cohort/model/seed Macro-F1 values within floating-point precision. All 378 fit records satisfy temporal cutoffs and equal training-key controls. A separate source-snapshot clone refits every declared cell and reproduces all saved metric tables and probabilities. This is a source-overlay verification, not yet a committed feature-clone certificate.

The new evidence supports keeping the existing method and preserving observed dynamic information. It does not justify claiming that missingness interactions or transferred historical rows solve rare-event prediction. The bounded controls distinguish representation effects from training-support effects without changing the task or selecting from final scores.

## Reproduction

See handoffs/observation-history-v1/README.md for the pinned runtime, portable numeric inputs, checksums and full-refit command. The executed notebook contains five charts, class/month diagnostics and actual selection results. The prior failed rule remains in the input archive as a negative result.

## References

[1] M. Le Morvan et al., “Linear predictor on linearly-generated data with missing values: non-consistency and solutions,” AISTATS, 2020. https://proceedings.mlr.press/v108/morvan20a.html

[2] G. C. Cawley and N. L. C. Talbot, “On over-fitting in model selection and subsequent selection bias in performance evaluation,” JMLR, 2010. https://www.jmlr.org/beta/papers/v11/cawley10a.html

[3] E. Han, C. Huang and K. Wang, “Model Assessment and Selection under Temporal Distribution Shift,” ICML, PMLR 235, pp. 17374–17392, 2024. https://proceedings.mlr.press/v235/han24b.html

[4] S. Saganowski et al., “Predicting community evolution in social networks,” 2015. https://arxiv.org/abs/1505.01709
