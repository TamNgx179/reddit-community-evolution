# Source-domain influence in community evolution forecasting

## Question and motivation

The task predicts the next month's stable, grow, shrink, merge, split or dissolve event from an observed reply-community snapshot and its past activity. Graph construction, tracker-derived structural labels, the 37 original features and reference/sample keys are unchanged. These labels are not independently verified social outcomes.

The preceding controlled study found that additional historical data could hurt LR while helping HGB. A read-only development audit found that source rows account for 181 of 183 college merge examples and 181 of 185 hockey merge examples. Ordinary balanced event weights do not balance domains within an event. On college development dissolve cases, local LR alone is correct on 40 cases and pooled LR alone on ten. These observations motivate testing source influence rather than adding a larger architecture. They do not establish the cause of population error.

## Data and protocol

The pinned source contributes 4,179 pre-2017 training rows from 15 political subreddits. College admissions has 564 local training rows and 843 evaluation cases, while hockey has 674 training rows and 914 evaluation cases. Evaluation label months span January 2017 to September 2018. Target corpora have two subreddits each. Corpus names are distinct, but user independence is not established. Domain and entropy-normalization differences remain explicit transfer conditions.

Every July-December 2016 development fold filters all training sources by label month before fitting either the scaler or classifier. No final-period feature distribution or label enters the weighting or method choice. The run uses seeds 42, 43 and 44, fixed LR/HGB settings, and the original five headline baselines as additional archived comparisons. Identical seeds do not count as independent samples.

## Fixed method and ablations

For each gate or conditional head, N is its target training count, K its observed pooled class count, n_y its pooled class size, n_dy its domain/class size and D_y the number of domains containing class y. The pooled-budget control assigns N/(K*n_y). Domain-budget models assign N/(K*D_y*n_dy). Both have total loss mass N. When both domains contain an event, each contributes half its class mass. A source-only class remains source-only and does not become evidence of local support.

The five new cells separate pooled loss normalization, domain balance, weighted LR scaling and matched HGB weighting. Automatic class weights are disabled because the supplied sample weights already include class balancing. LR's C and HGB settings remain fixed. Changing total loss mass changes effective regularization, so pooled-budget LR and HGB controls are necessary. The loss-only and weighted-scaler LR cells use identical loss weights to isolate normalization. This is established source weighting applied to this task, not a claim of a new general domain-adaptation algorithm.

Eight preflight fits exactly verify the four original anchors on both cohorts at seed 42. The declared study then runs 210 new configurations. The sole candidate is domain_budget_scaled_lr. Development eligibility requires strict superiority over every declared anchor/matched comparator, with no loss of grow/merge correct cases or increase in dissolve errors against the current LR and matched HGB. Ties, unsupported comparisons and failed guards retain local LR37. Other ablations cannot become replacement candidates after their results are seen.

## Results

| Model/control | College admissions | Hockey |
|---|---:|---:|
| local_lr37 | 0.2508 | 0.3584 |
| local_hgb37 | 0.2413 | 0.3478 |
| augmented_lr37 | 0.2320 | 0.3272 |
| augmented_hgb37 | 0.2443 | 0.3667 |
| pooled_budget_lr | 0.2437 | 0.3144 |
| domain_budget_lr | 0.2486 | 0.3684 |
| domain_budget_scaled_lr | 0.2486 | 0.3591 |
| pooled_budget_hgb | 0.2511 | 0.3692 |
| domain_budget_hgb | 0.2591 | 0.3894 |

Scores average seed-level six-class Macro-F1. Full five-baseline tables, class/month scores, confusion matrices and probabilities are in the portable archive.

The paired_error_diagnostics.csv table separately counts candidate-only and HGB-only correct decisions for each class, month and seed. It distinguishes grow/merge predicted as dissolve from true dissolve predicted as another event. All counts are joined on the original case/reference keys and reconciled to the evaluated support.

| Cohort | Candidate alone correct | Matched HGB alone correct | Candidate spurious events on true dissolve | HGB spurious events on true dissolve |
|---|---:|---:|---:|---:|
| college-admissions-001 | 61 | 97 | 164 | 125 |
| hockey-community-001 | 46 | 68 | 89 | 67 |


The error table uses seed 42, with all seed-level records preserved separately. In these predictions the matched HGB corrects more unique cases and makes fewer spurious non-dissolve decisions on true dissolve communities. This directly explains an observed error tradeoff, without claiming that it establishes a universal causal mechanism.

| Cohort | Development-selected model | Reason |
|---|---|---|
| college-admissions-001 | local_lr37 | candidate_rejected |
| hockey-community-001 | local_lr37 | candidate_rejected |

| Cohort | Comparator | Candidate minus comparator | 95% interval | Decision |
|---|---|---:|---|---|
| college-admissions-001 | augmented_hgb37 | +0.0043 | [-0.0458, +0.0733] | fail |
| college-admissions-001 | domain_budget_hgb | -0.0105 | [-0.0571, +0.0537] | fail |
| college-admissions-001 | local_lr37 | -0.0023 | [-0.0250, +0.0180] | fail |
| hockey-community-001 | augmented_hgb37 | -0.0076 | [-0.0442, +0.0297] | fail |
| hockey-community-001 | domain_budget_hgb | -0.0302 | [-0.0723, +0.0185] | fail |
| hockey-community-001 | local_lr37 | +0.0008 | [-0.0376, +0.0370] | fail |

The single candidate does not pass every declared development and retrospective comparison. The current primary method is retained. A favorable ablation or cohort score cannot override that decision.

### Controlled mechanism contrasts

| Cohort | Controlled change | Macro-F1 difference | 95% interval |
|---|---|---:|---|
| college-admissions-001 | Loss normalization | +0.0116 | [+0.0015, +0.0293] |
| college-admissions-001 | Domain balance in LR | +0.0049 | [-0.0534, +0.0672] |
| college-admissions-001 | Weighted LR scaler | -0.0000 | [-0.0050, +0.0051] |
| college-admissions-001 | Domain balance in HGB | +0.0080 | [-0.0160, +0.0291] |
| hockey-community-001 | Loss normalization | -0.0128 | [-0.0327, +0.0067] |
| hockey-community-001 | Domain balance in LR | +0.0540 | [+0.0022, +0.0866] |
| hockey-community-001 | Weighted LR scaler | -0.0093 | [-0.0255, +0.0117] |
| hockey-community-001 | Domain balance in HGB | +0.0202 | [-0.0329, +0.0740] |


The domain-balanced HGB control reaches 0.2591 on college and 0.3894 on hockey, above the original pooled HGB anchor at 0.2443 and 0.3667. Both corresponding paired intervals still include zero. The loss-only domain-balanced LR reaches 0.3684 on hockey, while the predeclared weighted-scaler candidate reaches 0.3591. These controls show why source balance, scaling and model family must be separated. They do not authorize promoting an ablation chosen after seeing evaluation scores.

![Source influence](tables/transfer-budget-v1/figures/01_source_influence.png)

Figure 1. Source share of conditional loss mass. Source: frozen fit audit.

![Overall scores](tables/transfer-budget-v1/figures/02_overall_scores.png)

Figure 2. Fixed anchors, baseline roles and weighted study cells. Source: verified predictions.

The paired intervals use the unchanged 2,000-draw, three-month non-circular block bootstrap with RNG seed 2026. Decisions retain seed-level grow/merge and dissolve-error guards. All previously exposed windows remain retrospective. A positive point estimate or one passing comparison is insufficient to claim stable superiority across cohorts.

## Verification and interpretation

The reference runtime is Python 3.13.3, sklearn 1.9.1, NumPy 2.5.4 and pandas 3.0.6. Independent counting reproduces all 84 model/cohort/seed Macro-F1 groups to floating-point precision. All 210 new fit records satisfy the temporal cutoffs, identical training-key controls, target-sized loss mass, class mass and domain mass constraints. The loss-only and weighted-scaler LR weights match. All eight original anchors reproduce saved labels and probabilities within the locked numerical tolerance.

A separate source-snapshot clone reruns all 218 declared fits and reproduces predictions, probabilities, development selection, acceptance decisions and six metric tables. Both local-artifact and archive-only notebook executions use fresh kernels and display five figures. Protected teammate source and previous study results remain unchanged. The source overlay is recorded explicitly and is not represented as a committed feature-clone certificate.

This study tests the algorithmic effect of a fixed weighting policy on fixed data. It does not prove invariant label mechanisms between domains or resolve the lack of target examples for some rare events. Density-ratio consistency theory is not claimed. The primary method remains unchanged unless a separately approved confirmation establishes a stronger conclusion.

Probabilities are the fixed classifiers' outputs for event decisions. Class-balanced loss does not establish calibrated population event risks.

## Reproduction

Use handoffs/transfer-budget-v1/README.md for the exact runtime, checksums and score/full-refit commands. The handoff includes numeric inputs, predictions and logs, without raw user corpora, individual reviewer files, identity mappings, answer keys or pickled models.

## References

[1] H. Daume III, “Frustratingly Easy Domain Adaptation,” ACL, pp. 256–263, 2007. https://aclanthology.org/P07-1033/

[2] M. Sugiyama, M. Krauledat and K.-R. Mueller, “Covariate Shift Adaptation by Importance Weighted Cross Validation,” JMLR, vol. 8, pp. 985–1005, 2007. https://www.jmlr.org/papers/v8/sugiyama07a.html

[3] S. Ben-David et al., “Impossibility Theorems for Domain Adaptation,” AISTATS, PMLR 9, pp. 129–136, 2010. https://proceedings.mlr.press/v9/david10a.html

[4] H. Zhao et al., “On Learning Invariant Representations for Domain Adaptation,” ICML, PMLR 97, pp. 7523–7532, 2019. https://proceedings.mlr.press/v97/zhao19a.html
