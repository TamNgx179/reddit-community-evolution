"""Synthetic boundary controls for observation-aware temporal studies."""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np

from reddit_sna.features.observation_history import (
    BASE_FIELDS, EXTENDED_FIELDS, INTERACTION_FIELDS, INTERACTION_BASES, extend_history,
)
from reddit_sna.models.activity_forecast import fit_activity_model, predict_activity_model
from reddit_sna.pipelines import observation_history as study


def sample(cohort, month, label, index=0):
    row = {field:str(.1 * (study.LABELS.index(label)+1)) for field in BASE_FIELDS}
    row.update(reference_id="synthetic-"+cohort, feature_month=month,
               community_id=f"{label}-{index}", label_month=study.next_month(month),
               available_through_month=month, label=label,
               context_history_missing=str(study.LABELS.index(label)%2),
               previous_reply_missing="1",history_missing="1",predecessor_count="0",
               source_dataset=cohort)
    row["label_reference_id"] = hashlib.sha256(json.dumps(
        dict(reference=row["reference_id"],**study.TRACKER),sort_keys=True).encode()).hexdigest()
    return row


def selection_fixture(regime="local"):
    rows=[]
    models=[regime+"_lr41",regime+"_lr37",regime+"_hgb37"]
    if regime=="augmented":
        models.append("augmented_hgb41")
    for model in models:
        for seed in study.SEEDS:
            for label in study.LABELS:
                row=sample("A","2016-07",label)
                pred=label
                if model.endswith("37") and label in ("grow","merge"):
                    pred="dissolve"
                rows.append({**row,"cohort":"A","model":model,"seed":seed,
                             "window":"development","y_true":label,"y_pred":pred,"fallback":0})
    return rows


class ObservationHistoryTests(unittest.TestCase):
    def test_four_interactions_preserve_original_values_and_labels_do_not_enter(self):
        row=sample("A","2016-07","grow")
        result=extend_history(row)
        self.assertEqual(len(BASE_FIELDS),37)
        self.assertEqual(len(EXTENDED_FIELDS),41)
        for field in BASE_FIELDS:
            self.assertEqual(result[field],row[field])
        expected=[float(row[f]) for f in INTERACTION_BASES]
        self.assertEqual([result[f] for f in INTERACTION_FIELDS],expected)
        changed=extend_history({**row,"label":"merge","future_records":10000,"y_true":"split"})
        self.assertEqual([changed[f] for f in INTERACTION_FIELDS],expected)
        row["context_history_missing"]="0"
        self.assertEqual([extend_history(row)[f] for f in INTERACTION_FIELDS],[0.]*4)

    def test_invalid_binary_and_nonfinite_inputs_stop(self):
        for value in ("",None,"NaN","2",True,float("inf")):
            with self.subTest(value=value),self.assertRaises(ValueError):
                extend_history({**sample("A","2016-07","grow"),"context_history_missing":value})
        with self.assertRaises(ValueError):
            extend_history({**sample("A","2016-07","grow"),"density":"NaN"})
        with self.assertRaises(ValueError):
            extend_history({})

    def test_references_duplicates_target_and_availability_are_validated(self):
        row=sample("A","2016-07","grow")
        study.validate_rows([row])
        for rows in ([row,row],[{**row,"label_reference_id":"changed"}],
                     [{**row,"label_month":"2016-09"}],
                     [{**row,"available_through_month":"2017-01"}],
                     [{**row,"label":"unresolved"}]):
            with self.assertRaises(ValueError):
                study.validate_rows(rows)

    def test_all_sources_filtered_before_each_fold_and_final_fit(self):
        local=[sample("A",m,"grow") for m in ("2016-05","2016-06","2016-12","2017-01")]
        source=[sample("S",m,"split") for m in ("2015-06","2016-06","2016-12","2017-02")]
        rows=study.fold_training(local,source,"2016-07","augmented")
        self.assertTrue(all(r["label_month"]<"2016-07" for r in rows))
        self.assertEqual(len(rows),2)
        self.assertEqual(len(study.fold_training(local,source,"2017-01","augmented")),4)
        modified=[{**r,"label":"merge"} if r["label_month"]>="2016-07" else r for r in source]
        self.assertEqual(rows,study.fold_training(local,modified,"2016-07","augmented"))
        with self.assertRaises(ValueError):
            study.fold_training(local,local,"2017-01","augmented")

    def test_configuration_inventory_and_model_fields_are_fixed(self):
        root=Path(__file__).resolve().parents[2]
        config=study.load_config(root/"configs/observation_history_v1.json")
        self.assertEqual(len(study.CELLS),9)
        self.assertEqual(len(study.cell_definition("local_lr31",config)[0]),31)
        self.assertEqual(len(study.cell_definition("local_lr28",config)[0]),28)
        self.assertEqual(len(study.cell_definition("augmented_hgb41",config)[0]),41)
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/"config.json"
            for field,value in (("cells",["new_model"]),("seeds",[42]),("cutoff","2018-01"),
                                ("maximum_configuration_fits",10000),("source",{})):
                path.write_text(json.dumps({**config,field:value}))
                with self.subTest(field=field),self.assertRaises(ValueError):
                    study.load_config(path)

    def test_selection_success_tie_and_rare_support_fallback(self):
        rows=selection_fixture()
        self.assertTrue(study.choose_candidate(rows,"A","local")["eligible"])
        for row in rows:
            row["y_pred"]=row["y_true"]
        self.assertEqual(study.choose_candidate(rows,"A","local")["selected"],"local_lr37")
        rows=[r for r in selection_fixture() if r["y_true"] not in ("grow","merge")]
        self.assertEqual(study.choose_candidate(rows,"A","local")["reason"],"insufficient_support")

    def test_selection_cannot_use_final_data_unmatched_keys_or_extra_seeds(self):
        rows=selection_fixture()
        for changed in ([{**rows[0],"window":"final"},*rows[1:]],rows[:-1],
                        [*rows,rows[0]],[{**rows[0],"seed":99},*rows[1:]]):
            with self.subTest(),self.assertRaises(ValueError):
                study.choose_candidate(changed,"A","local")

    def test_one_seed_dissolve_error_blocks_an_apparent_f1_gain(self):
        rows=selection_fixture()
        for row in rows:
            if row["model"]=="local_lr41" and row["seed"]==44 and row["y_true"]=="dissolve":
                row["y_pred"]="grow"
        result=study.choose_candidate(rows,"A","local")
        self.assertFalse(result["eligible"])
        self.assertEqual(result["selected"],"local_lr37")

    def test_augmented_candidate_must_match_same_data_hgb41(self):
        rows=selection_fixture("augmented")
        self.assertTrue(study.choose_candidate(rows,"A","augmented")["eligible"])
        for row in rows:
            if row["model"]=="augmented_lr41" and row["y_true"]=="stable":
                row["y_pred"]="dissolve"
        self.assertFalse(study.choose_candidate(rows,"A","augmented")["eligible"])

    def test_absent_training_class_has_zero_probability(self):
        rows=[sample("A","2016-01",label) for label in ("dissolve","grow","grow")]
        config=study.load_config(Path(__file__).resolve().parents[2]/"configs/observation_history_v1.json")
        fitted=fit_activity_model([extend_history(r) for r in rows],BASE_FIELDS,
                                  config["settings"]["lr"],True,42)
        labels,probs,_=predict_activity_model(fitted,[extend_history(rows[0])])
        self.assertEqual(probs[0][study.LABELS.index("split")],0.)
        self.assertTrue(np.isclose(sum(probs[0]),1))

    def test_inventory_and_existing_output_guard(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/"a.csv").write_text("synthetic")
            (root/"SHA256SUMS.txt").write_text(study.digest_file(root/"a.csv")+"  a.csv\n")
            study.verify_inventory(root)
            (root/"a.csv").write_text("changed")
            with self.assertRaises(ValueError):
                study.verify_inventory(root)
            with self.assertRaises(ValueError):
                study.run_study(root,root,root)

    def test_missing_month_semantics_is_explicitly_unavailable(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                study.semantic_inventory(Path(tmp),{"input_month_manifests":{}})
            with self.assertRaises(ValueError):
                study.semantic_inventory(Path(tmp),{"input_month_manifests":{"2016-01":"bad"}})

    def test_frozen_manifest_selects_consuming_attempt_instead_of_attempt_one(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            first=root/"stages/month-2016-04/attempt-001"
            second=root/"stages/month-2016-04/attempt-900"
            first.mkdir(parents=True)
            second.mkdir()
            (first/"complete.json").write_text('{"status":"failed"}')
            (second/"complete.json").write_text('{"status":"complete"}')
            self.assertEqual(study.resolve_month(root,"2016-04",study.digest_file(second/"complete.json")),second)
            with self.assertRaises(ValueError):
                study.resolve_month(root,"2016-04","unknown")


if __name__=="__main__":
    unittest.main()
