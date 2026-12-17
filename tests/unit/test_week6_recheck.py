import unittest

import numpy as np
import pandas as pd

from reddit_sna.evaluation import week6_recheck as rc
from reddit_sna.evaluation.locked_metrics import evaluate_locked

KEY = dict(reference_id="r", label_reference_id="lr")


def _labels():
    rows = [
        ("2018-01", "c0", "2018-02", "dissolve", 1, "below_dissolve_threshold", 2),
        ("2018-01", "c1", "2018-02", "grow", 1, "one_to_one_size_comparison", 10),
        ("2018-01", "c2", "2018-02", None, 0, "weak_overlap_unresolved", 4),
        ("2018-02", "c0", "2018-03", None, 0, "final_snapshot_censored", 30),
    ]
    return pd.DataFrame([dict(KEY, feature_month=f, community_id=c, label_month=l, label=y,
                              eligible=e, reason=r, size=s) for f, c, l, y, e, r, s in rows])


def _predictions(labels, model="m", seed=42, y_pred=None):
    ok = labels[labels.eligible == 1]
    return pd.DataFrame({**{k: ok[k].values for k in rc.SAMPLE_KEY}, "model": model, "seed": seed,
                         "y_true": ok.label.values, "y_pred": y_pred or list(ok.label.values)})


class MonthShiftTest(unittest.TestCase):
    def test_year_boundaries(self):
        self.assertEqual(rc.month_shift("2017-12", 1), "2018-01")
        self.assertEqual(rc.month_shift("2018-01", -1), "2017-12")
        self.assertEqual(rc.calendar_months(["2018-03", "2018-01"]), ["2018-01", "2018-02", "2018-03"])


class CoverageTest(unittest.TestCase):
    def test_censored_is_outside_denominator(self):
        out = rc.coverage_table(_labels()).iloc[0]
        self.assertEqual((out.eligible, out.unresolved, out.censored), (2, 1, 1))
        self.assertAlmostEqual(out.community_month_coverage, 2 / 3)
        self.assertAlmostEqual(out.member_month_coverage, 12 / 16)

    def test_unknown_reason_is_rejected(self):
        labels = _labels()
        labels.loc[0, "reason"] = "something_new"
        with self.assertRaises(ValueError):
            rc.coverage_table(labels)

    def test_size_strata(self):
        got = rc.size_stratum(pd.Series([2, 3, 4, 5, 20, 21])).tolist()
        self.assertEqual(got, ["2", "3-4", "3-4", "5-20", "5-20", ">20"])


class LeakageTest(unittest.TestCase):
    def setUp(self):
        self.labels = _labels()
        self.features = self.labels[["reference_id", "feature_month", "community_id", "size"]].assign(
            available_through_month=self.labels.feature_month, x=1.0)
        self.samples = self.labels[self.labels.eligible == 1].assign(x=1.0)
        self.protocol = {"fields": {"a": ["x"]}}

    def run_checks(self, predictions, features=None, protocol=None):
        out = rc.leakage_checks(self.labels, self.features if features is None else features,
                                self.samples, predictions, protocol or self.protocol, cohort="t")
        return dict(zip(out.check, out.passed))

    def test_clean_input_passes(self):
        self.assertTrue(all(self.run_checks(_predictions(self.labels)).values()))

    def test_label_mismatch_and_ineligible_rows_fail(self):
        bad = _predictions(self.labels)
        bad.loc[0, "y_true"] = "stable"
        extra = self.labels.iloc[[2]][rc.SAMPLE_KEY].assign(model="m", seed=42, y_true="dissolve",
                                                            y_pred="dissolve")
        got = self.run_checks(pd.concat([bad, extra], ignore_index=True))
        self.assertFalse(got["y_true differs from frozen label"])
        self.assertFalse(got["predictions on ineligible (unresolved/censored) rows"])

    def test_future_feature_and_outcome_input_fail(self):
        features = self.features.copy()
        features.loc[0, "available_through_month"] = "2018-02"
        got = self.run_checks(_predictions(self.labels), features=features,
                              protocol={"fields": {"a": ["x", "label"]}})
        self.assertFalse(got["available_through_month <= feature_month"])
        self.assertFalse(got["declared model inputs contain no outcome column"])

    def test_unmatched_sample_sets_fail(self):
        a = _predictions(self.labels, model="a")
        b = _predictions(self.labels, model="b").iloc[:1]
        self.assertFalse(self.run_checks(pd.concat([a, b]))["distinct sample sets per window across model x seed"])


class MetricTest(unittest.TestCase):
    def test_absent_classes_score_zero(self):
        m = rc.confusion(["dissolve", "grow"], ["dissolve", "grow"])
        self.assertAlmostEqual(rc.macro_f1_six(m), 2 / 6)
        self.assertAlmostEqual(rc.macro_f1_present(m), 1.0)


class BootstrapTest(unittest.TestCase):
    def synthetic(self):
        rng = np.random.default_rng(0)
        rows = []
        for month in ["2018-01", "2018-02", "2018-03", "2018-04", "2018-05"]:
            for i in range(30):
                truth = rc.LABELS[rng.integers(0, 6)]
                for model, p in (("a", 0.7), ("b", 0.5)):
                    for seed in (1, 2):
                        pred = truth if rng.random() < p else rc.LABELS[rng.integers(0, 6)]
                        rows.append(dict(KEY, feature_month=rc.month_shift(month, -1), community_id=f"c{i}",
                                         label_month=month, cohort="x", model=model, seed=seed,
                                         y_true=truth, y_pred=pred))
        return pd.DataFrame(rows)

    def test_matches_locked_evaluator_exactly(self):
        data = self.synthetic()
        locked = evaluate_locked(data, draws=200, block_length=3, seed=11)["paired_bootstrap"].iloc[0]
        cms = rc.monthly_confusions(data, ["a", "b"])
        mine = rc.block_bootstrap(cms, ["a", "b"], [1, 2], rc.calendar_months(data.label_month),
                                  draws=200, block_length=3, seed=11).iloc[0]
        self.assertAlmostEqual(mine.delta, locked.delta_a_minus_b, places=12)
        self.assertAlmostEqual(mine.ci_low, locked.ci_low, places=12)
        self.assertAlmostEqual(mine.ci_high, locked.ci_high, places=12)

    def test_too_few_months(self):
        data = self.synthetic()
        data = data[data.label_month <= "2018-02"]
        cms = rc.monthly_confusions(data, ["a", "b"])
        out = rc.block_bootstrap(cms, ["a", "b"], [1, 2], ["2018-01", "2018-02"], draws=10, block_length=3)
        self.assertEqual(out.status.iloc[0], "insufficient_months")


if __name__ == "__main__":
    unittest.main()
