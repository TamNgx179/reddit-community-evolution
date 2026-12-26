"""Synthetic checks for paired monthly GED changes and frozen forecast eligibility."""

import unittest

from reddit_sna.evaluation.observation_mechanism_metrics import (
    EVENTS, KEY, MECHANISMS, MODEL_PAIR, POLICIES, SEEDS, ZERO, block_interval, forecast_sensitivity,
    frozen_forecasts, index_replay, paired_changes, summarize_masks,
)


def fixture():
    rows, predictions = [], []
    for month in range(1, 4):
        for i in range(month + 1):
            case = dict(zip(KEY, ("reference", f"2018-{month:02d}", str(i),
                                  f"2018-{month+1:02d}", "target")))
            label = "" if i == 0 else EVENTS[0]
            arms = [ZERO] + [(k, p, s) for k in MECHANISMS for p in POLICIES for s in SEEDS]
            for kind, policy, seed in arms:
                current = EVENTS[-1] if kind == "actor" and i == 0 else label
                rows.append(dict(**case, mechanism=kind, condition=policy, mask_seed=seed,
                                 mask_rate=0 if kind == "zero" else .3, label=current,
                                 status="resolved" if current else "unresolved"))
            if label:
                for model in MODEL_PAIR:
                    for seed in SEEDS:
                        predictions.append(dict(**case, model=model, seed=seed, y_true=label, y_pred=label,
                                                fallback="0"))
    return rows, predictions


class MechanismMetricsTests(unittest.TestCase):
    def test_average_over_months_includes_abstentions_and_preserves_sign(self):
        panels = index_replay(fixture()[0])
        tables = paired_changes("test", panels)
        self.assertEqual(len(tables["paired_months"]), 18)
        for row in tables["contrasts"]:
            self.assertEqual(row["cases"], 9)
            self.assertAlmostEqual(row["difference_pp"], 100 * (1 / 2 + 1 / 3 + 1 / 4) / 3)
            self.assertAlmostEqual(row["lower_pp"], row["upper_pp"])
        self.assertEqual(sum(r["n"] for r in tables["transitions"]), 9 * 12)

    def test_identical_masks_have_exact_zero_contrast(self):
        panels = index_replay(fixture()[0])
        for policy in POLICIES:
            for seed in SEEDS:
                panels["actor", policy, seed] = dict(panels["uniform", policy, seed])
        for row in paired_changes("test", panels)["contrasts"]:
            self.assertEqual((row["difference_pp"], row["lower_pp"], row["upper_pp"]), (0, 0, 0))

    def test_missing_duplicate_and_inconsistent_rows_are_rejected(self):
        rows, _ = fixture()
        for malformed in (rows[:-1], rows + rows[:1], [dict(rows[0], status="resolved"), *rows[1:]],
                          [dict(rows[0], mask_rate=0.30), *rows[1:]]):
            with self.assertRaises(ValueError):
                index_replay(malformed)

    def test_bootstrap_is_reproducible_and_requires_a_full_block(self):
        with self.assertRaises(ValueError):
            block_interval([1, 2])
        values = list(range(9))
        self.assertEqual(block_interval(values), block_interval(values))
        self.assertEqual(block_interval([4] * 21), (4, 4))

    def test_forecast_panels_preserve_keys_and_use_all_six_classes(self):
        rows, raw = fixture()
        panels = index_replay(rows)
        forecasts, eligible = frozen_forecasts(raw, panels[ZERO])
        panel = panels["uniform", "reclustered", 42]
        panel[min(eligible)] = "unresolved"
        outcome = forecast_sensitivity("test", panels, forecasts, eligible)
        self.assertEqual({r["common"] for r in outcome["coverage"]}, {5})
        self.assertEqual({r["n"] for r in outcome["scores"] if r["panel"] == "common"}, {5})
        self.assertTrue(all(r["zero_f1"] == 1 / 6 for r in outcome["scores"]))
        self.assertEqual(max(r["gained_without_forecasts"] for r in outcome["coverage"]), 3)
        with self.assertRaises(ValueError):
            frozen_forecasts(raw[:-1], panels[ZERO])
        with self.assertRaises(ValueError):
            frozen_forecasts([dict(raw[0], y_true=EVENTS[1]), *raw[1:]], panels[ZERO])

    def test_equal_pair_budgets_can_hide_weight_and_endpoint_differences(self):
        rows = []
        for kind, seed in [("zero", 42)] + [(k, s) for k in MECHANISMS for s in SEEDS]:
            removed = 0 if kind == "zero" else 3
            lost = int(kind == "actor")
            rows.append(dict(label_month="2018-01", mechanism=kind, mask_seed=seed,
                             mask_rate=0 if kind == "zero" else .3, original_edges=11, removed_edges=removed,
                             remaining_edges=11 - removed, original_weight=20, dropped_weight=removed + lost,
                             original_users=8, lost_endpoints=lost, remaining_users=8 - lost))
        result = summarize_masks("test", rows, {"2018-01"})
        self.assertEqual(result[-1]["lost_endpoint_pct"], 12.5)
        with self.assertRaises(ValueError):
            summarize_masks("test", rows[:-1], {"2018-01"})
        with self.assertRaises(ValueError):
            summarize_masks("test", [*rows[:-1], dict(rows[-1], removed_edges=4)], {"2018-01"})
