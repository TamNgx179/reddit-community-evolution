# Representative 12 Cases & Selection Rules (Seed 42)

## Selection Rules (Pre-declared, Deterministic)
From `per_case_correctness_all_models.csv` at `seed = 42`, we select **12 cases** (6 from `college-admissions-001` and 6 from `hockey-community-001`) by sorting within each cohort by `(label_month ASC, size DESC, community_id ASC)` and picking the first distinct case matching each of the following 6 diagnostic categories:

1. **`1_lr_only_win_grow_merge`**: True `grow`/`merge` where `hier_lr_dynamic` predicts correctly and `hier_hgb_dynamic` fails.
2. **`2_hgb_only_win_grow_merge`**: True `grow`/`merge` where `hier_hgb_dynamic` predicts correctly and `hier_lr_dynamic` fails.
3. **`3_both_wrong_grow_to_dissolve`**: True `grow` misclassified as `dissolve` by both `hier_lr_dynamic` and `hier_hgb_dynamic`.
4. **`4_both_wrong_merge_to_dissolve`**: True `merge` misclassified as `dissolve` by both `hier_lr_dynamic` and `hier_hgb_dynamic`.
5. **`5_lr_false_alarm_on_dissolve`**: True `dissolve` where `hier_lr_dynamic` predicts a non-dissolve event.
6. **`6_both_correct_grow_merge`**: True `grow`/`merge` correctly predicted by both `hier_lr_dynamic` and `hier_hgb_dynamic`.

## Selected Cases (12 Cases)

| # | Cohort | Category | Feature Month -> Label Month | Community ID | Size | Context Hist Missing | History Missing | True | LR Pred | HGB Pred | Flat LR | B1 Maj | B1 Pers |
|---:|---|---|---|---:|---:|---:|---:|---|---|---|---|---|---|
| 1 | `college-admissions-001` | `1_lr_only_win_grow_merge` | 2017-05 -> 2017-06 | c36 | 2 | 0 | 1 | **grow** | grow | dissolve | dissolve | dissolve | dissolve |
| 2 | `college-admissions-001` | `3_both_wrong_grow_to_dissolve` | 2017-02 -> 2017-03 | c26 | 2 | 0 | 1 | **grow** | dissolve | dissolve | dissolve | dissolve | dissolve |
| 3 | `college-admissions-001` | `4_both_wrong_merge_to_dissolve` | 2017-06 -> 2017-07 | c48 | 2 | 0 | 1 | **merge** | dissolve | dissolve | dissolve | dissolve | dissolve |
| 4 | `college-admissions-001` | `5_lr_false_alarm_on_dissolve` | 2016-12 -> 2017-01 | c1 | 242 | 0 | 1 | **dissolve** | shrink | shrink | dissolve | dissolve | dissolve |
| 5 | `college-admissions-001` | `6_both_correct_grow_merge` | 2018-05 -> 2018-06 | c31 | 3 | 1 | 1 | **grow** | grow | grow | dissolve | dissolve | dissolve |
| 6 | `hockey-community-001` | `1_lr_only_win_grow_merge` | 2017-07 -> 2017-08 | c26 | 3 | 0 | 0 | **grow** | grow | dissolve | dissolve | dissolve | split |
| 7 | `hockey-community-001` | `2_hgb_only_win_grow_merge` | 2018-04 -> 2018-05 | c32 | 3 | 0 | 1 | **grow** | dissolve | grow | dissolve | dissolve | dissolve |
| 8 | `hockey-community-001` | `3_both_wrong_grow_to_dissolve` | 2017-02 -> 2017-03 | c37 | 3 | 0 | 1 | **grow** | dissolve | dissolve | dissolve | dissolve | dissolve |
| 9 | `hockey-community-001` | `4_both_wrong_merge_to_dissolve` | 2017-03 -> 2017-04 | c21 | 4 | 0 | 1 | **merge** | dissolve | dissolve | dissolve | dissolve | dissolve |
| 10 | `hockey-community-001` | `5_lr_false_alarm_on_dissolve` | 2016-12 -> 2017-01 | c11 | 903 | 0 | 1 | **dissolve** | shrink | dissolve | dissolve | dissolve | dissolve |
| 11 | `hockey-community-001` | `6_both_correct_grow_merge` | 2018-04 -> 2018-05 | c37 | 3 | 0 | 1 | **merge** | merge | merge | dissolve | dissolve | dissolve |

## Case-by-Case Feature Notes (at month t)

### Case 1: `college-admissions-001` / `c36` (2017-05 -> 2017-06) — `1_lr_only_win_grow_merge`
- **Selection rule:** True grow/merge where hier_lr_dynamic is correct and hier_hgb_dynamic fails (largest size, earliest month).
- **Labels:** `y_true = grow`, `hier_lr_dynamic = grow`, `hier_hgb_dynamic = dissolve`, `A_no_dynamics_matched = stable`
- **Observed features at t:** size=2, density=1.0000, internal_edges=1, community_age=1, predecessor_count=0, history_missing=1, context_history_missing=0, past_growth=0.0000, inflow=0.0000, outflow=0.0000, active_member_frac=1.0000.

### Case 2: `college-admissions-001` / `c26` (2017-02 -> 2017-03) — `3_both_wrong_grow_to_dissolve`
- **Selection rule:** True grow misclassified as dissolve by both hier_lr_dynamic and hier_hgb_dynamic.
- **Labels:** `y_true = grow`, `hier_lr_dynamic = dissolve`, `hier_hgb_dynamic = dissolve`, `A_no_dynamics_matched = dissolve`
- **Observed features at t:** size=2, density=1.0000, internal_edges=1, community_age=1, predecessor_count=0, history_missing=1, context_history_missing=0, past_growth=0.0000, inflow=0.0000, outflow=0.0000, active_member_frac=1.0000.

### Case 3: `college-admissions-001` / `c48` (2017-06 -> 2017-07) — `4_both_wrong_merge_to_dissolve`
- **Selection rule:** True merge misclassified as dissolve by both hier_lr_dynamic and hier_hgb_dynamic.
- **Labels:** `y_true = merge`, `hier_lr_dynamic = dissolve`, `hier_hgb_dynamic = dissolve`, `A_no_dynamics_matched = dissolve`
- **Observed features at t:** size=2, density=1.0000, internal_edges=1, community_age=1, predecessor_count=0, history_missing=1, context_history_missing=0, past_growth=0.0000, inflow=0.0000, outflow=0.0000, active_member_frac=0.5000.

### Case 4: `college-admissions-001` / `c1` (2016-12 -> 2017-01) — `5_lr_false_alarm_on_dissolve`
- **Selection rule:** True dissolve where hier_lr_dynamic raises a false non-dissolve event alarm.
- **Labels:** `y_true = dissolve`, `hier_lr_dynamic = shrink`, `hier_hgb_dynamic = shrink`, `A_no_dynamics_matched = shrink`
- **Observed features at t:** size=242, density=0.0184, internal_edges=536, community_age=1, predecessor_count=0, history_missing=1, context_history_missing=0, past_growth=0.0000, inflow=0.0000, outflow=0.0000, active_member_frac=1.0000.

### Case 5: `college-admissions-001` / `c31` (2018-05 -> 2018-06) — `6_both_correct_grow_merge`
- **Selection rule:** True grow/merge correctly predicted by both hier_lr_dynamic and hier_hgb_dynamic.
- **Labels:** `y_true = grow`, `hier_lr_dynamic = grow`, `hier_hgb_dynamic = grow`, `A_no_dynamics_matched = dissolve`
- **Observed features at t:** size=3, density=0.6667, internal_edges=2, community_age=1, predecessor_count=0, history_missing=1, context_history_missing=1, past_growth=0.0000, inflow=0.0000, outflow=0.0000, active_member_frac=1.0000.

### Case 6: `hockey-community-001` / `c26` (2017-07 -> 2017-08) — `1_lr_only_win_grow_merge`
- **Selection rule:** True grow/merge where hier_lr_dynamic is correct and hier_hgb_dynamic fails (largest size, earliest month).
- **Labels:** `y_true = grow`, `hier_lr_dynamic = grow`, `hier_hgb_dynamic = dissolve`, `A_no_dynamics_matched = grow`
- **Observed features at t:** size=3, density=0.6667, internal_edges=2, community_age=1, predecessor_count=1, history_missing=0, context_history_missing=0, past_growth=-0.9986, inflow=0.0000, outflow=0.9986, active_member_frac=0.6667.

### Case 7: `hockey-community-001` / `c32` (2018-04 -> 2018-05) — `2_hgb_only_win_grow_merge`
- **Selection rule:** True grow/merge where hier_hgb_dynamic is correct and hier_lr_dynamic fails (largest size, earliest month).
- **Labels:** `y_true = grow`, `hier_lr_dynamic = dissolve`, `hier_hgb_dynamic = grow`, `A_no_dynamics_matched = merge`
- **Observed features at t:** size=3, density=0.6667, internal_edges=2, community_age=1, predecessor_count=0, history_missing=1, context_history_missing=0, past_growth=0.0000, inflow=0.0000, outflow=0.0000, active_member_frac=1.0000.

### Case 8: `hockey-community-001` / `c37` (2017-02 -> 2017-03) — `3_both_wrong_grow_to_dissolve`
- **Selection rule:** True grow misclassified as dissolve by both hier_lr_dynamic and hier_hgb_dynamic.
- **Labels:** `y_true = grow`, `hier_lr_dynamic = dissolve`, `hier_hgb_dynamic = dissolve`, `A_no_dynamics_matched = dissolve`
- **Observed features at t:** size=3, density=0.6667, internal_edges=2, community_age=1, predecessor_count=0, history_missing=1, context_history_missing=0, past_growth=0.0000, inflow=0.0000, outflow=0.0000, active_member_frac=1.0000.

### Case 9: `hockey-community-001` / `c21` (2017-03 -> 2017-04) — `4_both_wrong_merge_to_dissolve`
- **Selection rule:** True merge misclassified as dissolve by both hier_lr_dynamic and hier_hgb_dynamic.
- **Labels:** `y_true = merge`, `hier_lr_dynamic = dissolve`, `hier_hgb_dynamic = dissolve`, `A_no_dynamics_matched = dissolve`
- **Observed features at t:** size=4, density=0.5000, internal_edges=3, community_age=1, predecessor_count=0, history_missing=1, context_history_missing=0, past_growth=0.0000, inflow=0.0000, outflow=0.0000, active_member_frac=1.0000.

### Case 10: `hockey-community-001` / `c11` (2016-12 -> 2017-01) — `5_lr_false_alarm_on_dissolve`
- **Selection rule:** True dissolve where hier_lr_dynamic raises a false non-dissolve event alarm.
- **Labels:** `y_true = dissolve`, `hier_lr_dynamic = shrink`, `hier_hgb_dynamic = dissolve`, `A_no_dynamics_matched = shrink`
- **Observed features at t:** size=903, density=0.0081, internal_edges=3310, community_age=1, predecessor_count=0, history_missing=1, context_history_missing=0, past_growth=0.0000, inflow=0.0000, outflow=0.0000, active_member_frac=0.9978.

### Case 11: `hockey-community-001` / `c37` (2018-04 -> 2018-05) — `6_both_correct_grow_merge`
- **Selection rule:** True grow/merge correctly predicted by both hier_lr_dynamic and hier_hgb_dynamic.
- **Labels:** `y_true = merge`, `hier_lr_dynamic = merge`, `hier_hgb_dynamic = merge`, `A_no_dynamics_matched = dissolve`
- **Observed features at t:** size=3, density=0.6667, internal_edges=2, community_age=1, predecessor_count=0, history_missing=1, context_history_missing=0, past_growth=0.0000, inflow=0.0000, outflow=0.0000, active_member_frac=1.0000.
