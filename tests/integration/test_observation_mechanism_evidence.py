"""Audit published aggregate Reddit tables without requiring private graph snapshots."""

from collections import Counter, defaultdict
import csv
from pathlib import Path
from statistics import mean
import unittest

from reddit_sna.evaluation.observation_mechanism import PROTOCOL_SHA256
from reddit_sna.evaluation.observation_mechanism_metrics import MODEL_PAIR, POLICIES, SEEDS, block_interval
from reddit_sna.pipelines.study_preparation import verified

EVIDENCE = Path(__file__).resolve().parents[2] / "reports/tables/observation-mechanism-study/aggregates"
EXPECTED = {"original": (9, 1832, 1269), "admissions": (21, 1283, 843)}


def table(name):
    with (EVIDENCE / (name + ".csv")).open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


class PublishedMechanismTests(unittest.TestCase):
    def test_sealed_aggregate_inventory_only(self):
        manifest = verified(EVIDENCE)
        self.assertEqual(manifest["protocol_sha256"], PROTOCOL_SHA256)
        self.assertEqual(set(manifest["artifact_hashes"]), {
            "class_scores.csv", "scores.csv", "transitions.csv", "coverage.csv", "exposure.csv",
            "paired_months.csv", "paired_contrasts.png", "contrasts.csv",
        })
        for name in manifest["artifact_hashes"]:
            if name.endswith(".csv"):
                header = set(table(name[:-4])[0])
                self.assertFalse(header & {"community_id", "user_id", "source_user_id", "target_user_id"})

    def test_paired_rates_trace_to_full_monthly_transitions_including_abstentions(self):
        counts, changes = Counter(), Counter()
        for r in table("transitions"):
            key = (r["cohort"], r["policy"], r["month"], int(r["mask_seed"]), r["mechanism"])
            counts[key] += int(r["n"])
            if r["before"] != r["after"]:
                changes[key] += int(r["n"])
        panel = defaultdict(dict)
        for r in table("paired_months"):
            unit = r["cohort"], r["policy"]
            month, seed = r["month"], int(r["mask_seed"])
            n = int(r["cases"])
            for arm in ("actor", "uniform"):
                key = (*unit, month, seed, arm)
                self.assertEqual(counts[key], n)
                self.assertEqual(changes[key], int(r[arm + "_changed"]))
            self.assertNotIn((month, seed), panel[unit])
            panel[unit][month, seed] = n, 100 * (int(r["actor_changed"]) - int(r["uniform_changed"])) / n
        self.assertEqual(set(panel), {(c, p) for c in EXPECTED for p in POLICIES})
        summaries = table("contrasts")
        self.assertEqual(len(summaries), 4)
        for r in summaries:
            cohort, policy = r["cohort"], r["policy"]
            pairs = panel[cohort, policy]
            months = sorted({month for month, _ in pairs})
            self.assertEqual(len(months), EXPECTED[cohort][0])
            self.assertEqual(len(pairs), 3 * len(months))
            self.assertEqual(sum(pairs[m, SEEDS[0]][0] for m in months), EXPECTED[cohort][1])
            values = [mean(pairs[m, s][1] for s in SEEDS) for m in months]
            for field, expected in zip(("difference_pp", "lower_pp", "upper_pp"),
                                       (mean(values), *block_interval(values)), strict=True):
                self.assertAlmostEqual(float(r[field]), expected, places=11)

    def test_prediction_denominators_and_rare_support_are_traceable(self):
        coverage = {(r["cohort"], r["mechanism"], r["mask_seed"]): r for r in table("coverage")}
        self.assertEqual(len(coverage), 14)
        scores = table("scores")
        self.assertEqual(len(scores), 168)
        self.assertEqual({r["model"] for r in scores}, set(MODEL_PAIR))
        classes = defaultdict(list)
        by_unit = ("cohort", "mechanism", "mask_seed", "panel", "model", "model_seed")
        for r in table("class_scores"):
            classes[tuple(r[k] for k in by_unit)].append(r)
        for row in scores:
            key = tuple(row[k] for k in by_unit)
            cells = classes[key]
            self.assertEqual(len({c["event"] for c in cells}), 6)
            c = coverage[key[:3]]
            self.assertEqual(int(c["originally_eligible"]), EXPECTED[key[0]][2])
            self.assertEqual(int(c["paired"]) + int(c["lost"]), int(c["originally_eligible"]))
            self.assertEqual(int(c["paired"]) + int(c["gained_without_forecasts"]), int(c["resolved"]))
            self.assertEqual(row["n"], c["common" if row["panel"] == "common" else "paired"])
            for side in ("zero", "masked"):
                self.assertEqual(sum(int(x[side + "_support"]) for x in cells), int(row["n"]))
                self.assertAlmostEqual(mean(float(x[side + "_f1"]) for x in cells), float(row[side + "_f1"]))

    def test_monthly_edge_budgets_match_for_every_paired_mask(self):
        cuts = defaultdict(dict)
        for row in table("exposure"):
            if row["mechanism"] == "zero":
                self.assertEqual(int(row["removed"]), 0)
                continue
            key = row["cohort"], row["label_month"], row["mask_seed"]
            self.assertNotIn(row["mechanism"], cuts[key])
            cuts[key][row["mechanism"]] = int(row["pairs"]), int(row["removed"])
        self.assertEqual(len(cuts), 90)
        for arms in cuts.values():
            pairs, removed = arms["actor"]
            self.assertEqual(arms["uniform"], (pairs, removed))
            self.assertEqual(removed, 30 * pairs // 100)
