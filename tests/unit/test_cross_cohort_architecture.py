"""Checks for the frozen cross-cohort replay entry point."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from reddit_sna.evaluation.components import definitions
from scripts.replay_cross_cohort_architecture import SEEDS, pair_predictions, read_verified, split_samples


def sample(month, label_month, cid):
    fields = dict.fromkeys(definitions()["full"]["fields"], "1")
    return dict(fields, reference_id="graph", feature_month=month, community_id=cid,
                label_month=label_month, label_reference_id="labels", label="grow")


def stored(sample):
    return [dict(sample, model=model, seed=str(seed), y_true=sample["label"],
                 y_pred="grow", fallback="0")
            for model in ("hier_lr_dynamic", "hier_hgb_dynamic") for seed in SEEDS]


class FrozenReplayTests(unittest.TestCase):
    def test_exact_split_and_pair(self):
        train = sample("2017-11", "2017-12", "t")
        final = sample("2017-12", "2018-01", "f")
        self.assertEqual(split_samples([train], [train, final], "2018-01", 1), [final])
        self.assertEqual(len(pair_predictions([final], stored(final))), 6)

    def test_reject_future_row_in_development(self):
        train = sample("2017-11", "2017-12", "t")
        final = sample("2017-12", "2018-01", "f")
        with self.assertRaisesRegex(ValueError, "chronological prefix"):
            split_samples([train, final], [train, final], "2018-01", 1)

    def test_reject_missing_duplicate_and_mismatched_predictions(self):
        final = sample("2017-12", "2018-01", "f")
        predictions = stored(final)
        cases = [
            (predictions[:-1], "Missing frozen predictions"),
            (predictions + predictions[:1], "Duplicate prediction"),
            ([dict(predictions[0], y_true="merge"), *predictions[1:]], "mismatched sample"),
            ([dict(predictions[0], community_id="wrong"), *predictions[1:]], "mismatched sample"),
        ]
        for rows, error in cases:
            with self.subTest(error=error), self.assertRaisesRegex(ValueError, error):
                pair_predictions([final], rows)

    def test_reject_tampered_csv(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "input.csv"
            path.write_bytes(b"label\ngrow\n")
            rows, digest = read_verified(path)
            self.assertEqual(rows, [{"label": "grow"}])
            path.write_bytes(b"label\nmerge\n")
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                read_verified(path, digest)


if __name__ == "__main__":
    unittest.main()
