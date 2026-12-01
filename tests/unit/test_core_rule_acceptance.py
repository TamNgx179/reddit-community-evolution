"""Synthetic validation and negative controls for the coordinator boundary."""
from __future__ import annotations

import copy
import csv
import io
import json
from pathlib import Path
import stat
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import pandas as pd

from reddit_sna.evaluation import core_rule_acceptance as core


def csv_bytes(rows):
    buffer = io.StringIO(newline="")
    writer = csv.DictWriter(buffer, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue().encode()


def zip_payload(path, payload):
    """Tests construct archives themselves, not by invoking the production packager."""
    files = dict(payload)
    files["SHA256SUMS.txt"] = "".join(
        f"{core.digest_bytes(value)}  {name}\n" for name, value in sorted(payload.items())).encode()
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as zipped:
        for name, value in files.items():
            zipped.writestr(name, value)
    return files


def fixture():
    """Two artificial cohorts, four months, all classes, three seeds. No Reddit data."""
    protocol = {"cohorts": {}, "exposure": {"status": "synthetic_test_only"}}
    payload, sources, rules, features = {}, [], [], []
    for cohort in ("synthetic-A", "synthetic-B"):
        local, labels, keys = [], [], []
        for month in ("2020-01", "2020-02", "2020-03", "2020-04"):
            for label in core.LABELS:
                row = dict(cohort=cohort, reference_id="synthetic-reference",
                           feature_month=month, community_id=label,
                           label_month=core.next_month(month), label_reference_id="synthetic-labels",
                           context_history_missing="1" if label == "grow" else "0",
                           history_missing="1", predecessor_count="0", available_through_month=month)
                local.append(row)
                key = {field: row[field] for field in core.ROW_KEY}
                keys.append({**key, "y_true": label})
                labels.append({**key, "label": label, "eligible": "1"})
                for seed in core.SEEDS:
                    chosen = core.NO_D_MODEL if label == "grow" else core.FULL_MODEL
                    for model in core.MODELS:
                        pred = ("dissolve" if
                                (model == core.FULL_MODEL and label == "grow") or
                                (model == core.NO_D_MODEL and label == "merge") or
                                (model == "hier_hgb_dynamic" and label in ("grow", "merge"))
                                else label)
                        values = [int(item == pred) for item in core.LABELS]
                        prediction = dict(**key, model=model, seed=str(seed), y_true=label,
                                          y_pred=pred, probabilities=json.dumps(values), window="final")
                        sources.append(prediction)
                        if model == chosen:
                            rules.append({**prediction, "model": core.RULE_MODEL,
                                          "source_model": chosen,
                                          "history_state": "history_zero" if chosen == core.NO_D_MODEL
                                          else "history_available"})
        features.extend(local)
        protocol["cohorts"][cohort] = dict(
            n_samples=24, months=[core.next_month(m) for m in
                                  ("2020-01", "2020-02", "2020-03", "2020-04")],
            reference_ids=["synthetic-reference"], label_reference_ids=["synthetic-labels"],
            class_support={label: 4 for label in core.LABELS},
            history_gate_counts={"0": 20, "1": 4})
        payload[f"{cohort}/features.csv"] = csv_bytes(local)
        payload[f"{cohort}/sample_keys.csv"] = csv_bytes(keys)
        payload[f"{cohort}/labels_status.csv"] = csv_bytes(labels)
    payload["protocol.json"] = core.json_bytes(protocol)
    payload["predictions_all_cohorts.csv"] = csv_bytes(sources)
    return payload, features, sources, rules


class CoreRuleAcceptanceTests(unittest.TestCase):
    def setUp(self):
        self.payload, self.features, self.sources, self.rules = fixture()
        self.index = {(core._key(row), row["model"], int(row["seed"])): row for row in self.sources}

    def test_csv_rejects_duplicate_or_empty_headers(self):
        for payload in (b"", b"a,a\n1,2\n", b"a,\n1,2\n"):
            with self.subTest(payload=payload), self.assertRaises(ValueError):
                core._csv(payload)

    def test_frozen_exact_inventory_and_true_label_validation(self):
        with patch.object(core, "PROTOCOL_SHA256", core.digest_bytes(self.payload["protocol.json"])):
            protocol, features, sources = core.validate_frozen(self.payload)
            self.assertEqual(len(features), 48)
            self.assertEqual(len(sources), 432)
            for change in ("seed", "truth", "reference", "window", "missing", "duplicate", "gate"):
                with self.subTest(change=change):
                    payload = dict(self.payload)
                    rows = copy.deepcopy(self.sources)
                    if change == "seed":
                        rows[0]["seed"] = "42.5"
                    elif change == "truth":
                        rows[0]["y_true"] = "dissolve"
                    elif change == "reference":
                        rows[0]["reference_id"] = "another-reference"
                    elif change == "window":
                        rows[0]["window"] = "selection"
                    elif change == "missing":
                        rows.pop()
                    elif change == "duplicate":
                        rows.append(rows[0])
                    else:
                        features = core._csv(payload["synthetic-A/features.csv"])
                        features[0]["context_history_missing"] = ""
                        payload["synthetic-A/features.csv"] = csv_bytes(features)
                    payload["predictions_all_cohorts.csv"] = csv_bytes(rows)
                    with self.assertRaises(ValueError):
                        core.validate_frozen(payload)

    def test_rule_only_and_combined_submission_audit(self):
        self.assertEqual(len(core.audit_submission(self.rules, self.features, self.index)), 144)
        combined = [*self.sources, *self.rules]
        self.assertEqual(len(core.audit_submission(combined, self.features, self.index)), 144)
        for rows in (self.rules[:-1], [*self.rules, self.rules[0]],
                     [*combined, self.sources[0]],
                     [{**self.rules[0], "reviewer_identity": "not_allowed"}, *self.rules[1:]],
                     [{**self.rules[0], "model": "unlocked_model"}, *self.rules[1:]]):
            with self.assertRaises(ValueError):
                core.audit_submission(rows, self.features, self.index)

    def test_route_and_probability_negative_controls(self):
        for change in ("wrong_source", "wrong_state", "truth", "vector", "bad_probability"):
            with self.subTest(change=change):
                rows = copy.deepcopy(self.rules)
                if change == "wrong_source":
                    rows[0]["source_model"] = core.NO_D_MODEL
                elif change == "wrong_state":
                    rows[0]["history_state"] = "history_zero"
                elif change == "truth":
                    rows[0]["y_true"] = "unresolved"
                elif change == "vector":
                    values = [0.8 if i == 0 else 0.04 for i in range(6)]
                    rows[0]["probabilities"] = json.dumps(values)
                else:
                    rows[0]["probabilities"] = "[2, -1, 0, 0, 0, 0]"
                with self.assertRaises(ValueError):
                    core.audit_submission(rows, self.features, self.index)

    def test_probability_shape_finite_normalization_and_argmax(self):
        for values in ([1], [True, 0, 0, 0, 0, 0], [0]*6,
                       [float("nan"), 0, 0, 0, 0, 0],
                       [float("inf"), 0, 0, 0, 0, 0],
                       [0, 1, 0, 0, 0, 0]):
            with self.subTest(values=values), self.assertRaises(ValueError):
                core._probabilities({"y_pred": "stable", "probabilities": json.dumps(values)})

    def test_archive_checksum_and_pinned_digest(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "fixture.zip"
            written = zip_payload(path, {"safe/data.csv": b"example"})
            self.assertEqual(core.read_archive(path, core.digest_file(path)), written)
            with self.assertRaisesRegex(ValueError, "archive SHA"):
                core.read_archive(path, "0"*64)
            with zipfile.ZipFile(path, "w") as zipped:
                zipped.writestr("safe/data.csv", b"changed")
                zipped.writestr("SHA256SUMS.txt", written["SHA256SUMS.txt"])
            with self.assertRaisesRegex(ValueError, "payload SHA"):
                core.read_archive(path)

    def test_archive_forbidden_names_symlink_and_collision(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.zip"
            for name in ("../escape", "/absolute", "C:/drive", "a\\b", "a//b", "CON.txt", "a. /b"):
                with self.subTest(name=name):
                    zip_payload(path, {name: b"x"})
                    with self.assertRaises(ValueError):
                        core.read_archive(path)
            with zipfile.ZipFile(path, "w") as zipped:
                zipped.writestr("A.csv", b"x")
                zipped.writestr("a.csv", b"x")
            with self.assertRaisesRegex(ValueError, "colliding"):
                core.read_archive(path)
            with zipfile.ZipFile(path, "w") as zipped:
                link = zipfile.ZipInfo("link")
                link.create_system = 3
                link.external_attr = (stat.S_IFLNK | 0o777) << 16
                zipped.writestr(link, "../outside")
            with self.assertRaisesRegex(ValueError, "non-regular"):
                core.read_archive(path)

    def test_archive_inventory_and_resource_limit(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.zip"
            with zipfile.ZipFile(path, "w") as zipped:
                zipped.writestr("extra", b"not covered")
                zipped.writestr("SHA256SUMS.txt", b"")
            with self.assertRaisesRegex(ValueError, "exactly"):
                core.read_archive(path)
            zip_payload(path, {"data": b"12345"})
            with patch.object(core, "MAX_ARCHIVE_BYTES", 4), self.assertRaisesRegex(ValueError, "size"):
                core.read_archive(path)

    def _decision_fixture(self, low=0.01, reverse=False):
        rows = []
        for comparator in core.COMPARATORS:
            rows.append(dict(cohort="synthetic-A", model_a=comparator if reverse else core.RULE_MODEL,
                             model_b=core.RULE_MODEL if reverse else comparator,
                             delta_a_minus_b=-0.03 if reverse else 0.03,
                             ci_low=-0.05 if reverse else low,
                             ci_high=-low if reverse else 0.05))
        predictions = [dict(cohort="synthetic-A", model=model, seed=seed,
                            y_true="dissolve", y_pred="dissolve")
                       for model in (*core.COMPARATORS, core.RULE_MODEL) for seed in core.SEEDS]
        return {"paired_bootstrap": pd.DataFrame(rows)}, pd.DataFrame(predictions)

    def test_decisions_strict_zero_unavailable_and_one_seed_guard(self):
        tables, data = self._decision_fixture()
        decisions, diagnostics = core.decision_tables(tables, data)
        self.assertTrue(decisions.decision.eq("pass").all())
        self.assertTrue(diagnostics.dissolve_false_alarm.eq(0).all())
        tables, data = self._decision_fixture(low=0)
        decisions, _ = core.decision_tables(tables, data)
        self.assertTrue(decisions.decision.eq("fail").all())
        tables, data = self._decision_fixture(low=None)
        decisions, _ = core.decision_tables(tables, data)
        self.assertTrue(decisions.decision.eq("unavailable").all())
        tables, data = self._decision_fixture()
        data.loc[(data.model == core.RULE_MODEL) & (data.seed == 44), "y_pred"] = "grow"
        decisions, _ = core.decision_tables(tables, data)
        self.assertTrue(decisions.decision.eq("fail").all())
        self.assertFalse(decisions.dissolve_guard_all_seeds.any())

    def test_reverse_interval_uses_negated_swapped_endpoints(self):
        tables, data = self._decision_fixture(reverse=True)
        decisions, _ = core.decision_tables(tables, data)
        self.assertEqual(list(decisions.delta_rule_minus_comparator), [0.03]*2)
        self.assertEqual(list(decisions.ci_low), [0.01]*2)
        self.assertEqual(list(decisions.ci_high), [0.05]*2)
        self.assertTrue(decisions.decision.eq("pass").all())

    def test_existing_destination_is_never_overwritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "existing"
            dest.mkdir()
            marker = dest / "user.txt"
            marker.write_text("keep", encoding="utf-8")
            with self.assertRaises(FileExistsError):
                core.evaluate(Path(tmp), Path("missing"), Path("missing"), "bad",
                              Path("missing"), Path("missing"), dest)
            self.assertEqual(marker.read_text(), "keep")

    def test_lock_hash_code_and_runtime_drift(self):
        root = Path(__file__).resolve().parents[2]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "lock.json"
            valid = dict(source_sha256=core.source_lock(root), runtime=core.runtime_versions(),
                         source_hash_mode="utf8_bytes_crlf_to_lf",
                         archive_sha256=core.ARCHIVE_SHA256, protocol_sha256=core.PROTOCOL_SHA256)
            path.write_bytes(core.json_bytes(valid))
            self.assertEqual(core.verify_lock(root, path, core.digest_file(path)), valid)
            with self.assertRaisesRegex(ValueError, "lock SHA"):
                core.verify_lock(root, path, "0"*64)
            for field in ("source_sha256", "runtime", "archive_sha256", "protocol_sha256"):
                changed = {**valid, field: {}}
                path.write_bytes(core.json_bytes(changed))
                with self.subTest(field=field), self.assertRaisesRegex(ValueError, "drift"):
                    core.verify_lock(root, path, core.digest_file(path))


if __name__ == "__main__":
    unittest.main()
