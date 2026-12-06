"""Complete synthetic study with actual estimators and frozen month bootstrap."""
from __future__ import annotations

import contextlib
import io
import json
from pathlib import Path
import shutil
import tempfile
import unittest

import pandas as pd

from reddit_sna.pipelines import observation_history as study
from tests.unit.test_observation_history import sample


class ObservationStudyIntegrationTests(unittest.TestCase):
    def test_real_estimators_selection_freeze_package_and_metric_replay_on_synthetic_data(self):
        root=Path(__file__).resolve().parents[2]
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp)
            inputs=base/"inputs"
            inputs.mkdir()
            shutil.copyfile(root/"configs/observation_history_v1.json",inputs/"protocol.json")
            source=[sample("source",f"2016-{m:02d}",label) for m in range(1,13) for label in study.LABELS]
            study.write_csv(inputs/"source_training.csv",source)
            audit=dict(source_eligible=True,targets={c:dict(augmentation_available=True)
                                                    for c in study.COHORTS})
            (inputs/"input_audit.json").write_text(json.dumps(audit))
            for cohort in study.COHORTS:
                train=[sample(cohort,f"2016-{m:02d}",label) for m in range(1,13) for label in study.LABELS]
                final=[sample(cohort,f"2017-{m:02d}",label) for m in range(1,5) for label in study.LABELS]
                study.write_csv(inputs/f"{cohort}_training.csv",train)
                study.write_csv(inputs/f"{cohort}_features.csv",
                                [{k:v for k,v in r.items() if k!="label"} for r in final])
                study.write_csv(inputs/f"{cohort}_labels.csv",
                                [{**{k:r[k] for k in study.KEY_COLUMNS},"y_true":r["label"]} for r in final])
            (inputs/"SHA256SUMS.txt").write_text("".join(
                f"{study.digest_file(p)}  {p.name}\n" for p in sorted(inputs.iterdir())
                if p.name!="SHA256SUMS.txt"))
            results=base/"results"
            with contextlib.redirect_stdout(io.StringIO()):
                summary=study.run_study(inputs,results,root)
            self.assertEqual(summary["configuration_fits"],378)
            self.assertFalse(summary["primary_replaced"])
            logs=json.loads((results/"fit_log.json").read_text())
            self.assertTrue(all(r["latest_train_label"]<r["validation_month"] for r in logs))
            for cohort in study.COHORTS:
                for month in study.ORIGINS:
                    for regime in ("local","augmented"):
                        groups=[r for r in logs if r["cohort"]==cohort and r["validation_month"]==month
                                and r["model"].startswith(regime)]
                        self.assertEqual(len({r["training_sha256"] for r in groups}),1)
            unscored=pd.read_csv(results/"unscored_predictions.csv")
            self.assertNotIn("y_true",unscored.columns)
            self.assertEqual(set(unscored.seed),{42,43,44})
            self.assertEqual(set(unscored.model),set(study.CELLS))
            scores=pd.read_csv(results/"overall.csv")
            self.assertTrue(scores.n.eq(24).all())
            intervals=pd.read_csv(results/"paired_bootstrap.csv")
            self.assertTrue(intervals.draws.eq(2000).all())
            self.assertTrue(intervals.block_length_months.eq(3).all())
            decisions=pd.read_csv(results/"decisions.csv")
            self.assertIn("augmented_hgb41",set(decisions.comparator))
            bundle=base/"synthetic.zip"
            study.bundle(inputs,results,bundle)
            replay=study.replay(bundle,base/"replay",root)
            self.assertTrue(replay["all_match"])
            with self.assertRaises(FileExistsError):
                study.run_study(inputs,results,root)


if __name__=="__main__":
    unittest.main()
