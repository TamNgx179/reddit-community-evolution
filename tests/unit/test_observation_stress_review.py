"""The stress panel links evidence within a case while withholding machine answers."""

import csv
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from reddit_sna.reporting.observation_stress_review import (
    prepare_observation_stress_review,
    validate_reviewer_cases,
)


def fixture():
    source_groups, target_groups, source_edges, target_edges, rows = {}, {}, [], [], []
    for index in range(16):
        first, second, newcomer = (f"raw-person-{index}-{suffix}" for suffix in ("a", "b", "c"))
        group = f"raw-community-{index}"
        source_groups[group] = {first, second}
        target_groups[f"new-{index}"] = {first, second, newcomer}
        source_edges.append((first, second, 3))
        target_edges.append((first, newcomer, 2))
        retained = index % 2
        if retained:
            target_edges.append((first, second, 1))
        keys = dict(reference_id="private-source", feature_month="2018-01", community_id=group,
                    label_month="2018-02", label_reference_id="private-label", status="resolved")
        rows.extend((
            dict(keys, condition="zero", mask_rate="0.00", mask_seed=42, label="stable",
                 retained_internal_edges=1),
            dict(keys, condition="reclustered", mask_rate="0.30", mask_seed=43,
                 label="grow" if index % 4 < 2 else "stable", retained_internal_edges=retained),
        ))

    def load_snapshot(month, rate, seed):
        if (month, rate) == ("2018-01", 0.0):
            return source_groups, source_edges
        if (month, rate, seed) == ("2018-02", 0.30, 43):
            return target_groups, target_edges
        raise AssertionError("Requested an unexpected snapshot")

    return rows, load_snapshot


class ObservationStressReviewTests(unittest.TestCase):
    def prepare(self, base, rows=None):
        fixture_rows, loader = fixture()
        return prepare_observation_stress_review(
            fixture_rows if rows is None else rows, loader, base, token_key=b"r" * 32,
            mask_seed=43, sampling_seed=23,
        )

    def test_blank_review_archives_and_reproducible_private_key(self):
        with TemporaryDirectory() as temporary:
            output = Path(temporary) / "one"
            replay = Path(temporary) / "two"
            manifest = self.prepare(output)
            self.prepare(replay, list(reversed(fixture()[0])))
            self.assertEqual(manifest["status"], "prepared_pending_annotation")
            self.assertEqual([cell["selected"] for cell in manifest["strata"]], [3] * 4)
            for reviewer in ("reviewer_a", "reviewer_b"):
                name = f"{reviewer}.zip"
                self.assertEqual((output / name).read_bytes(), (replay / name).read_bytes())
                with ZipFile(output / name) as archive:
                    self.assertEqual(set(archive.namelist()), {"cases.json", "annotations.csv", "README.md"})
                    payload = archive.read("cases.json")
                    self.assertNotIn(b"raw-person", payload)
                    self.assertNotIn(b"raw-community", payload)
                    self.assertNotIn(b"private-label", payload)
                    cases = json.loads(payload)
                    validate_reviewer_cases(cases)
                    forms = list(csv.DictReader(io.StringIO(archive.read("annotations.csv").decode())))
                    self.assertEqual([row["case_id"] for row in forms], [case["case_id"] for case in cases])
                    self.assertEqual({row["reviewer"] for row in forms}, {reviewer})
                    self.assertTrue(all(not row[key] for row in forms
                                        for key in ("human_label", "confidence", "rationale")))
                    for case in cases:
                        self.assertTrue(set(case["source_groups"]["source-0"])
                                        .issubset(case["target_groups"]["target-0"]))
            key_path = Path("coordinator/answer_key.json")
            self.assertEqual((output / key_path).read_bytes(), (replay / key_path).read_bytes())
            key = json.loads((output / key_path).read_text())
            self.assertEqual({entry["case_id"] for entry in key}, {row["case_id"] for row in forms})

    def test_fail_on_unpaired_keys_or_graph_change_before_export(self):
        with TemporaryDirectory() as temporary:
            output = Path(temporary) / "review"
            rows, _ = fixture()
            with self.assertRaisesRegex(ValueError, "identical"):
                self.prepare(output, rows[1:])
            self.assertFalse(output.exists())
            for row in rows:
                if row["condition"] == "reclustered":
                    row["retained_internal_edges"] = 9
            with self.assertRaisesRegex(ValueError, "retain"):
                self.prepare(output, rows)
            self.assertFalse(output.exists())

    def test_empty_strata_are_reported_and_slots_are_redistributed(self):
        with TemporaryDirectory() as temporary:
            rows, _ = fixture()
            masked = {row["community_id"]: row["label"] for row in rows if row["condition"] != "zero"}
            for row in rows:
                if row["condition"] == "zero":
                    row["label"] = masked[row["community_id"]]
            manifest = self.prepare(Path(temporary) / "review", rows)
            self.assertEqual([cell["available"] for cell in manifest["strata"]], [0, 0, 8, 8])
            self.assertEqual([cell["selected"] for cell in manifest["strata"]], [0, 0, 6, 6])

    def test_reject_private_fields_and_raw_people(self):
        with TemporaryDirectory() as temporary:
            output = Path(temporary) / "review"
            self.prepare(output)
            with ZipFile(output / "reviewer_a.zip") as archive:
                cases = json.loads(archive.read("cases.json"))
            cases[0]["tracker_label"] = "stable"
            with self.assertRaisesRegex(ValueError, "unexpected fields"):
                validate_reviewer_cases(cases)
            del cases[0]["tracker_label"]
            cases[0]["source_groups"]["source-0"][0] = "raw-user"
            with self.assertRaisesRegex(ValueError, "unaliased person"):
                validate_reviewer_cases(cases)
