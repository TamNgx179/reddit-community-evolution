"""Causal destination masking and zero-mask contract checks."""

import unittest

from reddit_sna.contracts import SnapshotEdge
from reddit_sna.evaluation.observation_stress_graph import (
    edge_order,
    edge_pair,
    evidence_rows,
    fixed_membership,
    internal_edges,
    masked_edges,
    verify_zero_mask,
)
from reddit_sna.tracking.ged import importance


def make_edge(left, right, weight=1):
    return SnapshotEdge("2018-01", left, right, weight)


class ObservationStressGraphTests(unittest.TestCase):
    def test_masks_are_nested_exact_and_input_order_independent(self):
        edges = [make_edge("anchor", f"user-{index}", index + 1) for index in range(20)]
        ordered = edge_order(edges, "2018-01", 42)
        inverse = edge_order(reversed(edges), "2018-01", 42)
        fraction_15 = masked_edges(ordered, 15)
        fraction_30 = masked_edges(inverse, 30)
        self.assertEqual(17, len(fraction_15))
        self.assertEqual(14, len(fraction_30))
        self.assertTrue(set(fraction_30) < set(fraction_15))
        self.assertTrue(set(fraction_15) < set(edges))
        self.assertEqual(fraction_15, masked_edges(inverse, 15))
        self.assertEqual(fraction_15, sorted(fraction_15, key=edge_pair))
        self.assertNotEqual(ordered, edge_order(edges, "2018-01", 43))
        with self.assertRaisesRegex(ValueError, "unique undirected"):
            edge_order([make_edge("a", "b"), make_edge("b", "a")], "2018-01", 42)

    def test_fixed_partition_restricts_endpoints_and_keeps_old_assignments(self):
        groups = {"alpha": {"a", "b"}, "beta": {"c", "d"}, "gamma": {"e", "f"}}
        self.assertEqual(
            {"alpha": {"a"}, "beta": {"c", "d"}},
            fixed_membership(groups, [make_edge("a", "c"), make_edge("c", "d")]),
        )
        self.assertEqual({"a", "b"}, groups["alpha"])

    def test_case_evidence_separates_continuing_and_new_internal_edges(self):
        source = {"original": {"a", "b", "c"}}
        source_edges = [make_edge("a", "b", 4), make_edge("b", "c")]
        target_edges = [make_edge("b", "a", 2), make_edge("a", "c")]
        results = evidence_rows(
            source, importance(source, source_edges), internal_edges(source, source_edges),
            {"next": {"a", "b", "c"}}, target_edges,
        )
        self.assertEqual(
            {
                "size": 3, "status": "resolved", "label": "stable",
                "reason": "one_to_one_size_comparison", "observed_members": 3,
                "source_internal_edges": 2, "retained_internal_edges": 1,
                "observed_internal_edges": 2, "largest_overlap_members": 3,
                "accepted_successors": 1,
            },
            results["original"],
        )

    def test_zero_mask_checks_partition_and_every_frozen_label_contract(self):
        original = {"c1": {"a", "b"}}
        renumbered = {"c3": {"a", "b"}}
        row = {"label": "", "reason": "weak_overlap_unresolved", "eligible": "0", "size": "2"}
        evidence = {"label": "", "reason": "weak_overlap_unresolved", "status": "unresolved", "size": 2}
        verify_zero_mask({"source": row}, original, renumbered, {"source": evidence})
        with self.assertRaisesRegex(ValueError, "partition differs"):
            verify_zero_mask({"source": row}, original, {"c3": {"b"}}, {"source": evidence})
        with self.assertRaisesRegex(ValueError, "case keys differ"):
            verify_zero_mask({"source": row}, original, renumbered, {})
        with self.assertRaisesRegex(ValueError, "eligibility"):
            verify_zero_mask(
                {"source": row}, original, renumbered, {"source": dict(evidence, status="resolved")}
            )
