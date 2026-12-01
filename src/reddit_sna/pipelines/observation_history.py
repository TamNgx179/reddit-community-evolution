"""Bounded, retrospective availability-interaction and training-support study.

All new models reuse the project's fixed hierarchical estimator. Historical
augmentation is a separate data factor, never credited to the representation.
The final-period labels are opened for scoring only after selection/model locks.
"""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
import hashlib
import io
import json
from pathlib import Path
import pickle
import platform
import shutil
import tempfile
import time
import zipfile

import numpy as np
import pandas as pd
import sklearn
from threadpoolctl import threadpool_limits

from reddit_sna.contracts import next_month
from reddit_sna.evaluation.core_rule_acceptance import (
    ARCHIVE_SHA256, _csv, _write_manifest, digest_bytes, digest_file, json_bytes,
    read_archive, validate_frozen,
)
from reddit_sna.evaluation.locked_metrics import LABELS, KEY_COLUMNS, evaluate_locked
from reddit_sna.evaluation.research import score
from reddit_sna.features.observation_history import (
    BASE_FIELDS, EXTENDED_FIELDS, STATIC_FIELDS, OBSERVATION_FIELDS, INTERACTION_BASES, extend_history,
)
from reddit_sna.models.activity_forecast import fit_activity_model, predict_activity_model

CELLS = ("local_lr37", "local_hgb37", "local_lr41", "augmented_lr37",
         "augmented_hgb37", "augmented_lr41", "local_lr28", "local_lr31",
         "augmented_hgb41")
COHORTS = ("college-admissions-001", "hockey-community-001")
ORIGINS = tuple(f"2016-{m:02d}" for m in range(7, 13))
SEEDS = (42, 43, 44)
SOURCE_PINS = dict(
    name="full-study",
    freeze_sha256="7adc4242e2575e6732cdacf526277e2125e1759bdc76debc85b39a8d4cc30927",
    samples_sha256="a61389fb8da4679df14f516849271610d9f6b6b01f6508feeea7257eb7dc3e96",
    protocol_sha256="9fb19fff5540ec01c7979ebbd6c6c121b842d03f5116cf5832110c73557948ad")
TRACKER = dict(method="ged-strength-topology-v1", alpha=.5, beta=.5, dissolve=.1)
SOURCE_PATHS = (
    "src/reddit_sna/features/observation_history.py",
    "src/reddit_sna/pipelines/observation_history.py",
    "src/reddit_sna/models/activity_forecast.py",
    "src/reddit_sna/evaluation/locked_metrics.py",
    "src/reddit_sna/evaluation/core_rule_acceptance.py",
    "src/reddit_sna/evaluation/temporal_protocol.py",
    "src/reddit_sna/evaluation/research.py",
    "src/reddit_sna/evaluation/research_protocol.py",
    "src/reddit_sna/features/activity.py",
    "src/reddit_sna/contracts.py",
    "scripts/run_observation_history.py",
)


def write_csv(path, rows):
    """Write a deterministic union schema without dropping provenance columns."""
    if not rows:
        raise ValueError("cannot write an undeclared empty table")
    pd.DataFrame(rows).to_csv(path, index=False, lineterminator="\n")


def read_json(path):
    result = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(result, dict):
        raise ValueError("JSON object required")
    return result


def load_config(path):
    config = read_json(path)
    if (config.get("protocol_id") != "observation-history-v1"
            or config.get("cutoff") != "2017-01"
            or config.get("origins") != list(ORIGINS)
            or config.get("seeds") != list(SEEDS)
            or config.get("targets") != list(COHORTS)
            or config.get("cells") != list(CELLS)
            or config.get("source") != SOURCE_PINS
            or config.get("interactions") != list(INTERACTION_BASES)
            or config.get("maximum_configuration_fits") != 378
            or config.get("bootstrap") != dict(draws=2000, block_length=3, seed=2026)):
        raise ValueError("configuration changes the declared finite protocol")
    expected_lr = dict(estimator="lr", C=1., class_weight="balanced", transform="standard")
    expected_hgb = dict(estimator="hgb", max_leaf_nodes=7, min_samples_leaf=5, class_weight="balanced")
    if config.get("settings") != dict(lr=expected_lr, hgb=expected_hgb):
        raise ValueError("model settings are not the fixed declared settings")
    return config


def identity(row):
    values = tuple(str(row.get(k, "")) for k in KEY_COLUMNS)
    if any(not value or value != value.strip() for value in values):
        raise ValueError("incomplete or padded source identity")
    return values


def validate_rows(rows):
    """Validate before discarding future rows, and never rewrite reference IDs."""
    seen = set()
    for row in rows:
        key = identity(row)
        if key in seen or next_month(row["feature_month"]) != row["label_month"]:
            raise ValueError("duplicate key or invalid target month")
        seen.add(key)
        expected = hashlib.sha256(json.dumps(
            dict(reference=row["reference_id"], **TRACKER), sort_keys=True).encode()).hexdigest()
        if row["label_reference_id"] != expected:
            raise ValueError("tracker label reference differs from fixed semantics")
        if row.get("label") not in LABELS:
            raise ValueError("unknown structural event")
        if row.get("available_through_month", row["feature_month"]) != row["feature_month"]:
            raise ValueError("feature availability extends beyond month t")
        extend_history(row)
    if not rows:
        raise ValueError("nonempty sample table required")


def fold_training(local, source, cutoff, regime):
    """The same filtered row list is shared by all estimators within a regime."""
    if regime not in ("local", "augmented"):
        raise ValueError("unknown data regime")
    candidates = list(local) + (list(source) if regime == "augmented" else [])
    rows = [row for row in candidates if row["label_month"] < cutoff]
    rows.sort(key=identity)
    if not rows or len({identity(row) for row in rows}) != len(rows):
        raise ValueError("empty or duplicated training keys across sources")
    return rows


def resolve_month(study, month, checksum):
    """Find the consuming attempt by frozen bytes, never an assumed attempt ID."""
    next_month(month)
    paths = sorted((Path(study)/"stages"/f"month-{month}").glob("attempt-*/complete.json"))
    matching = [path for path in paths if digest_file(path)==checksum]
    if len(matching)!=1:
        raise ValueError(f"expected one frozen month manifest: {month}, found {len(matching)}")
    return matching[0].parent


def semantic_inventory(study, sample_manifest):
    """Verify declared month metadata through its hash chain, without user IDs."""
    study = Path(study)
    expected, corpora, months = None, None, []
    for month, checksum in sorted(sample_manifest["input_month_manifests"].items()):
        if month >= "2017-01":
            continue
        root = resolve_month(study, month, checksum)
        inventory = read_json(root / "complete.json")["artifact_hashes"]
        for name in ("detection.json", "snapshots.json"):
            if digest_file(root / name) != inventory[name]:
                raise ValueError("month semantic metadata checksum mismatch")
        detection = read_json(root / "detection.json")
        snapshots = read_json(root / "snapshots.json")
        actual = {k:detection[k] for k in (
            "graph_protocol", "objective", "gamma", "iterations", "canonical_seed", "node_order_policy")}
        current_corpora = sorted(snapshots["declared_corpora"])
        if expected is None:
            expected, corpora = actual, current_corpora
        if expected != actual or corpora != current_corpora:
            raise ValueError("source graph semantics or corpora change within training")
        months.append(month)
    if not months or expected["graph_protocol"] != "reply-r-v3-order1":
        raise ValueError("no compatible month semantic evidence")
    return dict(graph=expected, corpora=corpora, checked_months=months,
                feature_fields=list(BASE_FIELDS), tracker=TRACKER,
                entropy_semantics="Shannon entropy divided by log(number of declared corpora)",
                entropy_denominator=len(corpora),
                identity_scope="No assertion of user-disjoint cohorts.")


def verify_inventory(directory):
    directory = Path(directory)
    checks = _csv_inventory(directory / "SHA256SUMS.txt")
    if set(checks) != {p.name for p in directory.iterdir() if p.is_file() and p.name != "SHA256SUMS.txt"}:
        raise ValueError("prepared input inventory differs")
    for name, checksum in checks.items():
        if digest_file(directory / name) != checksum:
            raise ValueError(f"prepared input checksum mismatch: {name}")


def _csv_inventory(path):
    checks = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        checksum, name = line.split("  ", 1)
        if "/" in name or "\\" in name or name in checks:
            raise ValueError("unsafe prepared inventory")
        checks[name] = checksum
    return checks


def prepare(config_path, frozen_archive, artifact_root, output):
    """Export a small portable input set from pinned existing study artifacts."""
    config = load_config(config_path)
    payload = read_archive(frozen_archive, ARCHIVE_SHA256)
    protocol, _, _ = validate_frozen(payload)
    output, artifact_root = Path(output), Path(artifact_root)
    if output.exists():
        raise FileExistsError(output)
    output.mkdir(parents=True)
    shutil.copyfile(config_path, output / "protocol.json")
    state = dict(status="preparing", source_eligible=False, targets={},
                 exposure=config["exposure"], frozen_archive_sha256=ARCHIVE_SHA256)
    try:
        source_study = artifact_root / "temporal/activity-study-001"
        source = config["source"]
        for name, key in (("freeze.json", "freeze_sha256"), ("protocol.json", "protocol_sha256"),
                          ("stages/development-samples/attempt-001/samples.csv", "samples_sha256")):
            if digest_file(source_study / name) != source[key]:
                raise ValueError("historical source differs from published frozen bytes")
        frozen = read_json(source_study / "freeze.json")
        manifest_path = source_study / "stages/development-samples/attempt-001/complete.json"
        if digest_file(manifest_path) != frozen["development_manifest_sha256"]:
            raise ValueError("historical development manifest changed")
        source_rows = _csv((manifest_path.parent / "samples.csv").read_bytes())
        validate_rows(source_rows)
        source_semantics = semantic_inventory(source_study, read_json(manifest_path))
        # The raw received CSV is verified above. Future rows are removed here
        # and again in each fold, before any scaler or classifier is fitted.
        source_rows = [dict(r, source_dataset="full-study") for r in source_rows
                       if r["label_month"] < config["cutoff"]]
        state.update(source_eligible=True, source_semantics=source_semantics,
                     source_n=len(source_rows), source_support=dict(Counter(r["label"] for r in source_rows)),
                     received_source_sha256=source["samples_sha256"])
        write_csv(output / "source_training.csv", source_rows)
    except (ValueError, KeyError, OSError) as error:
        state["source_eligible"] = False
        state["source_unavailable_reason"] = str(error)
        source_semantics = None
    for cohort in COHORTS:
        local = _csv(payload[f"{cohort}/development_samples.csv"])
        validate_rows(local)
        local = [dict(r, source_dataset=cohort) for r in local if r["label_month"] < config["cutoff"]]
        spec = protocol["cohorts"][cohort]
        if len(local) != spec["n_training"]:
            raise ValueError("local training count differs from frozen protocol")
        target_study = artifact_root / "prospective" / cohort
        raw = payload[f"{cohort}/source_manifests/stages__development-samples__attempt-001__complete.json"]
        try:
            target_semantics = semantic_inventory(target_study, json.loads(raw))
            if set(target_semantics["corpora"]) != set(spec["corpora"]):
                raise ValueError("target corpus provenance differs from protocol")
            semantic_error = None
        except (ValueError, KeyError, OSError) as error:
            target_semantics, semantic_error = None, str(error)
        compatible = (source_semantics is not None
                      and target_semantics is not None
                      and source_semantics["graph"] == target_semantics["graph"]
                      and not set(source_semantics["corpora"]) & set(target_semantics["corpora"]))
        state["targets"][cohort] = dict(augmentation_available=compatible, n_training=len(local),
            support=dict(Counter(r["label"] for r in local)), semantics=target_semantics,
            reason="compatible_graph_tracker_schema_disjoint_corpora" if compatible else
                   semantic_error or "unverified_or_incompatible_source")
        write_csv(output / f"{cohort}_training.csv", local)
        (output / f"{cohort}_features.csv").write_bytes(payload[f"{cohort}/features.csv"])
        # Keep truth separate from prediction features until the final freeze.
        (output / f"{cohort}_labels.csv").write_bytes(payload[f"{cohort}/sample_keys.csv"])
    state["status"] = "prepared"
    (output / "input_audit.json").write_bytes(json_bytes(state))
    # Preserve the negative result as motivation, not a tunable comparator.
    previous = Path(frozen_archive).resolve().parents[2] / "artifacts/acceptance/history-rule-results-20261201"
    if previous.is_dir():
        for name in ("summary.json", "decisions.csv", "event_diagnostics.csv"):
            shutil.copyfile(previous / name, output / ("previous_rule_" + name))
    files = sorted(p for p in output.iterdir() if p.is_file())
    (output / "SHA256SUMS.txt").write_text(
        "".join(f"{digest_file(p)}  {p.name}\n" for p in files), encoding="utf-8", newline="\n")
    return state


def cell_definition(cell, config):
    if cell not in CELLS:
        raise ValueError("undeclared model cell")
    fields = (EXTENDED_FIELDS if cell.endswith("41") else
              STATIC_FIELDS if cell.endswith("28") else
              STATIC_FIELDS + OBSERVATION_FIELDS if cell.endswith("31") else BASE_FIELDS)
    return fields, config["settings"]["hgb" if "_hgb" in cell else "lr"]


def predict(fitted, rows, cohort, cell, seed, *, include_truth):
    """Attach keys explicitly so adding training domains cannot rename targets."""
    prepared = [extend_history(row) for row in rows]
    labels, probabilities, fallback = predict_activity_model(fitted, prepared)
    return [{**{k:row[k] for k in KEY_COLUMNS}, "cohort":cohort, "model":cell, "seed":seed,
             "window":"development" if include_truth else "final",
             **({"y_true":row["label"]} if include_truth else {}),
             "y_pred":label, "probabilities":json.dumps(probs), "fallback":flag}
            for row, label, probs, flag in zip(rows, labels, probabilities, fallback, strict=True)]


def measures(rows):
    metrics = score(rows)
    return dict(macro_f1=metrics["macro_f1_six"],
                grow_support=sum(r["y_true"] == "grow" for r in rows),
                merge_support=sum(r["y_true"] == "merge" for r in rows),
                grow_hits=sum(r["y_true"] == r["y_pred"] == "grow" for r in rows),
                merge_hits=sum(r["y_true"] == r["y_pred"] == "merge" for r in rows),
                dissolve_errors=sum(r["y_true"] == "dissolve" and r["y_pred"] != "dissolve" for r in rows))


def choose_candidate(predictions, cohort, regime):
    """No final data, fitted models, thresholds or corpus names enter selection."""
    if regime not in ("local","augmented"):
        raise ValueError("unknown data regime")
    if any(int(r["seed"]) not in SEEDS for r in predictions if r["cohort"]==cohort):
        raise ValueError("unexpected development seed")
    candidate, lr, hgb = (regime + suffix for suffix in ("_lr41", "_lr37", "_hgb37"))
    if any(r["window"] != "development" or r["label_month"] >= "2017-01"
           for r in predictions if r["cohort"] == cohort):
        raise ValueError("selection received final-window data")
    indexed = {}
    expected = {}
    for model in (candidate, lr, hgb, "augmented_hgb41"):
        for seed in SEEDS:
            rows = [r for r in predictions if r["cohort"] == cohort and r["model"] == model
                    and int(r["seed"]) == seed]
            if rows:
                keys = {identity(r):r["y_true"] for r in rows}
                if len(keys) != len(rows):
                    raise ValueError("duplicate development prediction")
                if seed not in expected:
                    expected[seed] = keys
                if keys != expected[seed]:
                    raise ValueError("development model keys or truths differ")
                indexed[model, seed] = measures(rows)
    eligible, reason = True, "candidate_eligible"
    for seed in SEEDS:
        if any((model, seed) not in indexed for model in (candidate, lr, hgb)):
            eligible, reason = False, "insufficient_support"
            break
        c, a, b = (indexed[model, seed] for model in (candidate, lr, hgb))
        if not c["grow_support"] or not c["merge_support"]:
            eligible, reason = False, "insufficient_support"
            break
        guard = (c["macro_f1"] > max(a["macro_f1"], b["macro_f1"])
                 and c["grow_hits"] >= a["grow_hits"] and c["merge_hits"] >= a["merge_hits"]
                 and c["dissolve_errors"] <= a["dissolve_errors"])
        if regime == "augmented":
            matched = indexed.get(("augmented_hgb41", seed))
            guard = guard and matched is not None and all((
                c["macro_f1"] >= matched["macro_f1"], c["grow_hits"] >= matched["grow_hits"],
                c["merge_hits"] >= matched["merge_hits"], c["dissolve_errors"] <= matched["dissolve_errors"]))
        if not guard:
            eligible, reason = False, "candidate_rejected"
    return dict(cohort=cohort, regime=regime, selected=candidate if eligible else lr,
                eligible=eligible, reason=reason,
                development_metrics={f"{model}/{seed}":m for (model,seed),m in indexed.items()})


def source_hashes(root):
    return {name:digest_bytes((Path(root)/name).read_bytes().replace(b"\r\n",b"\n"))
            for name in SOURCE_PATHS}


def run_study(inputs, output, source_root):
    """Run the finite study once. Failures leave a marked incomplete directory."""
    inputs, output = Path(inputs), Path(output)
    verify_inventory(inputs)
    config = load_config(inputs / "protocol.json")
    audit = read_json(inputs / "input_audit.json")
    if output.exists():
        raise FileExistsError(output)
    output.mkdir(parents=True)
    started = time.perf_counter()
    hashes = source_hashes(source_root)
    lock = dict(created_utc=datetime.now(timezone.utc).isoformat(),
                protocol_sha256=digest_file(inputs / "protocol.json"), source_sha256=hashes,
                input_inventory_sha256=digest_file(inputs / "SHA256SUMS.txt"),
                numerical_threads=1,
                runtime=dict(python=platform.python_version(),numpy=np.__version__,
                             pandas=pd.__version__,sklearn=sklearn.__version__),
                exposure=config["exposure"], maximum_configuration_fits=378)
    (output / "run_lock.json").write_bytes(json_bytes(lock))
    count, fit_log, development, final = 0, [], [], []
    source = _csv((inputs / "source_training.csv").read_bytes()) if audit["source_eligible"] else []
    validate_rows(source) if source else None
    try:
        with threadpool_limits(limits=1):
            for cohort in COHORTS:
                local = _csv((inputs / f"{cohort}_training.csv").read_bytes())
                validate_rows(local)
                cells = [cell for cell in CELLS if not cell.startswith("augmented") or
                         audit["targets"][cohort]["augmentation_available"]]
                for month in ORIGINS:
                    valid = [r for r in local if r["label_month"] == month]
                    if not valid:
                        raise ValueError(f"declared validation month has no cases: {cohort}/{month}")
                    print(f"{cohort} validation {month}, configuration fits so far {count}", flush=True)
                    for cell in cells:
                        regime = cell.split("_",1)[0]
                        train = fold_training(local, source, month, regime)
                        train_hash = digest_bytes(json_bytes(train))
                        fields, settings = cell_definition(cell, config)
                        prepared = [extend_history(r) for r in train]
                        for seed in SEEDS:
                            if count >= config["maximum_configuration_fits"]:
                                raise ValueError("configuration fit budget exceeded")
                            fitted = fit_activity_model(prepared, fields, settings, True, seed)
                            count += 1
                            development.extend(predict(fitted, valid, cohort, cell, seed, include_truth=True))
                            fit_log.append(dict(cohort=cohort,model=cell,seed=seed,stage="development",
                                validation_month=month,train_n=len(train),training_sha256=train_hash,
                                latest_train_label=fitted["latest_train_label"],support=fitted["support"]))
            selection = [choose_candidate(development, cohort, regime) for cohort in COHORTS
                         for regime in ("local","augmented") if regime == "local" or
                         audit["targets"][cohort]["augmentation_available"]]
            write_csv(output / "development_predictions.csv", development)
            (output / "selection.json").write_bytes(json_bytes(selection))
            selection_hash = digest_file(output / "selection.json")
            model_locks = {}
            for cohort in COHORTS:
                local = _csv((inputs / f"{cohort}_training.csv").read_bytes())
                features = _csv((inputs / f"{cohort}_features.csv").read_bytes())
                for cell in CELLS:
                    if cell.startswith("augmented") and not audit["targets"][cohort]["augmentation_available"]:
                        continue
                    train = fold_training(local, source, config["cutoff"], cell.split("_",1)[0])
                    fields, settings = cell_definition(cell, config)
                    prepared = [extend_history(r) for r in train]
                    print(f"{cohort} final fit {cell}, n={len(train)}", flush=True)
                    for seed in SEEDS:
                        if count >= config["maximum_configuration_fits"]:
                            raise ValueError("configuration fit budget exceeded")
                        fitted = fit_activity_model(prepared, fields, settings, True, seed)
                        count += 1
                        model_locks[f"{cohort}/{cell}/{seed}"] = digest_bytes(pickle.dumps(fitted, protocol=5))
                        final.extend(predict(fitted, features, cohort, cell, seed, include_truth=False))
                        fit_log.append(dict(cohort=cohort,model=cell,seed=seed,stage="final",
                            validation_month=config["cutoff"],train_n=len(train),
                            training_sha256=digest_bytes(json_bytes(train)),
                            latest_train_label=fitted["latest_train_label"],support=fitted["support"]))
            write_csv(output / "unscored_predictions.csv", final)
            freeze = dict(selection_sha256=selection_hash, model_fingerprints=model_locks,
                          unscored_predictions_sha256=digest_file(output / "unscored_predictions.csv"),
                          created_utc=datetime.now(timezone.utc).isoformat())
            (output / "prediction_freeze.json").write_bytes(json_bytes(freeze))
        # Only now join final truths. Prior exposure is still explicitly declared.
        truths = {}
        for cohort in COHORTS:
            rows = _csv((inputs / f"{cohort}_labels.csv").read_bytes())
            for row in rows:
                slot = (cohort, identity(row))
                if slot in truths or row["y_true"] not in LABELS:
                    raise ValueError("invalid final truth inventory")
                truths[slot] = row["y_true"]
        for row in final:
            row["y_true"] = truths[(row["cohort"], identity(row))]
        for cohort in COHORTS:
            expected = {key for (c,key) in truths if c == cohort}
            for cell in {r["model"] for r in final if r["cohort"] == cohort}:
                for seed in SEEDS:
                    rows = [r for r in final if (r["cohort"],r["model"],r["seed"]) == (cohort,cell,seed)]
                    if len(rows) != len(expected) or {identity(r) for r in rows} != expected:
                        raise ValueError("final predictions do not cover frozen keys exactly")
        if digest_file(output / "selection.json") != selection_hash or source_hashes(source_root) != hashes:
            raise ValueError("selection or source changed during the run")
        tables = evaluate_locked(pd.DataFrame(final), draws=2000, block_length=3, seed=2026)
        for name, table in tables.items():
            table.to_csv(output / f"{name}.csv",index=False,lineterminator="\n")
        write_csv(output / "predictions.csv", final)
        (output / "fit_log.json").write_bytes(json_bytes(fit_log))
        decisions = summarize_decisions(tables, final)
        write_csv(output / "decisions.csv", decisions)
        summary = dict(status="complete", configuration_fits=count,
            elapsed_seconds=time.perf_counter()-started, selected=selection,
            primary_replaced=False, exposure=config["exposure"],
            source_augmentation=audit["targets"],
            interpretation="Training-data and representation effects are separate. No final-score selection or untouched-cohort claim.",
            candidate_passes_all_reported_contrasts=all(r["decision"]=="pass" for r in decisions))
        (output / "summary.json").write_bytes(json_bytes(summary))
        verify_inventory(inputs)
        _write_manifest(output)
        return summary
    except BaseException as error:
        (output / "failure.json").write_bytes(json_bytes(
            dict(status="failed",configuration_fits=count,error=str(error))))
        raise


def summarize_decisions(tables, predictions):
    """Compare the candidate against historical and equally trained controls."""
    pairs = tables["paired_bootstrap"]
    rows = []
    for cohort in COHORTS:
        available = {r["model"] for r in predictions if r["cohort"]==cohort}
        for candidate in ("local_lr41","augmented_lr41"):
            if candidate not in available:
                continue
            controls = ["local_lr37","local_hgb37"]
            if candidate.startswith("augmented"):
                controls += ["augmented_lr37","augmented_hgb37","augmented_hgb41"]
            for control in controls:
                pair = pairs[(pairs.cohort==cohort) & (
                    ((pairs.model_a==candidate)&(pairs.model_b==control)) |
                    ((pairs.model_b==candidate)&(pairs.model_a==control)))].iloc[0]
                delta, low, high = pair.delta_a_minus_b, pair.ci_low, pair.ci_high
                finite = all(pd.notna(x) and np.isfinite(x) for x in (delta,low,high))
                if finite and pair.model_a != candidate:
                    delta, low, high = -delta,-high,-low
                guard = True
                for seed in SEEDS:
                    c=measures([r for r in predictions if (r["cohort"],r["model"],r["seed"])==(cohort,candidate,seed)])
                    b=measures([r for r in predictions if (r["cohort"],r["model"],r["seed"])==(cohort,control,seed)])
                    guard = guard and c["dissolve_errors"] <= b["dissolve_errors"]
                rows.append(dict(cohort=cohort,candidate=candidate,comparator=control,
                    delta=float(delta) if finite else None,ci_low=float(low) if finite else None,
                    ci_high=float(high) if finite else None,dissolve_guard=guard,
                    decision="pass" if finite and low>0 and guard else "fail" if finite else "unavailable"))
    return rows


def bundle(inputs, results, output):
    """Seal only explicit numeric inputs and inventoried results, never model pickles."""
    verify_inventory(inputs)
    results, output = Path(results), Path(output)
    if read_json(results/"summary.json")["status"] != "complete":
        raise ValueError("cannot package an incomplete run")
    inventory=read_json(results/"manifest.json")["files_sha256"]
    expected = {"run_lock.json","development_predictions.csv","selection.json",
                "unscored_predictions.csv","prediction_freeze.json","predictions.csv",
                "fit_log.json","decisions.csv","summary.json",
                "overall.csv","monthly.csv","per_class_month.csv","confusion_month.csv",
                "confusion_overall.csv","paired_bootstrap.csv"}
    if set(inventory) != expected:
        raise ValueError("unexpected result inventory")
    if any(digest_file(results/name)!=checksum for name,checksum in inventory.items()):
        raise ValueError("result changed after completion")
    if output.exists():
        raise FileExistsError(output)
    output.parent.mkdir(parents=True,exist_ok=True)
    members = {}
    for path in sorted(Path(inputs).iterdir()):
        if path.is_file():
            members["inputs/"+path.name] = path.read_bytes()
    for name in sorted(set(inventory)|{"manifest.json","SHA256SUMS.txt"}):
        members["results/"+name] = (results/name).read_bytes()
    members["SHA256SUMS.txt"] = "".join(
        f"{digest_bytes(data)}  {name}\n" for name,data in sorted(members.items())).encode()
    with zipfile.ZipFile(output,"x",compression=zipfile.ZIP_DEFLATED) as archive:
        for name,data in members.items():
            archive.writestr(name,data)
    return digest_file(output)


def replay(bundle_path, output, source_root, *, refit=False):
    """Verify a sealed run and reproduce metrics, optionally all declared fits."""
    payload = read_archive(bundle_path)
    output = Path(output)
    if output.exists():
        raise FileExistsError(output)
    original_lock = json.loads(payload["results/run_lock.json"])
    if original_lock["source_sha256"] != source_hashes(source_root):
        raise ValueError("source changed since experiment freeze")
    runtime = dict(python=platform.python_version(),numpy=np.__version__,
                   pandas=pd.__version__,sklearn=sklearn.__version__)
    if original_lock["runtime"] != runtime:
        raise ValueError("runtime differs from frozen experiment")
    allowed_inputs = {name for name in payload if name.startswith("inputs/")}
    if any(len(Path(name).parts)!=2 for name in allowed_inputs):
        raise ValueError("nested input paths are not part of this contract")
    with tempfile.TemporaryDirectory(prefix="observation-replay-") as temp:
        inputs = Path(temp)
        for name in allowed_inputs:
            (inputs/Path(name).name).write_bytes(payload[name])
        verify_inventory(inputs)
        if refit:
            run_study(inputs,output,source_root)
        else:
            output.mkdir(parents=True)
            data = pd.read_csv(io.BytesIO(payload["results/predictions.csv"]))
            tables = evaluate_locked(data,draws=2000,block_length=3,seed=2026)
            for name,table in tables.items():
                table.to_csv(output/f"{name}.csv",index=False,lineterminator="\n")
    checks = {name:(output/f"{name}.csv").read_bytes()==payload[f"results/{name}.csv"]
              for name in ("overall","monthly","per_class_month","confusion_month",
                           "confusion_overall","paired_bootstrap")}
    if refit:
        old = pd.read_csv(io.BytesIO(payload["results/predictions.csv"]))
        new = pd.read_csv(output/"predictions.csv")
        keys = ["cohort","model","seed",*KEY_COLUMNS]
        merged = old.merge(new,on=keys,validate="one_to_one",suffixes=("_old","_new"))
        if len(merged)!=len(old) or len(new)!=len(old):
            raise ValueError("refit prediction keys differ")
        checks["labels"] = bool((merged.y_pred_old==merged.y_pred_new).all())
        checks["selection"] = (json.loads(payload["results/selection.json"]) ==
                               json.loads((output/"selection.json").read_text()))
        checks["probabilities"] = all(np.allclose(json.loads(a),json.loads(b),rtol=0,atol=1e-12)
                                      for a,b in zip(merged.probabilities_old,merged.probabilities_new))
    report = dict(all_match=all(checks.values()),checks=checks,refit=refit,
                  note="Source-snapshot or Git-clone status requires an external provenance record.")
    (output/"replay.json").write_bytes(json_bytes(report))
    _write_manifest(output)
    if not report["all_match"]:
        raise ValueError("replay differs from frozen result")
    return report
