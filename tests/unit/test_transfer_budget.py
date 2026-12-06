"""Synthetic negative controls for source budgets, scaling and OOF selection."""
import copy
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np
import pandas as pd

from reddit_sna.features.observation_history import BASE_FIELDS
from reddit_sna.models.activity_forecast import fit_activity_model, predict_activity_model
from reddit_sna.models.transfer_budget import head_weights, fit_transfer_model, CELLS
from reddit_sna.pipelines import transfer_budget as study
from tests.unit.test_observation_history import sample


def row(label, index=0, domain="target"):
    result = sample(domain,"2016-06",label,index)
    result["training_domain"] = domain
    return result


def selection_rows():
    result = []
    for model in (study.CANDIDATE,*study.COMPARATORS):
        for seed in study.SEEDS:
            for label in study.LABELS:
                item = row(label)
                guessed = label if model==study.CANDIDATE else "dissolve"
                result.append({**item,"cohort":study.COHORTS[0],"model":model,"seed":seed,
                               "window":"development","y_true":label,"y_pred":guessed,"fallback":0})
    return result


class TransferBudgetTests(unittest.TestCase):
    def test_class_domain_and_target_total_mass_are_conserved(self):
        labels = ["merge"]*12+["grow"]*4
        domains = ["source"]*10+["target"]*2+["source"]*2+["target"]*2
        weights,audit = head_weights(labels,domains,"domain")
        self.assertAlmostEqual(weights.sum(),4)
        self.assertEqual(audit["target_n"],4)
        for group in audit["groups"]:
            self.assertAlmostEqual(group["mass"],1.)
        pooled,other = head_weights(labels,domains,"pooled")
        self.assertAlmostEqual(pooled.sum(),weights.sum())
        selected=lambda values:next(g["mass"] for g in values["groups"] if g["label"]=="merge" and g["domain"]=="source")
        self.assertNotEqual(selected(audit),selected(other))

    def test_source_only_class_is_explicit_and_keeps_mass(self):
        weights,audit = head_weights(["grow","split","split"],["target","source","source"],"domain")
        split = next(g for g in audit["groups"] if g["label"]=="split")
        self.assertTrue(split["source_only"])
        self.assertAlmostEqual(split["mass"],.5)
        self.assertTrue((weights>0).all())

    def test_invalid_empty_unaligned_domains_and_zero_target_stop(self):
        for labels,domains,policy in (([],[],"domain"),(["grow"],[],"domain"),
                (["grow"],["source"],"domain"),(["grow"],["unknown"],"domain"),
                (["grow"],["target"],"adaptive")):
            with self.subTest(labels=labels,domains=domains,policy=policy),self.assertRaises(ValueError):
                head_weights(labels,domains,policy)

    def test_loss_only_and_scaler_effects_are_separate_without_double_balance(self):
        rows = [row(label,i) for label in study.LABELS for i in range(2)]
        rows += [row(label,i,"source") for label in study.LABELS for i in range(10)]
        for record in rows:
            if record["training_domain"]=="source":
                record["size"] = "10000"
        loss = fit_transfer_model(rows,BASE_FIELDS,"domain_budget_lr")
        scaled = fit_transfer_model(rows,BASE_FIELDS,"domain_budget_scaled_lr")
        for head in ("gate","conditional"):
            a,b = loss["weight_audit"][head],scaled["weight_audit"][head]
            self.assertEqual(a["weights_sha256"],b["weights_sha256"])
            self.assertFalse(a["weighted_scaler"])
            self.assertTrue(b["weighted_scaler"])
            self.assertFalse(np.allclose(a["scaler_mean"],b["scaler_mean"]))
            self.assertIsNone(scaled[head].named_steps["logisticregression"].class_weight)

    def test_pooled_manual_weights_match_original_when_all_rows_are_target(self):
        rows = [row(label,i) for label in study.LABELS for i in range(study.LABELS.index(label)+1)]
        settings = dict(estimator="lr",C=1.,class_weight="balanced",transform="standard")
        original = fit_activity_model(rows,BASE_FIELDS,settings,True,42)
        manual = fit_transfer_model(rows,BASE_FIELDS,"pooled_budget_lr",42)
        first = predict_activity_model(original,rows)
        second = predict_activity_model(manual,rows)
        self.assertEqual(first[0],second[0])
        np.testing.assert_allclose(first[1],second[1],rtol=0,atol=1e-12)

    def test_one_class_empty_conditional_and_missing_class_are_explicit(self):
        fitted = fit_transfer_model([row("dissolve")],BASE_FIELDS,"domain_budget_lr")
        self.assertIsNone(fitted["conditional"])
        self.assertEqual(predict_activity_model(fitted,[row("dissolve")])[0],["dissolve"])
        fitted = fit_transfer_model([row("dissolve"),row("grow")],BASE_FIELDS,"domain_budget_lr")
        _,probabilities,_ = predict_activity_model(fitted,[row("merge")])
        self.assertEqual(probabilities[0][study.LABELS.index("merge")],0.)
        with self.assertRaises(ValueError):
            fit_transfer_model([row("dissolve"),row("grow",domain="source")],BASE_FIELDS,"domain_budget_lr")

    def test_model_inventory_and_finite_features_are_enforced(self):
        with self.assertRaises(ValueError):
            fit_transfer_model([row("grow")],BASE_FIELDS,"new_model")
        changed = row("grow")
        changed["size"] = "nan"
        with self.assertRaises(ValueError):
            fit_transfer_model([changed],BASE_FIELDS,CELLS[0])

    def test_training_cutoffs_and_domain_assignment_preserve_keys(self):
        from reddit_sna.pipelines.observation_history import write_csv
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            target = [row("grow"),{**row("merge"),"label_month":"2016-08","feature_month":"2016-07","available_through_month":"2016-07"}]
            source = [row("grow",domain="source"),{**row("merge",domain="source"),"label_month":"2017-01","feature_month":"2016-12","available_through_month":"2016-12"}]
            write_csv(path/f"{study.COHORTS[0]}_training.csv",target)
            write_csv(path/"source_training.csv",source)
            train = study.training_rows(path,study.COHORTS[0],"2016-08")
            self.assertEqual(len(train),2)
            self.assertEqual({r["training_domain"] for r in train},{"source","target"})
            self.assertTrue(all(r["label_month"]<"2016-08" for r in train))

    def test_selection_strict_success_tie_and_one_seed_error_guard(self):
        records = selection_rows()
        self.assertTrue(study.choose_candidate(records,study.COHORTS[0])["eligible"])
        changed = copy.deepcopy(records)
        for record in changed:
            if record["model"]=="pooled_budget_lr":
                record["y_pred"] = record["y_true"]
        result = study.choose_candidate(changed,study.COHORTS[0])
        self.assertFalse(result["eligible"])
        self.assertEqual(result["selected"],"local_lr37")
        changed = copy.deepcopy(records)
        next(r for r in changed if r["model"]==study.CANDIDATE and r["seed"]==43 and r["y_true"]=="dissolve")["y_pred"]="grow"
        self.assertFalse(study.choose_candidate(changed,study.COHORTS[0])["eligible"])

    def test_selection_rejects_final_duplicate_mismatch_and_unknown_seed(self):
        original = selection_rows()
        for field,value in (("window","final"),("seed",99),("label_month","2017-01")):
            changed = copy.deepcopy(original)
            changed[0][field] = value
            with self.assertRaises(ValueError):
                study.choose_candidate(changed,study.COHORTS[0])
        with self.assertRaises(ValueError):
            study.choose_candidate(original+[original[0]],study.COHORTS[0])
        changed = copy.deepcopy(original)
        next(r for r in changed if r["model"]=="pooled_budget_lr")["y_true"]="merge"
        with self.assertRaises(ValueError):
            study.choose_candidate(changed,study.COHORTS[0])

    def test_missing_rare_support_or_comparator_cannot_promote(self):
        records = [r for r in selection_rows() if r["y_true"]!="grow"]
        self.assertEqual(study.choose_candidate(records,study.COHORTS[0])["reason"],"insufficient_support")
        records = [r for r in selection_rows() if r["model"]!="domain_budget_hgb"]
        self.assertFalse(study.choose_candidate(records,study.COHORTS[0])["eligible"])

    def test_changed_inventory_protocol_and_existing_output_stop(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            (path/"protocol.json").write_text(json.dumps({**study.PROTOCOL,"new_fit_budget":999}))
            study.seal(path)
            with self.assertRaises(ValueError):
                study.verify_prepared(path)
            (path/"extra.csv").write_text("changed")
            with self.assertRaises(ValueError):
                study.verify_prepared(path)

    def test_missing_interval_cannot_pass_and_reverse_orientation_is_correct(self):
        predictions=[]
        for cohort in study.COHORTS:
            predictions.extend({**r,"cohort":cohort} for r in selection_rows()
                               if r["model"] in (study.CANDIDATE,"local_lr37"))
        choices=[dict(cohort=cohort,eligible=True) for cohort in study.COHORTS]
        for missing in (False,True):
            pairs=pd.DataFrame([dict(cohort=cohort,model_a="local_lr37",model_b=study.CANDIDATE,
                delta_a_minus_b=None if missing else -.2,ci_low=None if missing else -.3,
                ci_high=None if missing else -.1) for cohort in study.COHORTS])
            result=study.acceptance_decisions({"paired_bootstrap":pairs},predictions,choices)
            self.assertTrue(all(r["decision"]==("fail" if missing else "pass") for r in result))
            if not missing:
                self.assertAlmostEqual(result[0]["delta"],.2)
                self.assertAlmostEqual(result[0]["ci_low"],.1)


if __name__=="__main__":
    unittest.main()
