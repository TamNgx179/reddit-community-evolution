"""Real estimators over synthetic inputs exercise locks, scoring and replay."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from threadpoolctl import threadpool_limits

from reddit_sna.evaluation.core_rule_acceptance import json_bytes
from reddit_sna.models.activity_forecast import fit_activity_model
from reddit_sna.pipelines import transfer_budget as study
from reddit_sna.pipelines.observation_history import write_csv, predict
from tests.unit.test_observation_history import sample

ROOT=Path(__file__).resolve().parents[2]


def synthetic_prepared(path):
    """Build labelled synthetic fixture data, never a fake official corpus bundle."""
    path.mkdir()
    inputs=path/"inputs"
    inputs.mkdir()
    (path/"prior").mkdir()
    settings=dict(lr=dict(estimator="lr",C=1.,class_weight="balanced",transform="standard"),
        hgb=dict(estimator="hgb",max_leaf_nodes=7,min_samples_leaf=5,class_weight="balanced"))
    (inputs/"protocol.json").write_bytes(json_bytes(dict(settings=settings)))
    source=[sample("source",f"2016-{m:02d}",label) for m in range(1,12) for label in study.LABELS]
    write_csv(inputs/"source_training.csv",source)
    for cohort in study.COHORTS:
        local=[sample(cohort,f"2016-{m:02d}",label) for m in range(1,12) for label in study.LABELS]
        features=[sample(cohort,month,label) for month in ("2016-12","2017-01","2017-02") for label in study.LABELS]
        write_csv(inputs/f"{cohort}_training.csv",local)
        write_csv(inputs/f"{cohort}_features.csv",[{k:v for k,v in r.items() if k!="label"} for r in features])
        write_csv(inputs/f"{cohort}_labels.csv",[{**r,"y_true":r["label"]} for r in features])
    study.seal(inputs)
    final,development,headlines=[],[],[]
    for cohort in study.COHORTS:
        features=[sample(cohort,month,label) for month in ("2016-12","2017-01","2017-02") for label in study.LABELS]
        for model in study.ANCHORS:
            train=study.training_rows(inputs,cohort,"2017-01",model.split("_",1)[0])
            fitted=fit_activity_model(train,study.BASE_FIELDS,settings["lr" if model.endswith("lr37") else "hgb"],True,42)
            predictions=predict(fitted,features,cohort,model,42,include_truth=False)
            for seed in study.SEEDS:
                final.extend({**r,"seed":seed,"y_true":feature["label"]} for r,feature in zip(predictions,features))
            for month in study.ORIGINS:
                for seed in study.SEEDS:
                    for label in study.LABELS:
                        record=sample(cohort,f"2016-{int(month[-2:])-1:02d}",label)
                        development.append({**record,"cohort":cohort,"model":model,"seed":seed,
                            "window":"development","y_true":label,"y_pred":label,
                            "probabilities":json.dumps([float(y==label) for y in study.LABELS]),"fallback":0})
        # Synthetic fixed baseline rows validate alignment, not empirical model quality.
        for name in ("majority","persistence","flat_lr","static_hgb","dynamic_hgb"):
            for record in final:
                if record["cohort"]==cohort and record["model"]=="local_lr37":
                    headlines.append({**record,"model":"headline_"+name})
    write_csv(path/"prior/predictions.csv",final)
    write_csv(path/"prior/development_predictions.csv",development)
    write_csv(path/"headline_predictions.csv",headlines)
    (path/"prior/run_lock.json").write_bytes(json_bytes(dict(source_sha256=study.previous_source_hashes(ROOT),runtime=study.runtime())))
    (path/"protocol.json").write_bytes(json_bytes(study.PROTOCOL))
    study.seal(path)
    study.verify_prepared(path)


class TransferBudgetIntegrationTests(unittest.TestCase):
    def test_synthetic_fixed_study_preflight_freeze_package_and_metric_replay(self):
        # Only the runtime declaration is adapted for portable synthetic CI.
        # Production run_study still enforces its exact frozen reference runtime.
        with tempfile.TemporaryDirectory() as temp,threadpool_limits(limits=1),patch.object(study,"RUNTIME",study.runtime()):
            temp=Path(temp)
            inputs=temp/"prepared"
            synthetic_prepared(inputs)
            output=temp/"results"
            result=study.run_study(inputs,output,ROOT)
            self.assertEqual(result["configuration_fits"],218)
            self.assertEqual(result["new_configuration_fits"],210)
            self.assertFalse(result["primary_replaced"])
            self.assertTrue(all(r["selected"]=="local_lr37" for r in result["selected"]))
            fits=json.loads((output/"fit_log.json").read_text())
            self.assertEqual(len(fits),210)
            self.assertTrue(all(r["latest_train_label"]<r["validation_month"] for r in fits))
            self.assertTrue((output/"prediction_freeze.json").exists())
            self.assertNotIn('y_true',(output/"unscored_predictions.csv").read_text().splitlines()[0].split(','))
            bundle=temp/"study.zip"
            study.package(inputs,output,bundle)
            payload=study.read_archive(bundle)
            self.assertTrue(all(not any(term in name for term in ("reviewer","answer_key",".pkl")) for name in payload))
            self.assertTrue(study.replay(bundle,temp/"replay",ROOT)["all_match"])
            with self.assertRaises(FileExistsError):
                study.run_study(inputs,output,ROOT)
            changed=copy.deepcopy(study.RUNTIME)
            changed["sklearn"]="invalid"
            with patch.object(study,"RUNTIME",changed),self.assertRaises(ValueError):
                study.run_study(inputs,temp/"wrong-runtime",ROOT)
            source=json.loads((inputs/"prior/run_lock.json").read_text())
            source["source_sha256"]={}
            (inputs/"prior/run_lock.json").write_bytes(json_bytes(source))
            study.seal(inputs)
            with self.assertRaises(ValueError):
                study.run_study(inputs,temp/"changed-source",ROOT)


if __name__=="__main__":
    unittest.main()
