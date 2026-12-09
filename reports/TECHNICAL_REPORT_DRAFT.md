# Forecasting Structural Events in Reddit User Communities

*Technical report foundation. Sections 1–3, references and the reproduction appendix form the shared methods draft. The group's verified results belong in sections 4–6 before final submission. This document does not claim that those sections or the final report are complete.*

## 1. Introduction

### 1.1 Motivation

Online interaction groups change as people enter, leave and redirect their conversations. A monthly network can reveal a densely interacting group, yet the same group may grow, shrink, split or lose an observable continuation in the next month. Anticipating these structural changes can help explain when a group remains cohesive and when its observed interaction pattern changes. A static partition alone cannot answer this temporal question.

Reddit provides a setting in which reply interactions and their timestamps can be represented as monthly networks. The practical challenge is to connect three different objects: a detected group at time *t*, its structural relationship with groups at *t+1*, and a forecast produced using information available through *t*. Conflating these objects makes both a model score and a visualization difficult to interpret.

### 1.2 Problem Statement and Research Gap

The task is six-class forecasting for an observed source community: given its current structure, available history and declared context features, predict whether its next-month transition is stable, grow, shrink, merge, split or dissolve. The labels are operational structural events assigned by the project's detector/tracker pipeline. They are not original Reddit annotations or independent evidence of a social identity.

Community detection partitions a graph, while tracking relates partitions across snapshots. Neither step by itself establishes whether a forecasting architecture benefits from interaction history. The project's empirical question is therefore narrower than universal community forecasting: under a fixed graph construction, target rule and chronological evaluation, when do historical features and a hierarchical classifier improve prediction relative to matched reference models? Label-resolution coverage and measurement sensitivity are part of this question rather than merely preprocessing details.

### 1.3 Research Questions and Hypotheses

**RQ1:** Does historical interaction information add predictive value beyond current structural and context features on the same eligible communities? The corresponding hypothesis is that removing the dynamic feature group reduces six-class Macro-F1. Its evidence is a matched ablation, not a comparison between differently filtered populations.

**RQ2:** Does separating event versus dissolution prediction from event-type classification improve performance relative to a flat classifier with matched inputs? The hypothesis is that the hierarchical design helps distinguish minority structural events. Classwise recall and paired errors are required to assess this explanation.

**RQ3:** How do observability, community size and cohort affect the applicability of these findings? The working hypothesis is that the benefit of history depends on the available trajectory and that resolved and unresolved transitions differ. Coverage, subgroup analysis, matched-threshold checks and external-cohort results are used to qualify this hypothesis. No hypothesis is considered established solely because an aggregate point estimate increases.

### 1.4 Objectives and Scope

The objectives are to construct a reproducible reply-network pipeline, define auditable temporal targets, compare the proposed method with reference baselines on matched samples, and explain the resulting behavior with graph evidence. An additional read-only explorer communicates these artifacts through monthly playback and explicit community-level evidence.

The scope is the retained corpus collection and its declared observation periods. A subreddit supplies an activity context and is not automatically a detected community. Snapshot construction uses UTC months and retained reply events. A community is a hard partition block of reply-connected users. Overlapping social memberships, semantic topics, causal explanations of user behavior and changes outside the observed corpus are outside scope. Absent interactions and a tracker-assigned dissolve label do not establish that an offline group ceased to exist.

Features must be available through the prediction month. Evaluation is chronological by label month. Sample identities include the graph/partition reference and target reference. Alternate detector or tracker settings define different measurement conditions and cannot be compared as an improvement without matching their populations.

### 1.5 Contributions

The project provides an executable pipeline linking monthly reply graphs, weighted Leiden partitions, a declared GED adaptation, causal features and saved forecast outputs. It makes unresolved and censored observations explicit and retains the provenance needed to audit key joins and denominators.

The empirical contribution is a controlled examination of history and hierarchical prediction under this measurement pipeline, together with class/month errors and applicability analysis. The contribution is bounded by the available comparisons. It is not a claim of a new general community-detection algorithm, a social ground-truth dataset or consistent superiority on all cohorts.

The visualization contribution is an evidence-oriented interface: users can inspect consecutive snapshots, follow explicit tracking branches and distinguish a recorded structural label from a saved forecast. Layout coordinates and display sampling remain separate from the scientific pipeline.

## 2. Related Work

### 2.1 Background Knowledge

Community structure describes organization in a network rather than a universally unique partition [1]. In this project the network is a weighted undirected user-reply projection. Leiden is used to find snapshot partitions under the declared objective and resolution [2]. These partitions are intermediate measurements whose repeatability and sensitivity must be examined.

Temporal tracking introduces a second measurement. GED combines membership overlap and member importance to describe evolution [3]. The implementation here uses a documented internal-strength inclusion and topology-based reduction. It is an adaptation and is not presented as a verbatim implementation of every original GED event rule.

### 2.2 Prior Work Comparison and Limitations

Snapshot detection, group tracking and supervised forecasting answer distinct questions. Detection locates graph structure, tracking defines continuation between observed groups, and forecasting learns a future target from past information. Strong detector quality does not independently establish target validity. Likewise, a useful forecasting model cannot resolve ambiguities introduced by missing interactions or tracker thresholds.

ConvoKit supplies tools and corpus documentation that support conversational analysis [4]. Dataset attribution follows the relevant corpus documentation as well as the toolkit citation. Data provenance is retained separately from algorithm and model references.

Simple predictive baselines test different explanations: the majority class tests imbalance, persistence tests temporal repetition, flat logistic regression tests a direct linear classifier, and static/dynamic boosting tests nonlinear alternatives. Reference models must share the same target, time window and sample keys before their scores can support a comparative claim.

### 2.3 Positioning of This Work

The project studies structural-event forecasting under an explicitly auditable measurement chain. It connects matched model comparisons to graph examples, label coverage and subgroup errors. Its value lies in explaining where evidence supports a mechanism and where that mechanism does not transfer, rather than treating the number of models or the presence of a 3D interface as novelty.

## 3. Methodology

### 3.1 Overview of Approach

The analysis proceeds as follows:

```mermaid
flowchart LR
    A[Timestamped conversation metadata] --> B[Monthly user reply graphs]
    B --> C[Independent weighted Leiden]
    C --> D[GED adapted temporal links]
    B --> E[Features available through t]
    C --> E
    D --> F[Structural target for t to t+1]
    E --> G[Chronological model fitting and saved forecasts]
    F --> H[Matched evaluation and coverage]
    G --> H
    B --> I[Read-only monthly explorer]
    C --> I
    D --> I
    H --> J[Evidence-based interpretation]
```

The explorer reads existing graph, membership, tracking and optional forecast artifacts. It does not rerun detection, alter labels or fit a model when a user moves the timeline.

### 3.2 Data and Data Pipeline

For each retained reply, the child timestamp determines its month and the directed interaction runs from the comment author to the parent author. Invalid or unavailable parents, excluded authors, future-parent inconsistencies and self-replies are handled by the existing declared filtering rules. Directed counts in both directions are added to form the positive undirected weight of a user pair. Repeated replies become weight rather than duplicated graph edges.

Vertices in a detected snapshot are endpoints of retained reply edges. Other observed users are retained in coverage records but do not receive a partition membership that month. The graph protocol, canonical node ordering, per-file hashes and source cohort reference are recorded. They make a month reproducible without treating a filename or a local numeric community ID as identity.

Canonical membership uses independent weighted Leiden with resolution 1 and seed 0. Community IDs are local to the month and reference. GED-adapted links compare consecutive partitions using membership and within-community weighted-strength inclusion. Both directions are retained in the evidence. The current declared thresholds are alpha=0.5, beta=0.5 and dissolve=0.1. Multiple predecessors or successors are preserved, while weak-overlap and many-to-many ambiguity remain unresolved under the declared reducer.

The original six-class forecasting target is retained. A genuinely unavailable next snapshot is censored and is not converted into dissolve. In the explorer, reaching the end of a loaded display window is an interface boundary, which is distinct from source-data censoring. Removing unresolved rows from a predictive score does not remove them from coverage analysis.

### 3.3 Evaluation Protocol

Evaluation uses the frozen chronological split by label month. Transformations and model choices are learned from development data, and the final prediction table is matched by the complete reference/month/community/target-reference key. Six-class Macro-F1 is computed with the same explicit class set even when a class is absent in a subset. Support, per-class recall/F1, confusion matrices and per-month results accompany the aggregate score.

Paired model differences are assessed on matched cases using 2,000 moving-block bootstrap draws of three consecutive label months, with the declared bootstrap seed. Seed records are reported separately and are not counted as independent communities. A confidence interval containing zero does not justify a stable-superiority claim. Cohort-specific results, matched ablations and failed candidate checks remain part of the evidence.

### 3.4 System and Model Design

The retained proposed method is hierarchical logistic regression. Its first stage separates event versus dissolution prediction and its second stage identifies an event type. Static/current, history and context feature groups follow the frozen feature schema. The no-dynamics variant changes the declared feature group while retaining the matched population and comparison protocol. Exact training configurations belong to the archived model/protocol records rather than to the display code.

History is derived through accepted predecessor links. A unique one-to-one continuation can increment community age, while ambiguous split/merge lineage resets age under the implemented policy. This avoids equating a reused community ID with a persistent group. The later history-conditional rule is preserved as a tested candidate rather than promoted into the primary model after a failed locked acceptance check.

### 3.5 Training and Implementation Details

The research implementation is organized as a Python package with distinct data, graph, detection, tracking, feature, model, evaluation and reporting modules. Stage completion manifests bind source inputs, configuration and output hashes. Existing source tables and trained outputs remain read-only during visualization export. Runtime and dependency records are specific to each experiment or replay.

The presentation layer has a separate optional Streamlit environment and a local graph-rendering component. It validates portable input hashes before exposing any frame. Cohort-scoped display aliases exclude reverse identity maps and raw conversation text. Community-level aggregation and bounded user views show both full and displayed counts. Full metrics and labels always refer to the archived complete population, not the displayed sample.

Stable retrospective layout anchors and a preserved camera support comparison across months. They are explanatory coordinates, not graph embeddings supplied to the model. The 3D graph has a 2D alternative with zoom and pan, plus a searchable community list. Saved forecasts are not loaded by this viewer. Adding them would require a separately validated contract matching the complete forecast sample key to the selected evidence.

## References

[1] S. Fortunato, “Community detection in graphs,” Physics Reports, vol. 486, nos. 3–5, pp. 75–174, 2010. https://doi.org/10.1016/j.physrep.2009.11.002.

[2] V. A. Traag, L. Waltman, and N. J. van Eck, “From Louvain to Leiden: Guaranteeing well-connected communities,” Scientific Reports, vol. 9, Art. no. 5233, 2019. https://doi.org/10.1038/s41598-019-41695-z.

[3] P. Bródka, S. Saganowski, and P. Kazienko, “GED: The method for group evolution discovery in social networks,” Social Network Analysis and Mining, vol. 3, pp. 1–14, 2013. https://doi.org/10.1007/s13278-012-0058-8.

[4] J. P. Chang et al., “ConvoKit: A Toolkit for the Analysis of Conversations,” in Proceedings of SIGDIAL, 2020, pp. 57–60. https://aclanthology.org/2020.sigdial-1.8/.

## Appendix A. Reproduction and Evidence Index

Use the source commit, configuration and dependency lock belonging to the claimed experiment. The integrated research report is the source of the population counts, comparative results and limitations. The history-rule closure package retains its four acceptance decisions and its clean-clone replay separately from later exploratory studies.

For the visualization, follow docs/COMMUNITY_EXPLORER.md. The portable bundle contains the declared source window, complete graph/membership counts, archived tracking evidence and per-payload hashes. The exporter validates source stages and refuses existing output paths. The installed viewer reads the ZIP directly and requires no original local artifact paths. See the handoff's verification record for the actual completed export, tests and browser checks. Those delivery claims must be filled from executed evidence before the joint final report is submitted.
