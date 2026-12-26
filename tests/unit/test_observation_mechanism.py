"""Synthetic checks for the locked graph-only mechanism study."""

from pathlib import Path
import importlib.util
import json
import random
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from reddit_sna.contracts import SnapshotEdge
from reddit_sna.data.archive import digest_file
from reddit_sna.evaluation import observation_mechanism as mechanism
from reddit_sna.evaluation import observation_stress_graph as replay
from reddit_sna.pipelines.study_preparation import seal
from reddit_sna.pipelines.study_samples import load_month, read_csv, write_csv
from reddit_sna.tracking.ged import importance


def edges():
    return [SnapshotEdge("2018-01", "hub", f"u-{index:02d}", index + 1) for index in range(23)]


class ObservationMechanismTests(unittest.TestCase):
    @unittest.skipUnless(importlib.util.find_spec("leidenalg"), "install [graph] for Leiden tests")
    def test_synthetic_month_replays_real_leiden_all_thirteen_case_conditions(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            stages, output = root / "stages", root / "output"
            graph = {"identity_scope": "synthetic", "graph_protocol": mechanism.ORDERED_GRAPH_PROTOCOL}
            for month in ("2017-12", "2018-01"):
                directory = stages / f"month-{month}" / "attempt-001"
                directory.mkdir(parents=True)
                original = [SnapshotEdge(month, e.source_user_id, e.target_user_id, e.weight) for e in edges()]
                order = [dict(month=month, user_id=uid, order_key=f"{index:064x}")
                         for index, uid in enumerate(sorted(replay.active_users(original)))]
                replay.write_masked_snapshot(directory, month, original, order)
                replay.run_leiden(directory / "snapshots", directory / "memberships", month, graph)
                (directory / "snapshots.json").write_text(json.dumps(graph), encoding="utf-8")
                seal(directory, dict(status="complete", month=month))
            source, source_edges = load_month(stages / "month-2017-12/attempt-001", "2017-12")
            target, target_edges = load_month(stages / "month-2018-01/attempt-001", "2018-01")
            baseline = replay.evidence_rows(source, importance(source, source_edges),
                                           replay.internal_edges(source, source_edges), target, target_edges)
            canonical = {cid: dict(reference_id="synthetic", feature_month="2017-12", community_id=cid,
                                   label_month="2018-01", label_reference_id="synthetic-labels",
                                   label=row["label"], reason=row["reason"], size=str(row["size"]),
                                   eligible=str(int(row["status"] == "resolved")))
                         for cid, row in baseline.items()}
            rows, diagnostics, inventory = mechanism.study_month(stages, output, "2018-01", canonical)
            expected = {("zero", "zero", 42)} | {
                (kind, condition, seed) for kind in ("uniform", "actor")
                for condition in ("fixed_partition", "reclustered") for seed in (42, 43, 44)}
            self.assertEqual(expected, {(row["mechanism"], row["condition"], row["mask_seed"]) for row in rows})
            self.assertEqual(13 * len(canonical), len(rows))
            self.assertEqual(7, len(diagnostics))
            self.assertTrue(inventory["zero_mask_verified"])
            for diagnostic in diagnostics:
                self.assertEqual(0 if diagnostic["mechanism"] == "zero" else 6, diagnostic["removed_edges"])
            for kind in ("uniform", "actor"):
                for seed in (42, 43, 44):
                    path = mechanism.snapshot_path(output, "2018-01", kind, seed)
                    retained = read_csv(path / "snapshots/2018-01/R.csv")
                    self.assertEqual(17, len(retained))
            # Force both named arms to the same mask through real Leiden/GED.
            # Their labels and all graph diagnostics must then agree exactly.
            with patch.object(mechanism, "actor_edge_order", replay.edge_order):
                control_rows, control_diagnostics, _ = mechanism.study_month(
                    stages, root / "identical-masks", "2018-01", canonical)
            for seed in (42, 43, 44):
                for condition in ("reclustered", "fixed_partition"):
                    arms = [[{k: v for k, v in row.items() if k != "mechanism"}
                             for row in control_rows if row["mechanism"] == kind
                             and row["mask_seed"] == seed and row["condition"] == condition]
                            for kind in ("uniform", "actor")]
                    self.assertEqual(arms[0], arms[1])
                arms = [{k: v for k, v in row.items() if k != "mechanism"}
                        for kind in ("uniform", "actor") for row in control_diagnostics
                        if row["mechanism"] == kind and row["mask_seed"] == seed]
                self.assertEqual(arms[0], arms[1])

    def test_exact_budget_weights_and_row_order_for_both_mechanisms(self):
        original = edges()
        for order_fn in (replay.edge_order, mechanism.actor_edge_order):
            orders = []
            for seed in replay.MASK_SEEDS:
                with self.subTest(mechanism=order_fn.__name__, seed=seed):
                    order = order_fn(original, "2018-01", seed)
                    self.assertEqual(order, order_fn(reversed(original), "2018-01", seed))
                    retained = replay.masked_edges(order, 30)
                    self.assertEqual(17, len(retained))
                    self.assertTrue(set(retained) <= set(original))
                    self.assertEqual(6, mechanism.mask_diagnostics(original, retained, 30)["removed_edges"])
                    orders.append(order)
            self.assertNotEqual(orders[0], orders[1])
        duplicate = [SnapshotEdge("2018-01", "a", "b", 1), SnapshotEdge("2018-01", "b", "a", 1)]
        with self.assertRaisesRegex(ValueError, "unique undirected"):
            mechanism.actor_edge_order(duplicate, "2018-01", 42)

    def test_actor_rank_is_earliest_endpoint_and_independent_pair_ties(self):
        original = edges() + [SnapshotEdge("2018-01", "u-00", "u-01", 8)]
        actors = sorted(replay.active_users(original))
        random.Random("2018-01:42:actor:accounts").shuffle(actors)
        rank = {uid: index for index, uid in enumerate(actors)}
        ties = replay.edge_order(original, "2018-01", "42:actor:ties")
        expected = sorted(ties, key=lambda edge: min(rank[uid] for uid in replay.edge_pair(edge)))
        self.assertEqual(expected, mechanism.actor_edge_order(original, "2018-01", 42))
        self.assertEqual(list(range(len(original))), sorted(original.index(edge) for edge in expected))

    def test_diagnostics_separate_weight_loss_and_disappearing_endpoints(self):
        original = edges()
        retained = original[6:]
        diagnostic = mechanism.mask_diagnostics(original, retained, 30)
        self.assertEqual(21, diagnostic["dropped_weight"])
        self.assertEqual(276, diagnostic["original_weight"])
        self.assertEqual(255, diagnostic["remaining_weight"])
        self.assertEqual(6, diagnostic["lost_endpoints"])
        self.assertEqual(18, diagnostic["remaining_users"])
        self.assertAlmostEqual(21 / 276, diagnostic["dropped_weight_fraction"])
        with self.assertRaisesRegex(ValueError, "budget"):
            mechanism.mask_diagnostics(original, original[5:], 30)
        changed = [SnapshotEdge(e.month, e.source_user_id, e.target_user_id, e.weight + 1) for e in retained]
        with self.assertRaisesRegex(ValueError, "weights"):
            mechanism.mask_diagnostics(original, changed, 30)
        self.assertEqual(0, mechanism.mask_diagnostics([], [], 30)["dropped_weight_fraction"])

    def test_same_mask_yields_identical_ged_states_for_both_partition_policies(self):
        original = edges()
        source = {"community": replay.active_users(original)}
        retained = replay.masked_edges(replay.edge_order(original, "2018-01", 42), 30)
        weights = importance(source, original)
        internal = replay.internal_edges(source, original)
        for groups in (replay.fixed_membership(source, retained), {"renumbered": replay.active_users(retained)}):
            left = replay.evidence_rows(source, weights, internal, groups, retained)
            right = replay.evidence_rows(source, weights, internal, groups, list(reversed(retained)))
            self.assertEqual(left, right)
            self.assertEqual(0, sum(left[cid]["label"] != right[cid]["label"] for cid in left))

    def test_canonical_cases_include_unresolved_and_reject_duplicate_or_bad_reference(self):
        with TemporaryDirectory() as temp:
            samples = Path(temp)
            rows = [dict(reference_id="ref", feature_month="2017-12", community_id=cid,
                         label_month="2018-01", label_reference_id="labels", label=label,
                         eligible=str(int(bool(label))), reason="reason", size="2")
                    for cid, label in (("a", "dissolve"), ("b", ""))]
            config = {"months": ("2018-01",), "support": {"dissolve": 1, "unresolved": 1}}
            def store(values):
                path = samples / "labels.csv"
                if path.exists():
                    path.unlink()
                write_csv(path, values)
                seal(samples, dict(status="complete", reference_id="ref", label_reference_id="labels"))
            store(rows)
            self.assertEqual({"a", "b"}, set(mechanism.canonical_cases(samples, config)["2018-01"]))
            store(rows + [rows[0]])
            with self.assertRaisesRegex(ValueError, "case key"):
                mechanism.canonical_cases(samples, config)
            store([dict(rows[0], reference_id="other"), rows[1]])
            with self.assertRaisesRegex(ValueError, "case key"):
                mechanism.canonical_cases(samples, config)
            store(rows[:1])
            with self.assertRaisesRegex(ValueError, "support"):
                mechanism.canonical_cases(samples, config)

    def test_monthly_binding_must_match_sealed_samples(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            stages = root / "stages"
            binding = {}
            for month in ("2017-12", "2018-01"):
                directory = stages / f"month-{month}" / "attempt-001"
                directory.mkdir(parents=True)
                (directory / "payload.txt").write_text("synthetic", encoding="utf-8")
                seal(directory, dict(status="complete", month=month))
                binding[month] = digest_file(directory / "complete.json")
            samples = stages / "evaluation-samples/attempt-001"
            evaluation = stages / "evaluation/attempt-001"
            for directory in (samples, evaluation):
                directory.mkdir(parents=True)
                (directory / "payload.txt").write_text("synthetic", encoding="utf-8")
            seal(samples, dict(status="complete", input_month_manifests=binding))
            sample_hash = digest_file(samples / "complete.json")
            seal(evaluation, dict(status="complete", sample_manifest_sha256=sample_hash))
            prior = root / "observation-stress-study/graph-v1"
            prior.mkdir(parents=True)
            (prior / "complete.json").write_text("synthetic", encoding="utf-8")
            config = dict(stages="stages", months=("2018-01",), samples_sha256=sample_hash,
                          evaluation_sha256=digest_file(evaluation / "complete.json"))
            with patch.dict(mechanism.COHORTS, synthetic=config), patch.object(
                    mechanism, "PRIOR_GRAPH_SHA256", digest_file(prior / "complete.json")):
                self.assertEqual(binding, mechanism.verify_inputs(root, "synthetic"))
                directory = stages / "month-2018-01/attempt-001"
                (directory / "payload.txt").write_text("modified and resealed", encoding="utf-8")
                seal(directory, dict(status="complete", month="2018-01"))
                with self.assertRaisesRegex(ValueError, "monthly binding"):
                    mechanism.verify_inputs(root, "synthetic")


if __name__ == "__main__":
    unittest.main()
