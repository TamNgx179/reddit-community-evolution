# Does it matter which reply pairs disappear?

Removing the same number of reply pairs left fewer accounts observable when loss was concentrated around users. After rerunning Leiden, the original cohort showed more GED state changes under concentrated loss. ApplyingToCollege showed no clear direction. The experiment tests how two synthetic observation mechanisms affect GED labels in two previously studied windows.

![Paired contrasts by graph policy and cohort](aggregates/paired_contrasts.png)

## Primary comparison

| Label window | Source community-months | Uniform change | Actor-concentrated change | Difference in percentage points | Descriptive 95% interval | Months positive / zero / negative |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Original, Jan–Sep 2018 | 1,832 | 7.06% | 8.43% | +1.36 | [+0.95, +1.76] | 8 / 0 / 1 |
| ApplyingToCollege, Jan 2017–Sep 2018 | 1,283 | 12.27% | 11.49% | −0.78 | [−1.75, +0.27] | 7 / 3 / 11 |

An outcome changes if the masked transition differs from its own zero-mask state. The six GED events and unresolved are all counted. Each month uses the entire observable source population, including the 563 and 440 initially unresolved cases in the respective windows. Final censored observations are outside the windows. The contrast is the mean of the three paired actor-minus-uniform differences per month, then the unweighted mean across months. A three-month moving-block bootstrap resamples consecutive blocks with replacement, without wrapping, for 2,000 draws with seed 2026. The bounds are linearly interpolated percentiles 2.5 and 97.5. The intervals describe variation within these windows conditional on the three masks. The original window spans only nine months.

The design required matching direction and both intervals excluding zero to describe a repeated direction. The admissions interval spans zero and its point estimate has the opposite sign. The two cohorts therefore provide no consistent ordering of these mechanisms after reclustering.

## Why the pattern differs

Each target month lost exactly the floor of 30% of its unique undirected reply pairs. Surviving weights remained intact. Uniform masking shuffled pairs. Actor masking shuffled accounts, then removed pairs in order of their earliest endpoint rank, resolving ties by a separate pair shuffle. Only the destination graph changed. We kept the source snapshots, model features and predictions fixed.

| Cohort | Removed weight, uniform / actor | Accounts losing all observed ties, uniform / actor | Mean lost accounts per month, uniform / actor |
| --- | ---: | ---: | ---: |
| Original | 30.01% / 29.82% | 13.14% / 21.88% | 4,059 / 6,754 |
| ApplyingToCollege | 30.01% / 29.93% | 11.25% / 20.96% | 563 / 1,055 |

The conditions match pair counts. The distribution of missing endpoints and the volume of missing replies are measured consequences of each mechanism. Counts refer to accounts with no remaining edge in the destination month. A user can contribute to more than one month.

**Partition control.** Restricting the original target memberships to surviving endpoints and rerunning GED on the exact same masked graphs gave +2.45 points [2.20, 2.73] in the original cohort and +0.98 [0.09, 2.08] in ApplyingToCollege. Under this control, actor-concentrated loss changed more outcomes in both cohorts. The smaller contrasts after rerunning Leiden show that reassignment matters to this comparison. The control uses information from the clean destination and serves only as a diagnostic.

**Which outcomes moved?** With reclustering, the contribution of unresolved to dissolve transitions to the actor-minus-uniform difference was +2.13 points on the original cohort and +1.57 on ApplyingToCollege. The reverse transition contributed −0.36 and −2.13 points, respectively. Each contribution uses the same all-case monthly denominator as the primary endpoint. Other transitions account for the remainder. This decomposition is exploratory. A GED dissolve assignment describes lost observed continuity and cannot establish that members stopped interacting.

## Secondary forecast diagnostics

Forecasts were frozen at the preceding month. Macro-F1 below includes all six classes with equal weight. For each cohort the common panel contains the same keys across the clean graph and all six reclustered masks. The paired panel uses the intersection of eligibility before and after one mask, then scores both sets of labels on those exact keys. The following values average frozen model runs and the three masks for each mechanism.

| Cohort and common panel | Original LR / HGB | Uniform LR / HGB | Actor LR / HGB |
| --- | ---: | ---: | ---: |
| Original, 1,197 | 0.3355 / 0.3379 | 0.3476 / 0.3440 | 0.3578 / 0.3324 |
| ApplyingToCollege, 674 | 0.2230 / 0.2270 | 0.2131 / 0.2245 | 0.2262 / 0.2335 |

The original unmasked populations of 1,269 and 843 scored 0.4117 / 0.3880 and 0.2508 / 0.2413 for two-stage LR / dynamic HGB. Requiring common eligibility retained only one grow case in each cohort and one merge case in ApplyingToCollege. The model ranking changes with panel selection. These scores quantify changes in the target used to grade a frozen prediction. They cannot establish a forecasting win on naturally incomplete features.

## Reproduction and evidence

Use the project's installed research and graph dependencies plus Matplotlib. The two input stage trees are `temporal/activity-study-001/stages` and `prospective/college-admissions-001/stages` below the local artifact store. The pre-run protocol and baseline manifest are read-only inputs. The graph runner verifies the approved protocol digest, monthly files, sealed label and forecast references, and the reference stress manifest. It recomputes every destination partition at 0% and checks it against the archived partition before scoring a month. The uniform branch uses the published ordering for seeds 42, 43 and 44. Actor masks use independent account and tie permutations. Model seeds are repeated forecasts of the same samples.

Run from the repository root with the original frozen inputs and a fresh private replay directory. The --score-only option rechecks the completed graphs without rerunning the tracker. Use a separate new aggregate destination for each invocation.

```powershell
python scripts/run_observation_mechanism_study.py --artifacts 'C:\data\artifacts' --protocol 'C:\data\locked-protocol.md' --run 'C:\local\private-replay' --output 'C:\local\aggregate-results' --workers 3
```

The aggregate inventory in [complete.json](aggregates/complete.json) binds the eight numerical and graphical exports. To verify them without the private input store, run `python -m pytest -q tests/integration/test_observation_mechanism_evidence.py`. The code uses the same graph and tracking helpers as the [uniform-mask baseline](../observation-stress-study/README.md).

An independent implementation using the Python standard library checked 180 monthly mask pairs across the two partition policies, 2,570 nonempty transition cells, 168 forecast scores, 14 coverage rows and 1,008 class rows. All integer counts matched and the largest score discrepancy was below 1e−12. Fresh January 2018 (original) and January 2017 (ApplyingToCollege) replays matched 2,808 and 338 case rows, seven diagnostics and 19 snapshot files each. The original zero and uniform 30% replays matched all 12,824 prior rows across their shared fields. No previous mask results were used to produce the estimates.

| Evidence | What to inspect |
| --- | --- |
| [Monthly pairs](aggregates/paired_months.csv) and [contrasts](aggregates/contrasts.csv) | Denominators by month, seed, partition policy and paired descriptive intervals |
| [Transitions](aggregates/transitions.csv) | Nonempty clean-to-masked cells including unresolved. Missing cells have zero observations. |
| [Exposure](aggregates/exposure.csv) | Matched edge counts, lost reply weight and endpoints |
| [Coverage](aggregates/coverage.csv) | Original, paired and common denominators with eligibility gains and losses |
| [Forecast scores](aggregates/scores.csv) and [class scores](aggregates/class_scores.csv) | Matched baseline and masked labels, class support and class F1 |

The design follows the distinction between network missingness mechanisms in [Kossinets (2006)](https://arxiv.org/abs/cond-mat/0306335) and the use of graph perturbations to assess community robustness in [Karrer, Levina and Newman (2008)](https://doi.org/10.1103/PhysRevE.77.046119). The tracker adapts [Group Evolution Discovery](https://arxiv.org/abs/1207.4297). These synthetic masks describe sensitivity on observed networks. No missingness mechanism is inferred for Reddit itself.
