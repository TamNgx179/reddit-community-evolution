"""History-conditional LR rule on small, explicitly synthetic fixtures only.

No test touches the real cohorts; the package tests build a fake package that
reuses only the locked protocol file and contains no label files at all.
"""

from contextlib import closing
import csv
import json
from pathlib import Path
import shutil
import sqlite3
import tempfile
import unittest

from reddit_sna.contracts import next_month
from reddit_sna.data.normalize import month_boundary
from reddit_sna.evaluation.history_rule import (
    FULL_MODEL, LINEAGE_NEW, LINEAGE_PREDECESSOR, NO_D_MODEL, PROTOCOL_SHA256, RULE_MODEL,
    SEEDS, STATE_AVAILABLE, STATE_MISSING, STATE_ZERO, HistoryRuleError, apply_rule,
    classify_gate, count_states, route_features, write_rule_predictions, write_state_counts,
)
from reddit_sna.features.activity import activity_features

ROOT = Path(__file__).resolve().parents[2]
PROTOCOL = ROOT / "configs" / "history-rule-recheck-20261130-v1.json"
COHORT = "synthetic-cohort"


def feature(community, month="2017-03", gate=0, lineage=0, predecessors=1, **extra):
    return dict(cohort=COHORT, reference_id="synthetic-ref", feature_month=month,
                community_id=community, label_month=next_month(month), label_reference_id="synthetic-label",
                context_history_missing=gate, history_missing=lineage, predecessor_count=predecessors,
                available_through_month=month, **extra)


# Three requested situations plus the case that shows lineage does not route.
FIXTURE = [
    feature("new_active", gate=0, lineage=1, predecessors=0),   # new community, activity history present
    feature("new_silent", gate=1, lineage=1, predecessors=0),   # new community, no activity history
    feature("pred_zero", gate=1, lineage=0, predecessors=2),    # predecessor, but activity history zero
    feature("pred_active", gate=0, lineage=0, predecessors=1),  # predecessor and activity history
]


def prediction(row, model, seed):
    index = {FULL_MODEL: 0, NO_D_MODEL: 5}[model]
    probabilities = [0.0] * 6
    probabilities[index] = 1.0
    return dict({k: row[k] for k in ("cohort", "reference_id", "feature_month", "community_id",
                                      "label_month", "label_reference_id")},
                model=model, seed=str(seed), y_true="dissolve",
                y_pred={0: "stable", 5: "dissolve"}[index], probabilities=json.dumps(probabilities),
                prediction_origin="synthetic")


def predictions_for(rows):
    return [prediction(r, m, s) for r in rows for m in (FULL_MODEL, NO_D_MODEL) for s in SEEDS]


class GateStateTests(unittest.TestCase):
    def test_gate_values_map_to_three_states(self):
        for value in (0, "0", "0.0", 0.0):
            self.assertEqual(classify_gate(value), STATE_AVAILABLE)
        for value in (1, "1", "1.0", 1.0):
            self.assertEqual(classify_gate(value), STATE_ZERO)
        for value in (None, "", " ", "nan", float("nan"), "2", -1, 0.5, "yes", True):
            with self.subTest(value=value):
                self.assertEqual(classify_gate(value), STATE_MISSING)

    def test_route_depends_on_gate_not_lineage(self):
        routes = {r["community_id"]: r for r in route_features(FIXTURE)}
        self.assertEqual(routes["new_active"]["source_model"], FULL_MODEL)
        self.assertEqual(routes["new_active"]["lineage"], LINEAGE_NEW)
        self.assertEqual(routes["new_silent"]["source_model"], NO_D_MODEL)
        self.assertEqual(routes["pred_zero"]["source_model"], NO_D_MODEL)
        self.assertEqual(routes["pred_zero"]["lineage"], LINEAGE_PREDECESSOR)
        self.assertEqual(routes["pred_active"]["source_model"], FULL_MODEL)

    def test_missing_gate_stops_unless_counting(self):
        rows = FIXTURE + [feature("broken", gate="")]
        with self.assertRaises(HistoryRuleError):
            route_features(rows)
        routes = route_features(rows, allow_missing=True)
        broken = [r for r in routes if r["community_id"] == "broken"][0]
        self.assertEqual((broken["state"], broken["source_model"]), (STATE_MISSING, ""))

    def test_malformed_inputs_stop(self):
        cases = {
            "duplicate key": FIXTURE + [FIXTURE[0]],
            "label month not t+1": [dict(FIXTURE[0], label_month="2017-05")],
            "gate not available at t": [dict(FIXTURE[0], available_through_month="2017-04")],
            "lineage disagrees": [feature("x", lineage=1, predecessors=3)],
            "lineage missing": [feature("x", lineage="")],
            "missing key": [dict(FIXTURE[0], community_id="")],
            "empty": [],
        }
        for name, rows in cases.items():
            with self.subTest(name), self.assertRaises(HistoryRuleError):
                route_features(rows)


class FutureInvarianceTests(unittest.TestCase):
    def test_label_and_next_month_changes_do_not_change_branch(self):
        base = route_features(FIXTURE)
        later = [feature(r["community_id"], month="2017-04", gate=1 - r["context_history_missing"],
                         lineage=r["history_missing"], predecessors=r["predecessor_count"]) for r in FIXTURE]
        variants = [
            [dict(r, label="grow", y_true="merge", status="resolved") for r in FIXTURE],
            [dict(r, label="dissolve", y_true="dissolve", status="censored") for r in FIXTURE],
            FIXTURE + later,
        ]
        for rows in variants:
            routed = [r for r in route_features(rows) if r["feature_month"] == "2017-03"]
            self.assertEqual(routed, base)

    def test_gate_from_activity_features_ignores_month_t_plus_1_records(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "metadata.sqlite"
            with closing(sqlite3.connect(path)) as db, db:
                db.execute("CREATE TABLE records(id TEXT,user_id TEXT,root TEXT,parent TEXT,timestamp REAL,"
                           "month TEXT,kind TEXT,corpus TEXT)")
                db.execute("CREATE TABLE provenance(key TEXT,value TEXT)")
                db.execute("INSERT INTO provenance VALUES('end_month_exclusive','2016-01')")
                rows = [("p0", "a", "2015-01", None), ("p1", "a", "2015-02", None),
                        ("p2", "b", "2015-02", None)]
                db.executemany("INSERT INTO records VALUES(?,?,?,?,?,?,?,?)",
                               [(rid, user, "root", parent, month_boundary(m) + 3600, m, "post", "hockey")
                                for rid, user, m, parent in rows])
            groups = {"steady": {"a"}, "fresh": {"b"}}
            before = activity_features(path, "2015-02", groups)
            self.assertEqual(before["steady"]["context_history_missing"], 0)
            self.assertEqual(before["fresh"]["context_history_missing"], 1)
            with closing(sqlite3.connect(path)) as db, db:
                db.executemany("INSERT INTO records VALUES(?,?,?,?,?,?,?,?)",
                               [(f"f{i}", user, "root", None, month_boundary("2015-03") + 3600, "2015-03",
                                 "post", "hockey") for i, user in enumerate(("a", "b"))])
            after = activity_features(path, "2015-02", groups)
            self.assertEqual({c: r["context_history_missing"] for c, r in after.items()},
                             {c: r["context_history_missing"] for c, r in before.items()})


class ApplyRuleTests(unittest.TestCase):
    def setUp(self):
        self.routes = route_features(FIXTURE)
        self.predictions = predictions_for(FIXTURE)

    def test_copies_vector_and_prediction_from_routed_model(self):
        output = apply_rule(self.routes, self.predictions)
        self.assertEqual(len(output), len(FIXTURE) * len(SEEDS))
        source = {(p["community_id"], p["model"], p["seed"]): p for p in self.predictions}
        expected = {r["community_id"]: r["source_model"] for r in self.routes}
        for row in output:
            original = source[(row["community_id"], expected[row["community_id"]], row["seed"])]
            self.assertEqual(row["model"], RULE_MODEL)
            self.assertEqual(row["source_model"], expected[row["community_id"]])
            self.assertEqual(row["probabilities"], original["probabilities"])
            self.assertEqual(row["y_pred"], original["y_pred"])

    def test_true_label_does_not_change_selection(self):
        flipped = [dict(p, y_true="grow") for p in self.predictions]
        pick = lambda rows: [(r["community_id"], r["seed"], r["source_model"]) for r in rows]
        self.assertEqual(pick(apply_rule(self.routes, flipped)), pick(apply_rule(self.routes, self.predictions)))

    def test_mismatched_predictions_stop(self):
        cases = {
            "missing no-D seed": [p for p in self.predictions
                                  if not (p["model"] == NO_D_MODEL and p["seed"] == "44")],
            "missing full seed": [p for p in self.predictions
                                  if not (p["model"] == FULL_MODEL and p["seed"] == "42")],
            "duplicate": self.predictions + [self.predictions[0]],
            "unrouted key": self.predictions + [prediction(feature("ghost"), FULL_MODEL, 42)],
            "unknown seed": self.predictions + [dict(self.predictions[0], seed="7")],
            "bad vector": [dict(p, probabilities="[1, 0]") for p in self.predictions],
            "bad label": [dict(p, y_pred="unknown") for p in self.predictions],
        }
        for name, rows in cases.items():
            with self.subTest(name), self.assertRaises(HistoryRuleError):
                apply_rule(self.routes, rows)

    def test_missing_gate_route_cannot_be_applied(self):
        routes = route_features(FIXTURE + [feature("broken", gate="nan")], allow_missing=True)
        with self.assertRaises(HistoryRuleError):
            apply_rule(routes, self.predictions)


class CountTests(unittest.TestCase):
    def test_counts_keep_every_cell(self):
        table = count_states(route_features(FIXTURE + [feature("broken", gate="")], allow_missing=True))
        self.assertEqual(len(table), 6)
        cell = {(r["state"], r["lineage"]): r["n"] for r in table}
        self.assertEqual(cell[(STATE_AVAILABLE, LINEAGE_NEW)], 1)
        self.assertEqual(cell[(STATE_ZERO, LINEAGE_NEW)], 1)
        self.assertEqual(cell[(STATE_ZERO, LINEAGE_PREDECESSOR)], 1)
        self.assertEqual(cell[(STATE_MISSING, LINEAGE_PREDECESSOR)], 1)
        self.assertEqual(sum(r["n"] for r in table), 5)


def write_rows(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


class FakePackageTests(unittest.TestCase):
    """End-to-end on a fake package: locked protocol bytes, synthetic features, no labels."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.package = Path(self.temp.name) / "package"
        self.package.mkdir()
        shutil.copyfile(PROTOCOL, self.package / "protocol.json")
        cohorts = json.loads(PROTOCOL.read_text(encoding="utf-8"))["cohorts"]
        self.rows = []
        for cohort in cohorts:
            rows = [dict(r, cohort=cohort) for r in FIXTURE]
            write_rows(self.package / cohort / "features.csv", rows)
            self.rows.extend(rows)
        write_rows(self.package / "predictions_all_cohorts.csv", predictions_for(self.rows))

    def test_count_reads_only_features(self):
        summary = write_state_counts(self.package, Path(self.temp.name) / "counts")
        self.assertFalse(summary["labels_read"])
        self.assertTrue(all(name.endswith("features.csv") for name in summary["files_read"]))
        self.assertFalse(summary["all_match_protocol"])  # synthetic sizes differ from the real cohorts
        with self.assertRaises(HistoryRuleError):
            write_state_counts(self.package, Path(self.temp.name) / "counts")

    def test_tampered_protocol_stops(self):
        with open(self.package / "protocol.json", "ab") as handle:
            handle.write(b" ")
        with self.assertRaises(HistoryRuleError):
            write_state_counts(self.package, Path(self.temp.name) / "counts")

    def test_apply_requires_matching_acknowledgement(self):
        predictions = self.package / "predictions_all_cohorts.csv"
        with self.assertRaises(HistoryRuleError):
            write_rule_predictions(self.package, predictions, Path(self.temp.name) / "bad", "0" * 64)
        summary = write_rule_predictions(self.package, predictions, Path(self.temp.name) / "rule",
                                         PROTOCOL_SHA256)
        self.assertEqual(summary["rule_rows"], len(self.rows) * len(SEEDS))
        with open(Path(self.temp.name) / "rule" / "predictions_with_rule.csv", newline="", encoding="utf-8") as h:
            models = {r["model"] for r in csv.DictReader(h)}
        self.assertEqual(models, {FULL_MODEL, NO_D_MODEL, RULE_MODEL})


if __name__ == "__main__":
    unittest.main()
