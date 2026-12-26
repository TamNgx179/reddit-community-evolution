"""Coverage and pairing regressions for frozen observation-stress forecasts."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from reddit_sna.evaluation.observation_stress_metrics import (
    MASK_CONDITIONS,
    MASK_RATES,
    MODELS,
    SEEDS,
    evaluate_stress,
    export_metrics,
    input_provenance,
    read_verified_rows,
    write_rows,
)
from reddit_sna.pipelines.study_preparation import seal, verified


def rows_for_test():
    cases = [
        dict(reference_id="r0", feature_month="2018-01", community_id=f"c{i}",
             label_month="2018-02", label_reference_id="r1")
        for i in range(3)
    ]
    initial = ["stable", "grow", ""]
    conditions = {("zero", 0, SEEDS[0]): initial}
    conditions.update({
        (kind, rate, seed): ["dissolve", "", "grow"] if rate == 0.15 else initial
        for kind in MASK_CONDITIONS for rate in MASK_RATES for seed in SEEDS
    })
    labels = [
        dict(case, condition=condition, mask_rate=rate, mask_seed=seed,
             status="resolved" if label else "unresolved", label=label)
        for (condition, rate, seed), case_labels in conditions.items()
        for case, label in zip(cases, case_labels)
    ]
    predictions = [
        dict(case, model=model, seed=seed, y_true=label, y_pred=label, fallback=0)
        for model in MODELS for seed in SEEDS
        for case, label in zip(cases, initial) if label
    ]
    return labels, predictions


class ObservationStressMetricsTest(unittest.TestCase):
    def test_reports_population_loss_gain_and_alternative_labels_separately(self):
        labels, predictions = rows_for_test()
        report = evaluate_stress(labels, predictions)
        zero, stress = report["coverage"][:2]
        self.assertEqual((zero["cases"], zero["condition_eligible"], zero["common_resolved"]), (3, 2, 1))
        self.assertEqual((stress["lost_eligibility"], stress["gained_without_predictions"],
                          stress["changed_resolved_label"]), (1, 1, 1))
        score_rows = {(row["mask_rate"], row["panel"]): row for row in report["scores"]}
        self.assertEqual(score_rows[0, "condition_eligible"]["masked_macro_f1"], 2 / 6)
        self.assertEqual(score_rows[0.15, "condition_eligible"]["zero_macro_f1"], 1 / 6)
        self.assertEqual(score_rows[0.15, "condition_eligible"]["masked_macro_f1"], 0)
        self.assertEqual(score_rows[0.30, "condition_eligible"]["n"], 2)
        self.assertEqual(score_rows[0.30, "common_resolved"]["n"], 1)
        self.assertEqual(predictions[0]["y_true"], "stable")

    def test_rejects_a_changed_source_key(self):
        labels, predictions = rows_for_test()
        labels[-1]["label_reference_id"] = "other"
        with self.assertRaisesRegex(ValueError, "Frozen case keys differ"):
            evaluate_stress(labels, predictions)

    def test_rejects_mismatched_frozen_truth(self):
        labels, predictions = rows_for_test()
        predictions[-1]["y_true"] = "stable"
        with self.assertRaisesRegex(ValueError, "Zero-mask label differs"):
            evaluate_stress(labels, predictions)

    def test_rejects_a_missing_prediction(self):
        labels, predictions = rows_for_test()
        with self.assertRaisesRegex(ValueError, "do not cover"):
            evaluate_stress(labels, predictions[:-1])

    def test_rejects_a_missing_mask_seed(self):
        labels, predictions = rows_for_test()
        labels = [row for row in labels if row["mask_seed"] != SEEDS[-1]]
        with self.assertRaisesRegex(ValueError, "Incomplete or unknown mask condition"):
            evaluate_stress(labels, predictions)

    def test_rejects_tampering_with_a_sealed_input(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            prediction_file = root / "predictions.csv"
            prediction_file.write_text("before", encoding="utf-8")
            manifest = seal(root, {"status": "complete", "stage": "evaluation"})
            provenance = input_provenance(prediction_file, "predictions.csv", "evaluation")
            self.assertEqual(provenance["sha256"], manifest["artifact_hashes"]["predictions.csv"])
            prediction_file.write_text("after", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "hash mismatch"):
                input_provenance(prediction_file, "predictions.csv", "evaluation")
            with self.assertRaisesRegex(ValueError, "changed after stage validation"):
                read_verified_rows(prediction_file, provenance)

    def test_export_seals_results_and_preserves_an_existing_run(self):
        labels, predictions = rows_for_test()
        with TemporaryDirectory() as directory:
            root = Path(directory)
            graph = root / "graph" / "case_conditions.csv"
            forecast = root / "forecast" / "predictions.csv"
            output = root / "metrics"
            for path, rows, stage in ((graph, labels, "observation-stress"),
                                      (forecast, predictions, "evaluation")):
                path.parent.mkdir()
                write_rows(path, rows)
                seal(path.parent, {"status": "complete", "stage": stage})
            export_metrics(graph, forecast, output)
            manifest = verified(output)
            self.assertEqual(manifest["stage"], "observation-stress-metrics")
            self.assertIn("coverage.csv", manifest["artifact_hashes"])
            with self.assertRaises(FileExistsError):
                export_metrics(graph, forecast, output)
            self.assertEqual(verified(output), manifest)


if __name__ == "__main__":
    unittest.main()
