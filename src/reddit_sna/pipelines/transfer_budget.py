"""Bounded source-budget study, isolated from previous experiments and fitters."""
from datetime import datetime, timezone
import io
import json
from pathlib import Path
import pickle
import platform
import tempfile
import time
import zipfile

import numpy as np
import pandas as pd
import sklearn
from threadpoolctl import threadpool_limits

from reddit_sna.evaluation.core_rule_acceptance import (
    read_archive, _csv, digest_bytes, digest_file, json_bytes, _write_manifest,
)
from reddit_sna.evaluation.locked_metrics import KEY_COLUMNS, LABELS, evaluate_locked
from reddit_sna.features.observation_history import BASE_FIELDS
from reddit_sna.models.activity_forecast import fit_activity_model, predict_activity_model
from reddit_sna.models.transfer_budget import CELLS, fit_transfer_model
from reddit_sna.pipelines.observation_history import (
    COHORTS, ORIGINS, SEEDS, fold_training, identity, measures, validate_rows,
    verify_inventory, source_hashes as previous_source_hashes, predict, write_csv,
)

PRIOR_SHA256 = "3176def0940c0fda9d19741328110c2d2a8d95a8341b15f7e4f3a59465141d93"
HEADLINE_SHA256 = "fe989f725d42af983f853da02f78fd36202cd0418717c5e90e4210f98b3925e8"
ANCHORS = ("local_lr37", "local_hgb37", "augmented_lr37", "augmented_hgb37")
CANDIDATE = "domain_budget_scaled_lr"
COMPARATORS = ANCHORS + ("pooled_budget_lr", "pooled_budget_hgb", "domain_budget_hgb")
NEW_SOURCE_PATHS = ("src/reddit_sna/models/transfer_budget.py",
    "src/reddit_sna/pipelines/transfer_budget.py", "scripts/run_transfer_budget.py")
RUNTIME = dict(python="3.13.3", sklearn="1.9.1", numpy="2.5.4", pandas="3.0.6")
PROTOCOL = dict(protocol_id="transfer-budget-v1", prior_sha256=PRIOR_SHA256, headline_sha256=HEADLINE_SHA256,
    cells=list(CELLS), candidate=CANDIDATE, comparators=list(COMPARATORS),
    cohorts=list(COHORTS), origins=list(ORIGINS), seeds=list(SEEDS), cutoff="2017-01",
    new_fit_budget=210, preflight_fit_budget=8, maximum_configuration_fits=218,
    bootstrap=dict(draws=2000, block_length=3, seed=2026), exposure="retrospective_already_observed",
    lr=dict(C=1., max_iter=3000, class_weight=None),
    hgb=dict(learning_rate=.05,max_iter=150,max_leaf_nodes=7,min_samples_leaf=5,
             l2_regularization=1.,early_stopping=False,class_weight=None),
    weight_policy="N_target_head/(K*D_y*n_domain_y)",
    pooled_control="N_target_head/(K*n_y)", source_only_class="retain_and_disclose")


def runtime():
    return dict(python=platform.python_version(), sklearn=sklearn.__version__,
                numpy=np.__version__, pandas=pd.__version__)


def source_hashes(root):
    values = previous_source_hashes(root)
    values.update({name:digest_bytes((Path(root)/name).read_bytes().replace(b"\r\n",b"\n"))
                   for name in NEW_SOURCE_PATHS})
    return values


def seal(directory):
    """Seal recursive numeric input files without relying on absolute paths."""
    directory = Path(directory)
    files = sorted(p for p in directory.rglob("*") if p.is_file() and p.name != "SHA256SUMS.txt")
    (directory/"SHA256SUMS.txt").write_text("".join(
        f"{digest_file(p)}  {p.relative_to(directory).as_posix()}\n" for p in files),encoding="utf-8",newline="\n")


def verify_prepared(directory):
    directory = Path(directory)
    declared = {}
    for line in (directory/"SHA256SUMS.txt").read_text().splitlines():
        checksum, name = line.split("  ",1)
        if name in declared or ".." in Path(name).parts or Path(name).is_absolute() or "\\" in name:
            raise ValueError("unsafe or duplicate prepared member")
        declared[name] = checksum
    actual = {p.relative_to(directory).as_posix() for p in directory.rglob("*")
              if p.is_file() and p.name != "SHA256SUMS.txt"}
    if actual != set(declared) or any(digest_file(directory/name)!=sha for name,sha in declared.items()):
        raise ValueError("prepared input inventory changed")
    if json.loads((directory/"protocol.json").read_text()) != PROTOCOL:
        raise ValueError("transfer protocol differs from the declared finite study")
    verify_inventory(directory/"inputs")


def prepare(bundle_path, headline_path, config, output, root):
    """Pin the published numeric handoff and five fixed historical baselines."""
    if json.loads(Path(config).read_text()) != PROTOCOL:
        raise ValueError("configuration changes the approved protocol")
    payload = read_archive(bundle_path, PRIOR_SHA256)
    if digest_file(headline_path)!=HEADLINE_SHA256:
        raise ValueError("frozen headline baseline input differs")
    prior_lock = json.loads(payload["results/run_lock.json"])
    if prior_lock["runtime"] != runtime() or runtime() != RUNTIME:
        raise ValueError("reference runtime differs")
    if prior_lock["source_sha256"] != previous_source_hashes(root):
        raise ValueError("previous model/evaluator source differs from its freeze")
    output = Path(output)
    if output.exists():
        raise FileExistsError(output)
    output.mkdir(parents=True)
    for name,data in payload.items():
        if name.startswith("inputs/"):
            if len(Path(name).parts)!=2:
                raise ValueError("unexpected nested previous input")
            (output/"inputs").mkdir(exist_ok=True)
            (output/name).write_bytes(data)
    (output/"prior").mkdir()
    for name in ("predictions.csv","development_predictions.csv","run_lock.json","selection.json"):
        (output/"prior"/name).write_bytes(payload["results/"+name])
    headline = pd.read_csv(headline_path)
    names = ("B1_majority","B1_persistence","flat_lr_dynamic","hier_hgb_static","hier_hgb_dynamic")
    headline = headline[headline.model.isin(names)].copy()
    if set(headline.model)!=set(names):
        raise ValueError("five headline baselines are incomplete")
    headline["model"] = "headline_"+headline.model
    headline.to_csv(output/"headline_predictions.csv",index=False,lineterminator="\n")
    (output/"protocol.json").write_bytes(json_bytes(PROTOCOL))
    (output/"provenance.json").write_bytes(json_bytes(dict(prior_sha256=PRIOR_SHA256,
        received_headline_sha256=digest_file(headline_path), runtime=runtime())))
    seal(output)
    verify_prepared(output)
    return dict(status="prepared", prior_sha256=PRIOR_SHA256)


def training_rows(inputs, cohort, month, regime="augmented"):
    local = _csv((inputs/f"{cohort}_training.csv").read_bytes())
    source = _csv((inputs/"source_training.csv").read_bytes())
    validate_rows(local)
    validate_rows(source)
    rows = fold_training(local,source,month,regime)
    local_keys = {identity(row) for row in local}
    return [{**row,"training_domain":"target" if identity(row) in local_keys else "source"}
            for row in rows]


def choose_candidate(rows, cohort):
    """Only the single declared candidate can pass the development gate."""
    rows = [r for r in rows if r["cohort"]==cohort]
    if not rows or any(r["window"]!="development" or r["label_month"]>="2017-01"
                       or int(r["seed"]) not in SEEDS for r in rows):
        raise ValueError("development-only predictions with declared seeds required")
    eligible, reason, evidence = True, "candidate_eligible", {}
    for seed in SEEDS:
        expected, metrics = None, {}
        for model in (CANDIDATE,*COMPARATORS):
            model_rows = [r for r in rows if r["model"]==model and int(r["seed"])==seed]
            mapping = {identity(r):r["y_true"] for r in model_rows}
            if len(mapping)!=len(model_rows):
                raise ValueError("duplicate development prediction")
            if not model_rows:
                eligible, reason = False, "insufficient_support"
                continue
            if expected is None:
                expected = mapping
            if mapping!=expected:
                raise ValueError("development keys or truths differ")
            metrics[model] = measures(model_rows)
        evidence[str(seed)] = metrics
        if len(metrics)!=len(COMPARATORS)+1:
            continue
        candidate = metrics[CANDIDATE]
        if not candidate["grow_support"] or not candidate["merge_support"]:
            eligible, reason = False, "insufficient_support"
            continue
        guard = all(candidate["macro_f1"]>metrics[m]["macro_f1"] for m in COMPARATORS)
        for model in ("local_lr37","domain_budget_hgb"):
            other = metrics[model]
            guard = guard and candidate["grow_hits"]>=other["grow_hits"] and candidate["merge_hits"]>=other["merge_hits"] and candidate["dissolve_errors"]<=other["dissolve_errors"]
        if not guard:
            eligible, reason = False, "candidate_rejected"
    return dict(cohort=cohort,eligible=eligible,reason=reason,
                selected=CANDIDATE if eligible else "local_lr37",development_metrics=evidence)


def _preflight(inputs, output):
    """Reproduce eight original fits before running a new weighted candidate."""
    old = pd.read_csv(inputs/"prior/predictions.csv")
    records = []
    settings = json.loads((inputs/"inputs/protocol.json").read_text())["settings"]
    for cohort in COHORTS:
        features = _csv((inputs/"inputs"/f"{cohort}_features.csv").read_bytes())
        for model in ANCHORS:
            train = training_rows(inputs/"inputs",cohort,"2017-01",model.split("_",1)[0])
            fitted = fit_activity_model(train,BASE_FIELDS,settings["lr" if model.endswith("lr37") else "hgb"],True,42)
            labels, probabilities, _ = predict_activity_model(fitted,features)
            prior = old[(old.cohort==cohort)&(old.model==model)&(old.seed==42)]
            lookup = {identity(r):r for r in prior.to_dict("records")}
            if len(lookup)!=len(features):
                raise ValueError("preflight case coverage differs")
            delta = max(float(np.max(abs(np.asarray(prob)-np.asarray(json.loads(lookup[identity(row)]["probabilities"])))))
                        for row,prob in zip(features,probabilities,strict=True))
            mismatch = sum(label!=lookup[identity(row)]["y_pred"] for row,label in zip(features,labels,strict=True))
            records.append(dict(cohort=cohort,model=model,n=len(features),max_probability_difference=delta,prediction_mismatches=mismatch))
            (output/"preflight.json").write_bytes(json_bytes(records))
            if mismatch or delta>1e-12:
                raise ValueError("original anchor preflight differs")
    (output/"preflight.json").write_bytes(json_bytes(records))
    return len(records)


def acceptance_decisions(tables, predictions, selection):
    """Orient every fixed comparison as candidate minus comparator, without tuning."""
    pairs = tables["paired_bootstrap"].to_dict("records")
    choices = {item["cohort"]:item for item in selection}
    output = []
    for cohort in COHORTS:
        models = sorted({r["model"] for r in predictions if r["cohort"]==cohort}-{CANDIDATE})
        for model in models:
            pair = next(r for r in pairs if r["cohort"]==cohort and {r["model_a"],r["model_b"]}=={CANDIDATE,model})
            direct = pair["model_a"]==CANDIDATE
            numeric = lambda value:float(value) if value is not None else float("nan")
            delta = numeric(pair["delta_a_minus_b"])*(1 if direct else -1)
            low,high = ((numeric(pair["ci_low"]),numeric(pair["ci_high"])) if direct else
                        (-numeric(pair["ci_high"]),-numeric(pair["ci_low"])))
            guard = True
            for seed in SEEDS:
                def subset(name):
                    return [r for r in predictions if r["cohort"]==cohort and r["model"]==name and int(r["seed"])==seed]
                candidate,other = measures(subset(CANDIDATE)),measures(subset(model))
                guard = guard and candidate["grow_hits"]>=other["grow_hits"] and candidate["merge_hits"]>=other["merge_hits"] and candidate["dissolve_errors"]<=other["dissolve_errors"]
            eligible = choices[cohort]["eligible"]
            passed = bool(eligible and np.isfinite(low) and low>0 and guard)
            output.append(dict(cohort=cohort,candidate=CANDIDATE,comparator=model,delta=delta,
                ci_low=low,ci_high=high,development_eligible=eligible,event_guard=bool(guard),
                decision="pass" if passed else "fail"))
    return output


def run_study(prepared, output, root):
    """Run the declared 218-fit budget once, retaining failures and prior evidence."""
    prepared, output = Path(prepared), Path(output)
    verify_prepared(prepared)
    if runtime()!=RUNTIME:
        raise ValueError("reference runtime differs")
    if json.loads((prepared/"prior/run_lock.json").read_text())["source_sha256"]!=previous_source_hashes(root):
        raise ValueError("frozen dependency source differs")
    if output.exists():
        raise FileExistsError(output)
    output.mkdir(parents=True)
    started, count, fits, development, final = time.perf_counter(),0,[],[],[]
    hashes = source_hashes(root)
    lock = dict(created_utc=datetime.now(timezone.utc).isoformat(),runtime=runtime(),source_sha256=hashes,
        protocol_sha256=digest_file(prepared/"protocol.json"),input_inventory_sha256=digest_file(prepared/"SHA256SUMS.txt"),
        exposure=PROTOCOL["exposure"],maximum_configuration_fits=218)
    (output/"run_lock.json").write_bytes(json_bytes(lock))
    try:
        with threadpool_limits(limits=1):
            count = _preflight(prepared,output)
            old_dev = _csv((prepared/"prior/development_predictions.csv").read_bytes())
            development.extend(r for r in old_dev if r["model"] in ANCHORS)
            for cohort in COHORTS:
                local = _csv((prepared/"inputs"/f"{cohort}_training.csv").read_bytes())
                for month in ORIGINS:
                    valid = [row for row in local if row["label_month"]==month]
                    if not valid:
                        raise ValueError("declared validation month has no cases")
                    train = training_rows(prepared/"inputs",cohort,month)
                    print(f"{cohort} development {month}, completed fits {count}",flush=True)
                    for cell in CELLS:
                        for seed in SEEDS:
                            if count>=218:
                                raise ValueError("configuration fit budget exceeded")
                            fitted = fit_transfer_model(train,BASE_FIELDS,cell,seed)
                            count += 1
                            development.extend(predict(fitted,valid,cohort,cell,seed,include_truth=True))
                            fits.append(dict(cohort=cohort,model=cell,seed=seed,stage="development",validation_month=month,
                                latest_train_label=fitted["latest_train_label"],train_n=len(train),
                                training_sha256=digest_bytes(json_bytes(train)),weight_audit=fitted["weight_audit"]))
            selection = [choose_candidate(development,cohort) for cohort in COHORTS]
            (output/"selection.json").write_bytes(json_bytes(selection))
            write_csv(output/"development_predictions.csv",development)
            fingerprints = {}
            for cohort in COHORTS:
                features = _csv((prepared/"inputs"/f"{cohort}_features.csv").read_bytes())
                train = training_rows(prepared/"inputs",cohort,"2017-01")
                for cell in CELLS:
                    print(f"{cohort} final {cell}, completed fits {count}",flush=True)
                    for seed in SEEDS:
                        if count>=218:
                            raise ValueError("configuration fit budget exceeded")
                        fitted = fit_transfer_model(train,BASE_FIELDS,cell,seed)
                        count += 1
                        fingerprints[f"{cohort}/{cell}/{seed}"] = digest_bytes(pickle.dumps(fitted,protocol=5))
                        final.extend(predict(fitted,features,cohort,cell,seed,include_truth=False))
                        fits.append(dict(cohort=cohort,model=cell,seed=seed,stage="final",validation_month="2017-01",
                            latest_train_label=fitted["latest_train_label"],train_n=len(train),
                            training_sha256=digest_bytes(json_bytes(train)),weight_audit=fitted["weight_audit"]))
            write_csv(output/"unscored_predictions.csv",final)
            freeze = dict(created_utc=datetime.now(timezone.utc).isoformat(),model_fingerprints=fingerprints,
                selection_sha256=digest_file(output/"selection.json"),unscored_predictions_sha256=digest_file(output/"unscored_predictions.csv"))
            (output/"prediction_freeze.json").write_bytes(json_bytes(freeze))
        # Final truths are only joined after the new candidate and model locks exist.
        truths = {}
        for cohort in COHORTS:
            for row in _csv((prepared/"inputs"/f"{cohort}_labels.csv").read_bytes()):
                key = (cohort,identity(row))
                if key in truths or row["y_true"] not in LABELS:
                    raise ValueError("invalid truth inventory")
                truths[key] = row["y_true"]
        for row in final:
            row["y_true"] = truths[(row["cohort"],identity(row))]
        anchors = [r for r in _csv((prepared/"prior/predictions.csv").read_bytes()) if r["model"] in ANCHORS]
        headline = _csv((prepared/"headline_predictions.csv").read_bytes())
        data = pd.DataFrame(final+anchors+headline)
        tables = evaluate_locked(data,draws=2000,block_length=3,seed=2026)
        for name,table in tables.items():
            table.to_csv(output/f"{name}.csv",index=False,lineterminator="\n")
        write_csv(output/"predictions.csv",final+anchors+headline)
        decisions = acceptance_decisions(tables,final+anchors+headline,selection)
        write_csv(output/"decisions.csv",decisions)
        (output/"fit_log.json").write_bytes(json_bytes(fits))
        if source_hashes(root)!=hashes or digest_file(output/"selection.json")!=freeze["selection_sha256"]:
            raise ValueError("source or selection changed during fitting")
        verify_prepared(prepared)
        summary = dict(status="complete",configuration_fits=count,new_configuration_fits=len(fits),preflight_fits=8,
            selected=selection,primary_replaced=False,candidate_passes_all_reported_contrasts=all(r["decision"]=="pass" for r in decisions),
            exposure=PROTOCOL["exposure"],elapsed_seconds=time.perf_counter()-started)
        (output/"summary.json").write_bytes(json_bytes(summary))
        _write_manifest(output)
        return summary
    except BaseException as error:
        if not count and (output/"preflight.json").exists():
            count = len(json.loads((output/"preflight.json").read_text()))
        (output/"failure.json").write_bytes(json_bytes(dict(status="failed",configuration_fits=count,error=str(error))))
        raise


def package(prepared, results, output):
    """Package explicit sealed numeric inputs/results without raw corpora or pickles."""
    prepared, results, output = Path(prepared),Path(results),Path(output)
    verify_prepared(prepared)
    if json.loads((results/"summary.json").read_text())["status"]!="complete":
        raise ValueError("incomplete result")
    inventory = json.loads((results/"manifest.json").read_text())["files_sha256"]
    if any(digest_file(results/name)!=sha for name,sha in inventory.items()):
        raise ValueError("sealed result changed")
    members = {"prepared/"+p.relative_to(prepared).as_posix():p.read_bytes() for p in prepared.rglob("*") if p.is_file()}
    for name in set(inventory)|{"manifest.json","SHA256SUMS.txt"}:
        members["results/"+name] = (results/name).read_bytes()
    members["SHA256SUMS.txt"] = "".join(f"{digest_bytes(data)}  {name}\n" for name,data in sorted(members.items())).encode()
    output.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(output,"x",compression=zipfile.ZIP_DEFLATED) as archive:
        for name,data in members.items():
            archive.writestr(name,data)
    return dict(sha256=digest_file(output),bytes=output.stat().st_size)


def replay(bundle_path, output, root, refit=False):
    """Replay scores, or refit the same bounded study, in a separate checkout."""
    payload = read_archive(bundle_path)
    lock = json.loads(payload["results/run_lock.json"])
    if source_hashes(root)!=lock["source_sha256"] or runtime()!=lock["runtime"]:
        raise ValueError("replay source or runtime differs")
    output = Path(output)
    if output.exists():
        raise FileExistsError(output)
    with tempfile.TemporaryDirectory(prefix="transfer-budget-") as temporary:
        inputs = Path(temporary)
        for name,data in payload.items():
            if name.startswith("prepared/"):
                path = inputs/Path(name).relative_to("prepared")
                path.parent.mkdir(parents=True,exist_ok=True)
                path.write_bytes(data)
        verify_prepared(inputs)
        if refit:
            run_study(inputs,output,root)
        else:
            output.mkdir(parents=True)
            data = pd.read_csv(io.BytesIO(payload["results/predictions.csv"]))
            tables = evaluate_locked(data,draws=2000,block_length=3,seed=2026)
            for name,table in tables.items():
                table.to_csv(output/f"{name}.csv",index=False,lineterminator="\n")
            decisions = acceptance_decisions(tables,data.to_dict("records"),json.loads(payload["results/selection.json"]))
            write_csv(output/"decisions.csv",decisions)
    checks = {name:(output/f"{name}.csv").read_bytes()==payload[f"results/{name}.csv"]
              for name in ("overall","monthly","per_class_month","confusion_month","confusion_overall","paired_bootstrap")}
    checks["decisions"] = (output/"decisions.csv").read_bytes()==payload["results/decisions.csv"]
    if refit:
        old = pd.read_csv(io.BytesIO(payload["results/predictions.csv"]))
        new = pd.read_csv(output/"predictions.csv")
        joined = old.merge(new,on=["cohort","model","seed",*KEY_COLUMNS],validate="one_to_one",suffixes=("_old","_new"))
        checks["keys"] = len(joined)==len(old)==len(new)
        checks["labels"] = bool((joined.y_pred_old==joined.y_pred_new).all())
        checks["probabilities"] = all(np.allclose(json.loads(a),json.loads(b),rtol=0,atol=1e-12) for a,b in zip(joined.probabilities_old,joined.probabilities_new))
        checks["selection"] = json.loads(payload["results/selection.json"])==json.loads((output/"selection.json").read_text())
    report = dict(all_match=all(checks.values()),refit=refit,checks=checks)
    (output/"replay.json").write_bytes(json_bytes(report))
    if not report["all_match"]:
        raise ValueError("replay does not match sealed study")
    return report
