"""Score frozen forecasts against synthetic tracker outcomes without refitting."""

import argparse
from collections import Counter, defaultdict
import csv
from hashlib import sha256
from io import StringIO
from pathlib import Path

from reddit_sna.contracts import next_month
from reddit_sna.data.archive import digest_file
from reddit_sna.evaluation.research import EVENTS, KEY, score
from reddit_sna.pipelines.study_preparation import seal, verified
from reddit_sna.pipelines.study_resources import json_write

PROPOSED = "hier_lr_dynamic"
CONTROLS = ("A_flat_matched", "hier_hgb_dynamic")
MODELS = (PROPOSED, *CONTROLS)
SEEDS = (42, 43, 44)
MASK_CONDITIONS = ("fixed_partition", "reclustered")
MASK_RATES = (0.15, 0.30)


def case_key(row):
    """Use the original source and label IDs, even when a masked outcome differs."""
    key = tuple(row[field] for field in KEY)
    if not all(key) or next_month(row["feature_month"]) != row["label_month"]:
        raise ValueError(f"Invalid source key: {key}")
    return key


def index_conditions(rows):
    """Validate the replay panel and return alternative labels by condition and key."""
    conditions = defaultdict(dict)
    for row in rows:
        condition = row["condition"], float(row["mask_rate"]), int(row["mask_seed"])
        key = case_key(row)
        status, label = row["status"], row["label"]
        if not ((status == "resolved" and label in EVENTS) or
                (status == "unresolved" and label == "")):
            raise ValueError(f"Invalid status/label in {condition}, {key}: {status}/{label}")
        if key in conditions[condition]:
            raise ValueError(f"Duplicate case in {condition}: {key}")
        conditions[condition][key] = label or "unresolved"

    zero_condition = ("zero", 0.0, SEEDS[0])
    expected = {zero_condition} | {
        (kind, rate, seed)
        for kind in MASK_CONDITIONS
        for rate in MASK_RATES
        for seed in SEEDS
    }
    if set(conditions) != expected:
        raise ValueError("Incomplete or unknown mask condition, rate or seed")
    zero_labels = conditions[zero_condition]
    for condition, labels in conditions.items():
        if labels.keys() != zero_labels.keys():
            raise ValueError(f"Frozen case keys differ for {condition}")
    return conditions, zero_condition


def index_predictions(rows, zero_labels):
    """Require every model-seed unit to match the resolved zero-mask keys and labels."""
    resolved = {key for key, label in zero_labels.items() if label in EVENTS}
    indexed = defaultdict(dict)
    for row in rows:
        if row["model"] not in MODELS:
            continue
        unit = row["model"], int(row["seed"])
        key = case_key(row)
        if key in indexed[unit]:
            raise ValueError(f"Duplicate frozen prediction: {unit}, {key}")
        if key not in resolved:
            raise ValueError(f"Prediction has no resolved zero-mask key: {key}")
        if row["y_true"] != zero_labels[key]:
            raise ValueError(f"Zero-mask label differs from frozen truth: {key}")
        if row["y_pred"] not in EVENTS or str(row["fallback"]) not in {"0", "1"}:
            raise ValueError(f"Invalid frozen prediction: {unit}, {key}")
        indexed[unit][key] = row
    if not resolved or set(indexed) != {(model, seed) for model in MODELS for seed in SEEDS}:
        raise ValueError("Missing or unexpected frozen model/seed units")
    for unit, records in indexed.items():
        if records.keys() != resolved:
            raise ValueError(f"Frozen predictions do not cover the resolved zero-mask keys: {unit}")
    return indexed, resolved


def evaluate_stress(case_rows, prediction_rows):
    """Summarize coverage, label movement and paired scores for the frozen predictions."""
    conditions, zero_condition = index_conditions(case_rows)
    zero_labels = conditions[zero_condition]
    predictions, originally_resolved = index_predictions(prediction_rows, zero_labels)
    resolved_by_condition = {
        condition: {key for key, label in labels.items() if label in EVENTS}
        for condition, labels in conditions.items()
    }
    common = set.intersection(*resolved_by_condition.values())
    if not common:
        raise ValueError("No cases are resolved in every observation condition")

    outputs = {name: [] for name in ("coverage", "label_transitions", "scores",
                                     "class_scores", "comparisons")}
    ordered_conditions = [zero_condition, *sorted(conditions.keys() - {zero_condition})]
    for condition in ordered_conditions:
        identifier = dict(zip(("condition", "mask_rate", "mask_seed"), condition))
        labels = conditions[condition]
        resolved = resolved_by_condition[condition]
        eligible = resolved & originally_resolved
        transitions = Counter((zero_labels[key], label) for key, label in labels.items())
        outputs["coverage"].append(dict(
            **identifier,
            cases=len(labels),
            resolved=len(resolved),
            unresolved=len(labels) - len(resolved),
            resolved_fraction=len(resolved) / len(labels),
            prediction_cases=len(originally_resolved),
            condition_eligible=len(eligible),
            common_resolved=len(common),
            lost_eligibility=len(originally_resolved - resolved),
            gained_without_predictions=len(resolved - originally_resolved),
            changed_resolved_label=sum(zero_labels[key] != labels[key] for key in eligible),
        ))
        for (zero_label, condition_label), n in sorted(transitions.items()):
            outputs["label_transitions"].append(dict(
                **identifier, zero_label=zero_label, condition_label=condition_label, n=n,
            ))

        for panel, keys in (("condition_eligible", sorted(eligible)), ("common_resolved", sorted(common))):
            axes = dict(**identifier, panel=panel, n=len(keys))
            model_scores = {}
            for model in MODELS:
                for seed in SEEDS:
                    records = predictions[model, seed]
                    zero = score([records[key] for key in keys])
                    masked = score([dict(records[key], y_true=labels[key]) for key in keys])
                    initial, changed = zero["macro_f1_six"], masked["macro_f1_six"]
                    model_scores[model, seed] = initial, changed
                    outputs["scores"].append(dict(
                        **axes, model=model, seed=seed, zero_macro_f1=initial,
                        masked_macro_f1=changed, delta_macro_f1=changed - initial,
                    ))
                    for event in EVENTS:
                        before, after = zero["per_class"][event], masked["per_class"][event]
                        outputs["class_scores"].append(dict(
                            **axes, model=model, seed=seed, event=event,
                            zero_support=before["support"], masked_support=after["support"],
                            zero_recall=before["recall"], masked_recall=after["recall"],
                            zero_f1=before["f1"], masked_f1=after["f1"],
                        ))
            for comparator in CONTROLS:
                for seed in SEEDS:
                    lr_zero, lr_masked = model_scores[PROPOSED, seed]
                    control_zero, control_masked = model_scores[comparator, seed]
                    initial, changed = lr_zero - control_zero, lr_masked - control_masked
                    outputs["comparisons"].append(dict(
                        **axes, model=PROPOSED, comparator=comparator, seed=seed,
                        zero_advantage=initial, masked_advantage=changed,
                        delta_advantage=changed - initial,
                    ))
    return outputs


def read_verified_rows(path, provenance):
    payload = path.read_bytes()
    if sha256(payload).hexdigest() != provenance["sha256"]:
        raise ValueError(f"Input changed after stage validation: {path.name}")
    return list(csv.DictReader(StringIO(payload.decode("utf-8-sig"), newline="")))


def write_rows(path, rows):
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def input_provenance(path, expected_name, expected_stage):
    """Require the input to match a completed, unmodified source stage."""
    if path.name != expected_name:
        raise ValueError(f"Expected {expected_name}, found {path.name}")
    manifest = verified(path.parent)
    if manifest.get("stage") != expected_stage:
        raise ValueError(f"Expected a sealed {expected_stage} stage for {path.name}")
    return dict(
        filename=path.name,
        stage=expected_stage,
        sha256=manifest["artifact_hashes"][path.name],
        manifest_sha256=digest_file(path.parent / "complete.json"),
    )


def export_metrics(case_conditions, predictions, output):
    """Verify both frozen inputs and publish a fresh, sealed metrics directory."""
    output = output.resolve()
    if any(output.is_relative_to(path.resolve().parent) for path in (
            case_conditions, predictions)):
        raise ValueError("Write metrics outside both sealed input directories")
    if output.exists():
        raise FileExistsError(output)
    provenance = dict(
        case_conditions=input_provenance(case_conditions, "case_conditions.csv", "observation-stress"),
        predictions=input_provenance(predictions, "predictions.csv", "evaluation"),
    )
    outputs = evaluate_stress(read_verified_rows(case_conditions, provenance["case_conditions"]),
                              read_verified_rows(predictions, provenance["predictions"]))
    output.mkdir(parents=True, exist_ok=False)
    for name, rows in outputs.items():
        write_rows(output / f"{name}.csv", rows)
    json_write(output / "provenance.json", provenance)
    seal(output, {"status": "complete", "stage": "observation-stress-metrics"})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case-conditions", type=Path, required=True)
    parser.add_argument("--predictions", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    export_metrics(args.case_conditions, args.predictions, args.output)


if __name__ == "__main__":
    main()
