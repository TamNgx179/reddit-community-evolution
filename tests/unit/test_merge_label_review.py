"""Merge locked review-labels worksheets by case_id; reject broken keys before writing."""

import csv
import json
from pathlib import Path
import tempfile
import unittest

from scripts.merge_label_review import agreement, merge

COLUMNS = ["case_id", "reviewer", "human_label", "confidence", "rationale"]


def write_form(path: Path, reviewer: str, labels: dict, **overrides) -> Path:
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=COLUMNS)
        writer.writeheader()
        for case_id, label in labels.items():
            row = dict(case_id=case_id, reviewer=reviewer, human_label=label,
                       confidence="medium", rationale=f"overlap evidence for {case_id}")
            row.update(overrides.get(case_id, {}))
            writer.writerow(row)
    return path


class MergeLabelReviewTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.ids = ["case-0001", "case-0002", "case-0003", "case-0004"]
        self.cases = self.root / "cases.json"
        self.cases.write_text(json.dumps([dict(case_id=c) for c in self.ids]), encoding="utf-8")
        self.a = write_form(self.root / "a.csv", "reviewer_a", dict(zip(self.ids, [
            "stable", "unresolved", "grow", "unresolved"])))
        self.b = write_form(self.root / "b.csv", "reviewer_b", dict(zip(self.ids, [
            "stable", "unresolved", "merge", "dissolve"])))

    def tearDown(self):
        self.tmp.cleanup()

    def test_agreement_confusion_and_blind_disagreements(self):
        out = self.root / "out"
        summary = merge(self.cases, self.a, self.b, out)
        stats = summary["between_reviewers"]
        self.assertEqual((stats["cases"], stats["agreements"]), (4, 2))
        self.assertAlmostEqual(stats["raw_agreement"], 0.5)
        # pe = (1*1 + 2*1) / 16 for stable and unresolved; others have one zero marginal.
        self.assertAlmostEqual(stats["cohen_kappa"], (0.5 - 3 / 16) / (1 - 3 / 16))
        with (out / "disagreements.csv").open(encoding="utf-8") as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual([r["case_id"] for r in rows], ["case-0003", "case-0004"])
        self.assertNotIn("tracker", "".join(rows[0].keys()))
        with (out / "confusion_reviewers.csv").open(encoding="utf-8") as stream:
            table = {r[0]: r[1:] for r in csv.reader(stream)}
        self.assertEqual(table["unresolved"][-1], "2")
        self.assertEqual(table["total"][-1], "4")
        self.assertFalse(any(p.name.startswith("confusion_") and "tracker" in p.name for p in out.iterdir()))

    def test_tracker_comparison_after_adjudication(self):
        adjudication = self.root / "adj.csv"
        adjudication.write_text("case_id,label,rationale\ncase-0003,unresolved,competing sources\n"
                                "case-0004,unresolved,observation unknown\n", encoding="utf-8")
        key = self.root / "key.json"
        key.write_text(json.dumps([
            dict(case_id="case-0001", label="stable", reason=""),
            dict(case_id="case-0002", label="", reason="ambiguous_lineage"),
            dict(case_id="case-0003", label="grow", reason=""),
            dict(case_id="case-0004", label="dissolve", reason="")]), encoding="utf-8")
        out = self.root / "out"
        summary = merge(self.cases, self.a, self.b, out, adjudication=adjudication, answer_key=key)
        self.assertEqual(summary["final_label_counts"], {"stable": 1, "unresolved": 3})
        final = summary["vs_tracker"]["adjudicated"]
        self.assertEqual(final["all_reviewed"]["agreements"], 2)  # case-0001 and blank->unresolved
        self.assertEqual(final["eligible_subset"]["cases"], 3)
        self.assertEqual(final["eligible_subset"]["agreements"], 1)
        self.assertTrue((out / "confusion_adjudicated_vs_tracker.csv").exists())
        with (out / "merged.csv").open(encoding="utf-8") as stream:
            merged = {r["case_id"]: r for r in csv.DictReader(stream)}
        self.assertEqual(merged["case-0002"]["tracker_reason"], "ambiguous_lineage")

    def assertRejected(self, message, **kwargs):
        out = self.root / "rejected"
        with self.assertRaisesRegex(ValueError, message):
            merge(self.cases, kwargs.pop("first", self.a), kwargs.pop("second", self.b), out, **kwargs)
        self.assertFalse(out.exists(), "a failed check must write nothing")

    def test_rejects_duplicate_missing_and_extra_keys(self):
        labels = dict(zip(self.ids, ["stable"] * 4))
        dup = self.root / "dup.csv"
        write_form(dup, "reviewer_b", labels)
        with dup.open("a", encoding="utf-8", newline="") as stream:
            stream.write("case-0001,reviewer_b,stable,low,again\n")
        self.assertRejected("duplicate case_id", second=dup)
        missing = write_form(self.root / "missing.csv", "reviewer_b", dict(list(labels.items())[:3]))
        self.assertRejected("missing case_id", second=missing)
        extra = write_form(self.root / "extra.csv", "reviewer_b", {**labels, "case-9999": "stable"})
        self.assertRejected("not in cases.json", second=extra)

    def test_rejects_blank_or_invalid_cells_and_wrong_reviewer(self):
        labels = dict(zip(self.ids, ["stable"] * 4))
        bad = write_form(self.root / "bad.csv", "reviewer_b", labels, **{
            "case-0001": dict(human_label="birth"), "case-0002": dict(confidence=""),
            "case-0003": dict(rationale="  ")})
        with self.assertRaises(ValueError) as caught:
            merge(self.cases, self.a, bad, self.root / "x")
        for fragment in ("case-0001: label", "case-0002: confidence", "case-0003: blank rationale"):
            self.assertIn(fragment, str(caught.exception))
        self.assertRejected("expected 'reviewer_b'", second=write_form(self.root / "who.csv", "reviewer_a", labels))

    def test_rejects_same_form_twice_and_existing_output(self):
        self.assertRejected("byte-identical", second=self.a)
        out = self.root / "exists"
        out.mkdir()
        with self.assertRaises(FileExistsError):
            merge(self.cases, self.a, self.b, out)

    def test_adjudication_must_cover_exactly_the_disagreements(self):
        partial = self.root / "partial.csv"
        partial.write_text("case_id,label,rationale\ncase-0003,grow,reason\n", encoding="utf-8")
        self.assertRejected("missing case_id", adjudication=partial)
        extra = self.root / "extra-adj.csv"
        extra.write_text("case_id,label,rationale\ncase-0001,stable,r\ncase-0003,grow,r\n"
                         "case-0004,dissolve,r\n", encoding="utf-8")
        self.assertRejected("not in the disagreement list", adjudication=extra)

    def test_answer_key_must_match_cases(self):
        key = self.root / "key.json"
        key.write_text(json.dumps([dict(case_id=c, label="stable") for c in self.ids[:3]]), encoding="utf-8")
        self.assertRejected("missing case_id", answer_key=key)

    def test_kappa_undefined_for_one_shared_label(self):
        result = agreement([("unresolved", "unresolved")] * 3)
        self.assertEqual(result["raw_agreement"], 1.0)
        self.assertIsNone(result["cohen_kappa"])
        self.assertIn("undefined", result["kappa_note"])
        self.assertIn("'unresolved'", result["kappa_note"])

    def test_kappa_defined_when_only_one_rater_is_constant(self):
        # p_e = 2/4 * 4/4 = 0.5, p_o = 0.5 -> kappa 0, not undefined.
        result = agreement([("stable", "stable"), ("stable", "stable"),
                            ("grow", "stable"), ("merge", "stable")])
        self.assertAlmostEqual(result["chance_agreement"], 0.5)
        self.assertAlmostEqual(result["cohen_kappa"], 0.0)
        self.assertEqual(result["kappa_note"], "")

    def test_kappa_known_value_and_perfect_agreement(self):
        # Textbook 2x2: 20 yes/yes, 5 yes/no, 10 no/yes, 15 no/no -> kappa 0.4.
        pairs = ([("stable", "stable")] * 20 + [("stable", "unresolved")] * 5
                 + [("unresolved", "stable")] * 10 + [("unresolved", "unresolved")] * 15)
        self.assertAlmostEqual(agreement(pairs)["cohen_kappa"], 0.4)
        perfect = agreement([("stable", "stable"), ("merge", "merge"), ("unresolved", "unresolved")])
        self.assertAlmostEqual(perfect["cohen_kappa"], 1.0)

    def test_no_cases_reports_no_kappa(self):
        result = agreement([])
        self.assertIsNone(result["raw_agreement"])
        self.assertIsNone(result["cohen_kappa"])

    def test_ai_assistance_is_recorded_and_checked(self):
        summary = merge(self.cases, self.a, self.b, self.root / "ai", ai_assisted=("reviewer_b",))
        self.assertEqual(summary["ai_assisted_forms"], ["reviewer_b"])
        self.assertEqual(summary["agreement_kind"], "ai-assisted reviewer agreement")
        self.assertRejected("unknown reviewer", ai_assisted=("reviewer_c",))

    def test_strata_counted_from_tracker_label_or_reason(self):
        key = self.root / "key.json"
        key.write_text(json.dumps([
            dict(case_id="case-0001", label="stable", reason=""),
            dict(case_id="case-0002", label=None, reason="ambiguous_lineage"),
            dict(case_id="case-0003", label="", reason="ambiguous_lineage"),
            dict(case_id="case-0004", label="dissolve", reason="")]), encoding="utf-8")
        out = self.root / "strata"
        summary = merge(self.cases, self.a, self.b, out, answer_key=key)
        self.assertEqual(summary["cases_per_stratum"],
                         {"ambiguous_lineage": 2, "dissolve": 1, "stable": 1})
        self.assertEqual(summary["tracker_eligible_cases"], 2)
        # Every row is unresolved vs tracker for case-0002/3, so the reviewer tables include them.
        with (out / "confusion_reviewer_b_vs_tracker.csv").open(encoding="utf-8") as stream:
            table = {r[0]: r[1:] for r in csv.reader(stream)}
        self.assertEqual(table["total"][-1], "4")

    def test_purposive_sample_note_always_written(self):
        summary = merge(self.cases, self.a, self.b, self.root / "note")
        self.assertIn("purposive", summary["sample_note"])
        self.assertIn("not representative", summary["sample_note"])

    def test_focus_pairs_between_reviewers(self):
        summary = merge(self.cases, self.a, self.b, self.root / "focus")
        swaps = summary["focus_pairs"]["between_reviewers"]
        # case-0003 grow/merge and case-0004 unresolved/dissolve; no other disagreement.
        self.assertEqual(swaps, {"dissolve/unresolved": 1, "grow/merge": 1, "other_disagreements": 0})

    def test_focus_pairs_vs_tracker(self):
        adjudication = self.root / "adj.csv"
        adjudication.write_text("case_id,label,rationale\ncase-0003,unresolved,competing sources\n"
                                "case-0004,unresolved,observation unknown\n", encoding="utf-8")
        key = self.root / "key.json"
        key.write_text(json.dumps([
            dict(case_id="case-0001", label="stable", reason=""),
            dict(case_id="case-0002", label="", reason="ambiguous_lineage"),
            dict(case_id="case-0003", label="grow", reason=""),
            dict(case_id="case-0004", label="dissolve", reason="")]), encoding="utf-8")
        out = self.root / "focus"
        summary = merge(self.cases, self.a, self.b, out, adjudication=adjudication, answer_key=key)
        rows = {(r["form"], r["tracker_label"]): r
                for r in summary["focus_pairs"]["vs_tracker"]}
        self.assertEqual(rows[("reviewer_a", "grow")]["same"], 1)
        self.assertEqual(rows[("reviewer_b", "grow")]["swapped"], 1)
        self.assertEqual(rows[("reviewer_a", "dissolve")]["swapped"], 1)
        self.assertEqual(rows[("reviewer_b", "dissolve")]["same"], 1)
        self.assertEqual(rows[("adjudicated", "grow")]["other"], 1)  # grow -> unresolved
        self.assertEqual(rows[("adjudicated", "unresolved")]["same"], 1)
        self.assertEqual(rows[("reviewer_a", "merge")]["cases"], 0)
        with (out / "focus_pairs_vs_tracker.csv").open(encoding="utf-8") as stream:
            written = list(csv.DictReader(stream))
        self.assertEqual(len(written), 3 * 4)  # three forms x four tracker labels


if __name__ == "__main__":
    unittest.main()
