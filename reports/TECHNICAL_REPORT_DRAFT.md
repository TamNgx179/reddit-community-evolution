# Forecasting Structural Events in Reddit User Communities

## Abstract

We forecast six next-month structural events of communities detected in monthly Reddit reply networks. The pipeline combines weighted Leiden partitions, a declared GED adaptation, cutoff-safe current/history features and hierarchical Logistic Regression. On 1,269 final community-months, the primary reaches six-class Macro-F1 0.4117. Its paired difference from the development-selected static HGB reference is +0.0390, with a 95% monthly-block interval [0.0056, 0.0744]. The matched flat-LR contrast is +0.0796 with a positive interval. Comparison against dynamic HGB across five cohorts yields higher point estimates in four cohorts, with intervals crossing zero. Label-resolution coverage and an explicit member-edge example connect forecasting to the operational meaning of community continuity. The contribution is an executable, auditable SNA study rather than a claim of universal model superiority or social ground truth.

## 1. Introduction

### 1.1 Motivation

Interaction communities change when accounts enter, leave or redirect replies. A subreddit is an activity context and can contain several detected communities. The forecasting unit is one source community at the end of month t, not a whole subreddit or an individual user.

### 1.2 Problem Statement and Research Gap

Given a source community, its current structure and information available through t, predict six probabilities and one event for t to t+1: stable, grow, shrink, merge, split or dissolve. The target comes from consecutive detected partitions. Unresolved denotes ambiguous observed transitions and censored denotes a missing destination snapshot. Neither is a forecasting class.

GED and community-evolution forecasting motivate linking groups and exploiting their history [4], [5]. The empirical question here is whether history and hierarchical prediction help under the same graph, target and evaluation population. Coverage and target sensitivity are therefore measured alongside classifier performance. The study does not claim that prior literature universally omitted these concerns.

### 1.3 Research Questions and Hypotheses

| Question | Evidence |
| --- | --- |
| RQ1: Does dynamic interaction history D add predictive value? | Matched full versus no-D predictions, conditional history analysis and paired intervals. |
| RQ2: Does the two-stage architecture help? | Hierarchical versus flat LR with identical fields, scaler, settings and samples. |
| RQ3, exploratory: How do cohort and observability affect the findings? | Cohort comparisons, class/month errors, resolution coverage and GED sensitivity. |

### 1.4 Objectives and Scope

A community is an operational partition block of a weighted monthly reply graph. Replies indicate recorded interaction, not friendship or agreement. Connectedness is a useful structural property but does not establish shared identity. We forecast existing groups one month ahead, excluding birth prediction and causal inference. Features never read destination membership or future records.

### 1.5 Contributions

The project provides an end-to-end metadata-to-forecast pipeline, matched empirical contrasts, explicit label/coverage diagnostics and a read-only community explorer. Its research contribution is the auditable connection between a forecast and the measurement conditions defining its target.

## 2. Related Work

### 2.1 Background Knowledge

Leiden supplies the weighted partitioning step [3]. GED supplies the inclusion concept, while this project explicitly adapts its topology-to-event reduction [4]. Prior community-evolution forecasting motivates structural histories [5]. ConvoKit supplies corpus distribution and documentation [1], [2].

### 2.2 Prior Work Comparison and Positioning

The approach tests the resulting pipeline with matched models and a reported eligible population rather than treating detector outputs as independently validated social labels.

## 3. Methodology

### 3.1 Overview

Metadata normalization → monthly reply graph → Leiden partition → GED-adapted target → cutoff-safe features → forecasting → matched evaluation. Only the target branch reads t+1. Full five-field sample keys are reference_id, feature_month, community_id, label_month and label_reference_id. Community IDs are snapshot-local.

### 3.2 Data and Graph Construction

The original cohort uses 15 ConvoKit Reddit corpora [1], [2], with 18,567,881 pre-edge-filter comment records and 45 snapshots from January 2015 through September 2018. The corpus names appear in Appendix A. Each cohort is a separate retained corpus collection. Within it, the pipeline builds one monthly graph across those corpora using shared pseudonymous account IDs. Identical duplicate records are ignored and conflicting duplicates abort normalization. Unkeyed account hashes are linkable pseudonyms, not anonymization.

A valid child-month reply u→v adds one to w_t(u,v). Parents may precede the child month. Self replies, invalid authors, missing parents and replies preceding their parent are excluded. Partitioning uses the undirected weighted projection R_t(u,v)=w_t(u,v)+w_t(v,u). Nodes are endpoints of valid replies. Other observed accounts remain in the coverage inventory, outside the edge-endpoint partition.

Leiden uses weighted RB configuration, gamma=1 and canonical detector seed 0 [3]. On the full 45-snapshot cohort, there are 98–640 groups per month, with median group size 2 in every month. The largest group contains 16.96%–48.32% of assigned users. All canonical groups are connected, and weighted modularity ranges from 0.5003 to 0.7829. These are complete-partition statistics, not the explorer's displayed subset. Small groups and concentrated large blocks make a separate continuity check meaningful.

For source A and target B, inclusion is the shared-member fraction times the fraction of A's internal weighted degree contributed by shared members [4]. Zero internal degree receives unit fallback. A pair is accepted if either directional inclusion reaches 0.5. One-to-one links use the sign of size change for grow/shrink/stable. Multiple successors give split, a target with multiple predecessors gives merge, and simultaneous many-to-many structure is unresolved. Without accepted links, a source is dissolve only if all overlapping directional inclusions are below 0.1. Otherwise it is unresolved. Missing target snapshots are censored. Stable means equal size on an accepted one-to-one link, not identical membership. Dissolve concerns the observed tracker, not proven disappearance of a social group.

### 3.3 Evaluation Protocol

The original study has 5,295 training and 926 development samples before the 1,269 final cases. Expanding development origins are July–December 2017. Each fit uses only earlier label months. Final models refit before January 2018 and remain fixed through September 2018. Scalers fit on training only. The original development-selected reference is hierarchical static HGB, with development Macro-F1 0.4379. Dynamic HGB is retained as the attribute-matched comparator. Later cohorts inherit declared settings rather than selecting a new winner from their final outcomes.

Macro-F1 averages six fixed events with zero undefined F1, including classes absent in a resample. We report per-class precision/recall/F1/support, confusion matrices and monthly scores. Model seeds 42/43/44 repeat fits on the same unique cases. Metrics average per-seed scores, while support is counted once.

Paired moving-block bootstrap uses 2,000 draws, blocks of three consecutive months and RNG seed 2026 [6]. Block starts are sampled with replacement and truncated to the original month count. Both models and all seeds share the same sampled month sequence. Each draw computes six-class F1 separately per seed and averages the paired differences. The 2.5% and 97.5% percentiles form the interval. This quantifies temporal variation conditional on the observed labels, not social-label validity.

Coverage is resolved/(resolved+unresolved), with censored cases separate. Member-weighted coverage counts member-months rather than unique people.

An independent recheck on the frozen package passed all 49 leakage, join and denominator checks: features precede label months, splits respect the declared cutoffs, and every model and seed is scored on the same 1,269 keys. It reproduced the published metrics, the evaluator's intervals and the baseline team's intervals (12/12 agreements). The LR–dynamic-HGB interval contains zero under all seven variants tried: three other bootstrap seeds, two-month blocks, circular blocks and present-class Macro-F1. Final-window coverage is 69.27% by community and 75.72% by member-month. Over all labelled months, community coverage is lowest for communities above 20 members (60.2%). [Recheck report](../docs/WEEK6_LEAKAGE_COVERAGE_CI_RECHECK.md).

### 3.4 Model Design

The primary has 37 fields covering structure S, lineage H, context L, current activity A and nine dynamics D. D includes member return, past activity, record/reply growth, repeated dyads, context drift and observability flags. A maximum three-month window is computed on current members without future memberships. Missing lineage and missing account-activity history remain distinct.

The first LR head estimates dissolve versus other. The second learns five other event types. For k other than dissolve, P(k|x)=P(other|x)P(k|other,x), followed by six-class argmax. A single-class training head uses its observed constant class. An empty conditional head supplies zero other-event mass. Training-absent classes receive zero probability and every prediction must sum to one.

B1 is Majority, B2 Persistence with Majority fallback, B3 development-selected flat dynamic LR, B4 hierarchical static HGB and B5 hierarchical dynamic HGB. Matched flat LR is a separate ablation with the primary's exact settings and fields, not B3's independently selected configuration.

### 3.5 Implementation

Primary LR uses StandardScaler, C=1, balanced class weights and max_iter=3,000. The original bounded grids and candidate evidence are preserved. The package separates data, graphs, detection, tracking, features, models, evaluation and reporting [7]. Core dependencies are scikit-learn [8], igraph [9], NumPy [10], Matplotlib [11] and Streamlit [12]. The explorer reads saved artifacts without refitting on navigation. Replays verify input hashes and exact sample/truth equality, refusing silent intersections.

## 4. Experiments and Results

### 4.1 Experimental Settings

Experiments cover model comparison, matched history/architecture ablation, class/month errors, label-resolution coverage, diagnostic cases and GED sensitivity. These answer distinct questions under fixed references. Cohort replay is retrospective and is not relabeled as untouched external certification. All report contrasts below use the same 2,000-draw three-month procedure.

### 4.2 Main Quantitative Results

The primary reaches 0.4117 on the original final cohort. The five named baselines and primary share the same frozen cases.

| Model on the original final cohort | Mean six-class Macro-F1 |
| --- | ---: |
| B1 Majority | 0.1597 |
| B2 Persistence | 0.1562 |
| B3 Flat dynamic LR | 0.3616 |
| B4 Hierarchical static HGB | 0.3728 |
| B5 Hierarchical dynamic HGB | 0.3880 |
| Proposed hierarchical dynamic LR | 0.4117 |

The following contrasts distinguish the development-selected reference from the realized dynamic comparator and component controls.

| Reference on the same original cases | Reference Macro-F1 | LR minus reference | Paired 95% CI |
| --- | ---: | ---: | --- |
| Hierarchical HGB dynamic | 0.3880 | +0.0237 | [-0.0828, +0.0984] |
| Hierarchical HGB static | 0.3728 | +0.0390 | [+0.0056, +0.0744] |
| Matched LR without D | 0.3643 | +0.0474 | [-0.0124, +0.0955] |
| Matched flat LR | 0.3321 | +0.0796 | [+0.0291, +0.1106] |

The static-HGB and flat-LR contrasts support the architecture choice within this operational target. The no-D contrast has a higher point estimate but its interval includes zero. Dynamic HGB is the stronger realized named baseline on the original final set, and superiority over it is not established by the interval.

| Cohort | LR minus dynamic HGB | Paired 95% CI |
| --- | ---: | --- |
| full-study | +0.0237 | [-0.0828, +0.0984] |
| political | +0.0190 | [-0.2631, +0.2101] |
| ideological | -0.0398 | [-0.0739, +0.0179] |
| admissions | +0.0095 | [-0.0273, +0.0511] |
| hockey | +0.0106 | [-0.0268, +0.0559] |

There are 1,269 original, 286 political, 493 ideological, 843 admissions and 914 hockey final cases. Admissions and hockey span 21 months, the first three span nine. Four point estimates favor LR, while ideological favors HGB. Hockey static HGB scores 0.3489 versus dynamic HGB 0.3478. Therefore the cross-cohort pair does not identify the strongest baseline in every domain.

### 4.3 Qualitative Evidence

![Fixed focal members and observed edges across two months](tables/report-evidence-closure/diagnostic_community.png)

*Figure 1. Existing diagnostic case main-0010, January→February 2017. Only four focal members and their mutual edges are drawn. Source: frozen case packet, answer key and existing adjudication, hashed in the evidence manifest.*

All four members enter a target with 16,293 accounts, but their three internal edges reduce to one and their largest retained connected component has only two members. The tracker assigns merge from accepted-link topology. The existing adjudication retains unresolved because co-membership alone does not establish persistence of the small interaction group. Both labels remain unchanged. This disagreement-selected example explains measurement semantics and is not a random sample estimating dataset-wide accuracy.

Community Atlas additionally offers 3D/2D monthly playback and saved successor branches. Its release contains 135 real snapshots from three cohorts, with display caps of 500 nodes and 2,000 edges and full totals shown separately. Layout and animation are communication aids, not features used to score forecasts.

### 4.4 Empirical Analyses

| Event | Unique support | LR F1 | Dynamic HGB F1 | LR predicted dissolve | HGB predicted dissolve |
| --- | ---: | ---: | ---: | ---: | ---: |
| stable | 4 | 0.0000 | 0.0000 | 3 | 3 |
| grow | 19 | 0.0968 | 0.1277 | 14 | 12 |
| shrink | 25 | 0.4444 | 0.4667 | 6 | 4 |
| merge | 15 | 0.2308 | 0.1132 | 8 | 9 |
| split | 39 | 0.7397 | 0.6567 | 0 | 0 |
| dissolve | 1167 | 0.9587 | 0.9640 | — | — |


The primary's higher event-level F1 is concentrated in merge/split. Grow and shrink do not improve over dynamic HGB. Dissolve represents 1,167/1,269 cases (91.96%). Its own row is not counted as an error-to-dissolve. All supports count unique observations, not three seed copies. LR wins five of nine original evaluation months. History-stratified stored contrasts are +0.0569 with account activity history and −0.0053 without it, a descriptive pattern rather than a causal mechanism.

Label coverage is 7,490/11,562=64.78%, with 4,072 unresolved and 183 censored reported separately. Member-month-weighted coverage is 79.31%. The diagnostic panel deliberately includes 24 tracker dissolve, 24 unresolved, six grow and six merge cases. Its 26/60 tracker matches and 24 tracker-dissolve decisions kept unresolved describe these selected difficult cases. They are not an estimate of all-label social accuracy. Original forms, provenance and adjudication are preserved rather than converted into a new independent-validation claim.

A second, separately sampled review cycle covers 31 cases from the 2015 cohort: five for each tracker event except stable, five unresolved and one stable case. Both forms are AI-assisted, and form A was drafted after its assistant had seen B's label distribution. Pre-discussion agreement was 12/31 (38.71%), with unweighted Cohen kappa −0.166. All 12 agreements were `unresolved`. Form A never used `stable` and B never used `merge`. Adjudication set 18 of the 19 disagreements to `unresolved` and one to `stable`.

| Review cycle of 31 cases | Tracker match, all cases | Tracker match, 26 eligible |
| --- | ---: | ---: |
| Form A | 7/31 | 5/26 |
| Form B | 6/31 | 1/26 |
| Adjudicated | 6/31 | 1/26 |

Neither form labelled any case `dissolve`. All five tracker-dissolve cases were kept `unresolved`, because membership in the observed reply network cannot show that a group ended. Form A matched all five tracker-merge cases but also labelled four of five tracker-grow cases `merge`; adjudication removed these merge labels. The adjudicated table differs from form B in six cases changed from `stable` to `unresolved`. Neither label matches the tracker on those six cases, so both tables have 6/31 matches (1/26 eligible), despite different label distributions and kappa values. Like the 60-case panel, this purposive sample shows where reviewers and the tracker rules diverge. It does not estimate dataset-wide label accuracy. [Cycle report](../docs/WEEK7_LABEL_REVIEW_31_AGREEMENT.md).

Lowering the original dissolve threshold from 0.10 to 0.05 moves 623 cases to unresolved. The admissions/hockey sensitivity analysis separates changes in target labels from changes in eligible populations, keeping predictions fixed. Coverage is consequently part of measurement interpretation, not merely discarded data.

**Architecture comparison across cohorts.** A retrospective replay fit hierarchical and flat LR with the same 37 features, LR settings, training rows and three seeds within each cohort. It reproduced every frozen hierarchical class prediction before measuring the contrast. Intervals use the paired three-month bootstrap described above.

| Cohort | Final cases | Hierarchical minus flat LR | 95% interval |
|---|---:|---:|---:|
| Original | 1,269 | +0.0796 | [0.0291, 0.1106] |
| Political | 286 | +0.0548 | [−0.0332, 0.0983] |
| Ideological | 493 | +0.0290 | [−0.0023, 0.0566] |
| Admissions | 843 | +0.0441 | [0.0105, 0.0680] |
| Hockey | 914 | +0.0481 | [0.0134, 0.0788] |

The point estimate favored hierarchical LR in every cohort. The descriptive intervals were above zero in the original, admissions and hockey cohorts. The separate comparison with dynamic HGB favored LR in four cohorts by point estimate, with every interval crossing zero. In admissions and hockey, the pooled point estimate favored LR, while LR led in only 7 of 21 months in each cohort. These monthly scores average F1 over the same six classes, including zero-support classes. LR also had lower shrink and dissolve F1 in all five cohorts. Its merge F1 was higher in the four cohorts with merge cases. These class and month patterns explain why the pooled point estimates alone cannot establish a persistent advantage. Both analyses used previously examined cohorts. [Aggregate tables and reproduction instructions](tables/cross-cohort-evidence/README.md).

**Sensitivity to reply-edge observability.** On the original January–September 2018 window, we held the source community and forecasts fixed and removed 15% or 30% of unique destination reply pairs under three nested random masks. With Leiden rerun, 59–65 and 127–132 of 1,832 tracker outcomes changed, respectively. Keeping the surviving users' original destination assignments reduced these ranges to 39–48 and 97–103. At 30% removal with reclustering, 68–70 previously unresolved communities per mask were labeled dissolve. Thus a greater share of labeled communities can coexist with weaker interaction evidence.

On the 1,213 cases eligible in every condition, two-stage LR led matched flat LR in every mask. Its mean Macro-F1 lead over dynamic HGB decreased from 0.0638 at zero mask to 0.0301 at 30% removal with reclustering (range −0.0033 to +0.0528 across the three masks). This common set retained 1,150 of 1,167 original dissolve cases, 7 of 19 grow cases and 12 of 25 shrink cases. The result describes sensitivity to synthetic edge removal for cases that remain eligible across conditions. The separate 12-case blinded packet contains blank worksheets for future annotation. [Protocol and aggregate outputs](tables/observation-stress-study/README.md).

![Focal members and their observable reply edges before and after masking](tables/observation-stress-study/focal_edge_loss.png)

*This case was selected to illustrate a label change. The three-member community had two internal edges in March 2018 and one in April. Under the 30% mask of the April reply graph, that remaining internal edge was absent and the tracker assigned dissolve instead of shrink. The illustration is from outside the blinded panel.*

**Does the pattern of missing replies matter?** We removed the same number of reply pairs (30%) either uniformly or by concentrating loss around randomly ordered accounts. The primary outcome was a change in GED state, including movement into or out of unresolved. We averaged three paired differences within each month and weighted months equally. With Leiden rerun, actor-concentrated removal changed 8.43% of outcomes versus 7.06% under uniform removal in the original window (1,832 community-months, +1.36 percentage points, descriptive 95% interval +0.95 to +1.76). In ApplyingToCollege (1,283 community-months), the rates were 11.49% versus 12.27% (−0.78 points, −1.75 to +0.27). The primary direction did not repeat across domains.

On the same masked graphs, holding surviving users in their original destination groups gave positive contrasts in both windows (+2.45 and +0.98 points). Actor-concentrated loss left more accounts without observable ties in both cohorts. Yet in ApplyingToCollege, fewer dissolve-to-unresolved transitions offset the increase in unresolved-to-dissolve transitions after reclustering. The resulting labels reflect how interactions are observed, partitioned and tracked. These interventions measure operational sensitivity under synthetic loss. [Aggregate evidence, intervals and class support](tables/observation-mechanism-study/README.md).

## 5. Discussion

The matched architecture contrast favors hierarchical LR across the five studied cohorts, with positive descriptive intervals in three. The original comparison with the development-selected static reference also has a positive interval. Dynamic-history ablation and cohort variation locate where the interpretation is more conditional. Partition connectedness, tracker topology and continued interaction are distinct properties. The focal-edge example makes this distinction concrete without altering the forecasting labels after evaluation. Jointly reporting eligible population, classwise outcomes and cohort contrasts gives the forecasting score a defined SNA meaning.

## 6. Conclusion and Future Work

### 6.1 Conclusion

The project delivers a reproducible metadata-to-six-event pipeline and an explorable evidence layer. Hierarchical LR reaches 0.4117 on the original cohort and has a positive paired interval versus the development-selected static HGB. Against matched flat LR, the point estimates favor hierarchical LR across five cohorts, with positive descriptive intervals on the original, admissions and hockey cohorts. Comparisons against dynamic HGB across cohorts remain domain-dependent. The central empirical contribution is the connection between history/architecture contrasts and the graph, target and observability assumptions defining community change.

### 6.2 Future Work

Further confirmation should use new temporal windows with adequate rare-event support and a separately designed continuity review.

## References

[1] CornellNLP, “Reddit Corpus (by subreddit),” ConvoKit documentation. [Online]. Available: https://convokit.cornell.edu/documentation/subreddit.html. Accessed: Dec. 15, 2026.

[2] J. P. Chang et al., “ConvoKit: A Toolkit for the Analysis of Conversations,” in Proc. SIGDIAL, 2020, pp. 57–60, doi: 10.18653/v1/2020.sigdial-1.8. https://aclanthology.org/2020.sigdial-1.8/.

[3] V. A. Traag, L. Waltman, and N. J. van Eck, “From Louvain to Leiden: Guaranteeing well-connected communities,” Scientific Reports, vol. 9, Art. no. 5233, 2019. https://doi.org/10.1038/s41598-019-41695-z.

[4] P. Bródka, S. Saganowski, and P. Kazienko, “GED: The method for group evolution discovery in social networks,” Social Network Analysis and Mining, vol. 3, pp. 1–14, 2013. https://doi.org/10.1007/s13278-012-0058-8.

[5] S. Saganowski et al., “Predicting community evolution in social networks,” Entropy, vol. 17, no. 5, pp. 3053–3096, 2015. https://www.mdpi.com/1099-4300/17/5/3053.

[6] H. R. Künsch, “The jackknife and the bootstrap for general stationary observations,” Annals of Statistics, vol. 17, no. 3, pp. 1217–1241, 1989. https://doi.org/10.1214/aos/1176347265.

[7] Group 02, IS353.R11, “Reddit community evolution,” source, notebooks and research artifacts, 2026. https://github.com/TamNgx179/reddit-community-evolution.

[8] F. Pedregosa et al., “Scikit-learn: Machine Learning in Python,” Journal of Machine Learning Research, vol. 12, pp. 2825–2830, 2011. https://jmlr.org/papers/v12/pedregosa11a.html.

[9] G. Csardi and T. Nepusz, “The igraph software package for complex network research,” InterJournal, Complex Systems, Art. no. 1695, 2006. https://python.igraph.org/en/stable/#citation.

[10] C. R. Harris et al., “Array programming with NumPy,” Nature, vol. 585, pp. 357–362, 2020. https://numpy.org/citing-numpy/.

[11] J. D. Hunter, “Matplotlib: A 2D graphics environment,” Computing in Science & Engineering, vol. 9, no. 3, pp. 90–95, 2007. https://matplotlib.org/stable/project/citing.html.

[12] Streamlit, “Streamlit documentation.” [Online]. Available: https://docs.streamlit.io/. Accessed: Dec. 15, 2026.

## Appendix A. Reproducibility

The original corpora are AskALiberal, AskThe_Donald, AskTrumpSupporters, Ask_Politics, Conservative, EnoughTrumpSpam, NeutralPolitics, PoliticalDiscussion, Political_Revolution, Republican, SandersForPresident, democrats, hillaryclinton, moderatepolitics and socialism.

Run `python scripts/export_report_evidence.py --artifact-root <artifact-directory> --output <new-output-directory>` from an installed checkout to rebuild the evidence. The script verifies existing selection, protocol, sample and prediction bindings before computation. Monthly partition manifests must match the sample-stage references. It creates no fitted models or new reviewer decisions. Input logical IDs and SHA-256 values make the generated manifest portable without publishing local coordinator paths or reviewer payloads.

The portable notebook `notebooks/core/11_report_evidence.ipynb` checks the published output hashes and displays the contrasts, complete event table, community distributions and diagnostic figure. Its verification of saved outputs is separate from reconstruction from original artifacts. Historical source hashes in the method details distinguish the frozen experiment from the reporting code's current version.

## Appendix B. Project Planning

The group works in three pairs: Tâm–Thanh for the core pipeline, models, interface and technical report, Phúc–Đăng for graph/label diagnostics and presentation slides, and Trâm–Anh for baseline evaluation and data storytelling. Each member owns a distinct part of the shared deliverable.

| Member | Technical responsibilities | Deliverables and handoff |
| --- | --- | --- |
| Nguyễn Minh Tâm | Normalize metadata and construct monthly reply graphs. Maintain cutoff-safe IDs, references, cached artifacts, manifests and sample alignment. Integrate the pipelines, frozen replay and Community Atlas 3D/2D interface. | Versioned input/result packages with checksums, reproducible runners, integration checks and the interactive explorer. Integrate the technical report with Thanh and maintain the source-to-result links. |
| Nguyễn Văn Thanh | Define GED-adapted tracking and structural labels. Implement current/history features and hierarchical LR. Investigate history and first-stage errors. Run controlled no-D/flat/HGB comparisons and targeted ablations under frozen settings. | Model/feature definitions, frozen predictions, ablation and mechanism evidence. Write and verify the methods/model interpretation with Tâm and provide model evidence for the interface. |
| Phan Đình Phúc | Maintain community-detection comparisons and graph evidence checks. Audit resolved/unresolved coverage and reviewer-A intake/workflow under the declared rubric. Reconcile graph and member observations. | Coverage and graph audit tools, diagnostic evidence and documented reviewer-A handoff. Prepare the problem, data/graph and label/coverage sections of the shared slide deck with Đăng. |
| Nguyễn Khắc Hải Đăng | Maintain reviewer-B and agreement/adjudication workflow. Check observation/censoring distinctions, sample joins, label references, temporal leakage and evaluation denominators. Preserve original forms separately from adjudication. | Locked-form checksums, agreement/confusion/kappa outputs and adjudication records, plus reference/leakage audit evidence. Prepare experiment, result and conclusion slides with Phúc and cross-check slide numbers. |
| Nguyễn Thị Ngọc Trâm | Run B1–B5 with the declared configurations and matched samples. Export per-case predictions and paired LR–HGB correctness groups. Trace grow/merge-to-dissolve errors and representative cases. | Baseline predictions, paired case/error tables and class-level evidence for evaluation. Build the baseline/comparison and example-case sections of data storytelling with Anh. |
| Mai Lan Anh | Implement fixed-six-class metrics, monthly/class/size/history analysis and paired three-month block-bootstrap. Audit GED-threshold sensitivity and reconcile numeric tables and visualizations. | Reproducible evaluation scripts, confidence intervals, confusion/support tables and sensitivity figures. Build the evidence-to-insight narrative and conclusions of data storytelling with Trâm, checking every plotted value against its source. |

Research roles describe responsibility for the corresponding workstream. Review provenance and completion are established by the preserved submissions and logs, not inferred from the assignment table.
