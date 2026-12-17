"""Replay matched LR architectures and report the separate HGB comparison."""

import argparse
from collections import Counter
import csv
import hashlib
import io
import json
from pathlib import Path

from sklearn.metrics import f1_score

from reddit_sna.contracts import next_month
from reddit_sna.evaluation.components import definitions, summarize, validate_samples
from reddit_sna.evaluation.research import EVENTS, KEY
from reddit_sna.models.activity_forecast import fit_activity_model, predict_activity_model

SEEDS = (42, 43, 44)
END = "2018-10"
COHORTS = (
    ("full-study", "temporal/activity-study-001", "2018-01", 1269),
    ("political", "confirmation/political-cohort-001", "2018-01", 286),
    ("ideological", "prospective/ideological-001", "2018-01", 493),
    ("admissions", "prospective/college-admissions-001", "2017-01", 843),
    ("hockey", "prospective/hockey-community-001", "2017-01", 914),
)
MODELS = {"hier_lr_dynamic": "full", "hier_hgb_dynamic": "hgb_dynamic"}


def read_verified(path, expected_digest=None):
    """Read and hash the same bytes that will be parsed as CSV."""
    payload = path.read_bytes()
    digest = hashlib.sha256(payload).hexdigest()
    if expected_digest is not None and digest != expected_digest:
        raise ValueError(f"SHA-256 mismatch: {path}")
    return list(csv.DictReader(io.StringIO(payload.decode("utf-8-sig")))), digest


def sample_key(row):
    return tuple(row[field] for field in KEY)


def split_samples(train, all_samples, start, expected):
    """Allow only the original chronological split and require exact training rows."""
    validate_samples(train)
    validate_samples(all_samples)
    past = {sample_key(r): r for r in all_samples if r["label_month"] < start}
    if past != {sample_key(r): r for r in train}:
        raise ValueError("Frozen development rows differ from the chronological prefix")
    test = [r for r in all_samples if start <= r["label_month"] < END]
    if len(test) != expected:
        raise ValueError(f"Expected {expected} final samples, received {len(test)}")
    return test


def pair_predictions(test, frozen):
    """Validate each required model and seed against the complete evaluation set."""
    expected = {sample_key(r): (r["label"], float(r["size"])) for r in test}
    pairs = {(model, seed): {} for model in MODELS.values() for seed in SEEDS}
    for row in frozen:
        if row["model"] not in MODELS:
            continue
        model, seed, key = MODELS[row["model"]], int(row["seed"]), sample_key(row)
        if (model, seed) not in pairs:
            raise ValueError("Unexpected model seed in frozen predictions")
        group = pairs[model, seed]
        if key in group or expected.get(key) != (row["y_true"], float(row["size"])):
            raise ValueError("Duplicate prediction or mismatched sample key, truth or size")
        group[key] = dict(row, model=model)
    if any(group.keys() != expected.keys() for group in pairs.values()):
        raise ValueError("Missing frozen predictions")
    return pairs


def run_cohort(root, sources, cohort, start, expected):
    def read(stage, file, source=None):
        return read_verified(root / "stages" / stage / "attempt-001" / file,
                             sources[f"{cohort}/{source}"]["sha256"] if source else None)

    train, train_hash = read("development-samples", "samples.csv")
    all_samples, sample_hash = read("evaluation-samples", "samples.csv", "samples")
    frozen, prediction_hash = read("evaluation", "predictions.csv", "predictions")
    test = split_samples(train, all_samples, start, expected)
    pairs = pair_predictions(test, frozen)
    rows = [row for group in pairs.values() for row in group.values()]
    definition = definitions()["full"]
    for seed in SEEDS:
        for model in ("full", "flat"):
            fit = fit_activity_model(train, definition["fields"], definition["settings"],
                                     model == "full", seed)
            predictions, _, fallbacks = predict_activity_model(fit, test)
            for sample, guess, fallback in zip(test, predictions, fallbacks, strict=True):
                key = sample_key(sample)
                if model == "full":
                    if pairs[model, seed][key]["y_pred"] != guess:
                        raise ValueError(f"Refit prediction differs from frozen primary: {cohort}, seed {seed}")
                    continue
                rows.append(dict(zip(KEY, key), model=model, seed=seed, size=sample["size"],
                                 y_true=sample["label"], y_pred=guess, fallback=fallback))

    months = sorted({r["label_month"] for r in test})
    declared_months = []
    month = start
    while month < END:
        declared_months.append(month)
        month = next_month(month)
    if months != declared_months:
        raise ValueError(f"Evaluation months differ from the declared window: {cohort}")
    model_names = ["full", "flat", "hgb_dynamic"]
    results = summarize(rows, SEEDS, model_names, months)
    for model in model_names:
        for seed in SEEDS:
            group = [r for r in rows if r["model"] == model and int(r["seed"]) == seed]
            independent = f1_score([r["y_true"] for r in group], [r["y_pred"] for r in group],
                                   labels=EVENTS, average="macro", zero_division=0)
            if abs(independent - results["per_seed"][model][str(seed)]["macro_f1_six"]) > 1e-12:
                raise ValueError("Independent Macro-F1 check failed")
    means = results["mean_macro_f1"]
    output = []
    for model in model_names[1:]:
        difference = results["full_minus_control"][model]
        interval = difference["ci95"] or {}
        output.append(dict(cohort=cohort, train=len(train), cases=len(test), months=len(months),
                           comparison=model, hierarchical_macro_f1=means["full"],
                           reference_macro_f1=means[model], delta=difference["delta"],
                           ci95_low=interval.get("low"), ci95_high=interval.get("high"),
                           months_hierarchical_higher=difference["months_full_higher"]))
    evidence = dict(input_sha256={"development": train_hash, "samples": sample_hash,
                                  "predictions": prediction_hash},
                    label_start=start, label_end_exclusive=END, label_months=months,
                    class_support=dict(Counter(r["label"] for r in test)))
    class_rows = []
    month_rows = []
    for model in model_names:
        per_seed = [results["per_seed"][model][str(seed)]["per_class"] for seed in SEEDS]
        for event in EVENTS:
            event_metrics = [values[event] for values in per_seed]
            class_rows.append(dict(cohort=cohort, model=model, event=event,
                                   support=event_metrics[0]["support"],
                                   **{metric: sum(row[metric] for row in event_metrics) / len(SEEDS)
                                      for metric in ("precision", "recall", "f1")}))
        month_counts = Counter(row["label_month"] for row in test)
        for month in months:
            month_rows.append(dict(cohort=cohort, model=model, label_month=month,
                                   cases=month_counts[month],
                                   macro_f1=results["per_month"][model][month]))
    return output, class_rows, month_rows, evidence


def write_table(path, rows):
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifacts", type=Path, required=True)
    parser.add_argument("--input-manifest", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    manifest_bytes = args.input_manifest.read_bytes()
    sources = json.loads(manifest_bytes)["inputs"]
    comparisons, classes, months, by_cohort = [], [], [], {}
    for name, run, start, expected in COHORTS:
        rows, class_rows, month_rows, evidence = run_cohort(args.artifacts / run, sources, name, start, expected)
        comparisons.extend(rows)
        classes.extend(class_rows)
        months.extend(month_rows)
        by_cohort[name] = evidence
    # Complete validation for every cohort before publishing aggregate files.
    args.output.mkdir(parents=True, exist_ok=True)
    outputs = {name: write_table(args.output / name, rows) for name, rows in
               (("comparisons.csv", comparisons), ("by_class.csv", classes), ("by_month.csv", months))}
    manifest = dict(schema_version=1, scope="retrospective", seeds=SEEDS,
                    bootstrap=dict(draws=2000, block_length_months=3, seed=2026),
                    cohort_inputs=by_cohort,
                    input_manifest_sha256=hashlib.sha256(manifest_bytes).hexdigest(),
                    output_sha256=outputs)
    (args.output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n",
                                               encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
