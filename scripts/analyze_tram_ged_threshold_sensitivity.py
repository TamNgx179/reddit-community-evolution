#!/usr/bin/env python3
"""Recompute GED threshold sensitivity from aggregate handoff evidence.

This driver does not refit forecast models. It re-labels the frozen case universe
and rescoring only those cases for which frozen predictions already exist.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

EVENTS = ("stable", "grow", "shrink", "merge", "split", "dissolve")
COHORTS = ("college-admissions-001", "hockey-community-001")
CONFIGS = (
    ("baseline", 0.50, 0.50, 0.10),
    ("link_low", 0.45, 0.45, 0.10),
    ("link_high", 0.55, 0.55, 0.10),
    ("dissolve_low", 0.50, 0.50, 0.05),
    ("dissolve_high", 0.50, 0.50, 0.15),
)
KEY4 = ("reference_id", "feature_month", "community_id", "label_month")
PREDICTION_FILE = Path(
    "reports/tables/history_rule_baselines_20261130/predictions_cohort_baselines.csv"
)
GED_DIR = Path.home() / "Downloads" / (
    "ged-threshold-inputs-hockey-college-20261205-extracted"
)
OUTPUT_DIR = Path("analysis_outputs_20261205_ged_sensitivity")


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        rows = list(reader)
        if reader.fieldnames is None or any(
            None in row or any(value is None for value in row.values())
            for row in rows
        ):
            raise ValueError(f"Invalid CSV schema/row width: {path}")
        return rows


def write_csv(path: Path, rows: list[dict], fields: list[str] | None = None) -> None:
    if not rows and not fields:
        raise ValueError(f"Cannot infer CSV columns for empty output: {path}")
    names = fields or list(rows[0])
    with path.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=names, extrasaction="raise")
        writer.writeheader()
        writer.writerows(rows)


def as_int(value: str, field: str) -> int:
    try:
        return int(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Invalid integer {field}={value!r}") from exc


def as_float(value: str, field: str) -> float:
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Invalid number {field}={value!r}") from exc
    if not math.isfinite(result):
        raise ValueError(f"Non-finite {field}={value!r}")
    return result


def passes(value: float, threshold: float) -> bool:
    return value >= threshold or math.isclose(
        value, threshold, rel_tol=1e-12, abs_tol=1e-12
    )


def case_key(row: dict[str, str]) -> tuple[str, ...]:
    return tuple(row[name] for name in KEY4)


def status(label: str, reason: str) -> str:
    if label in EVENTS:
        return "eligible"
    if reason == "final_snapshot_censored":
        return "censored"
    if reason in ("weak_overlap_unresolved", "many_to_many_unresolved"):
        return "unresolved"
    if label == "dissolve":
        return "eligible"
    return "unresolved"


def reduce_cohort(cohort: str, ged_dir: Path, alpha: float, beta: float,
                  dissolve: float) -> tuple[list[dict], dict]:
    cohort_dir = ged_dir / cohort
    labels = read_csv(cohort_dir / "labels.csv")
    pairs = read_csv(cohort_dir / "inclusion_pairs.csv")
    inventory = read_csv(cohort_dir / "community_inventory.csv")

    if not (0 < dissolve <= min(alpha, beta) <= max(alpha, beta) <= 1):
        raise ValueError("Thresholds must satisfy 0 < dissolve <= alpha,beta <= 1")

    source_size = {}
    target_size = {}
    source_reference = {}
    for row in inventory:
        month, cid = row["feature_month"], row["community_id"]
        key = (month, cid)
        if key in source_size:
            raise ValueError(f"Duplicate inventory source: {cohort} {key}")
        source_size[key] = as_int(row["size"], "inventory.size")
        source_reference[key] = row["reference_id"]
        target_size[key] = as_int(row["size"], "inventory.size")

    pair_groups: dict[tuple[str, str, str], list[dict]] = defaultdict(list)
    for pair in pairs:
        pair_groups[
            (pair["feature_month"], pair["label_month"], pair["source_community_id"])
        ].append(pair)

    # Recompute accepted edges for every source transition, then incoming counts.
    accepted_by_source: dict[tuple[str, str, str], list[dict]] = defaultdict(list)
    recomputed_pair_count = 0
    for pair in pairs:
        forward = as_float(pair["inclusion_forward"], "inclusion_forward")
        backward = as_float(pair["inclusion_backward"], "inclusion_backward")
        accepted = passes(forward, alpha) or passes(backward, beta)
        recomputed_pair_count += int(accepted)
        if accepted:
            accepted_by_source[
                (pair["feature_month"], pair["label_month"], pair["source_community_id"])
            ].append(pair)

    incoming: Counter[tuple[str, str]] = Counter()
    for (feature_month, label_month, _source), candidates in accepted_by_source.items():
        for pair in candidates:
            incoming[(label_month, pair["target_community_id"])] += 1

    label_rows_by_key = {}
    output = []
    baseline_pair_count = sum(as_int(p["accepted"], "accepted") for p in pairs)
    mismatches = []

    for original in labels:
        key = case_key(original)
        if key in label_rows_by_key:
            raise ValueError(f"Duplicate label case key: {cohort} {key}")
        label_rows_by_key[key] = original

        feature_month = original["feature_month"]
        label_month = original["label_month"]
        source_id = original["community_id"]
        source_key = (feature_month, source_id)
        if source_key not in source_size:
            raise ValueError(f"Source missing from inventory: {cohort} {source_key}")

        # The last snapshot has no observed next-month transition: retain censoring.
        if original["reason"] == "final_snapshot_censored":
            new_label = ""
            new_reason = "final_snapshot_censored"
        else:
            transition_key = (feature_month, label_month, source_id)
            candidates = accepted_by_source.get(transition_key, [])
            if not candidates:
                overlaps = pair_groups.get(transition_key, [])
                weak = any(
                    passes(
                        max(
                            as_float(p["inclusion_forward"], "inclusion_forward"),
                            as_float(p["inclusion_backward"], "inclusion_backward"),
                        ),
                        dissolve,
                    )
                    for p in overlaps
                )
                if weak:
                    new_label, new_reason = "", "weak_overlap_unresolved"
                else:
                    new_label, new_reason = "dissolve", "below_dissolve_threshold"
            elif len(candidates) > 1 and any(
                incoming[(label_month, p["target_community_id"])] > 1
                for p in candidates
            ):
                new_label, new_reason = "", "many_to_many_unresolved"
            elif len(candidates) > 1:
                new_label, new_reason = "split", "multiple_successors"
            elif incoming[(label_month, candidates[0]["target_community_id"])] > 1:
                new_label, new_reason = "merge", "multiple_predecessors"
            else:
                target_id = candidates[0]["target_community_id"]
                target_key = (label_month, target_id)
                if target_key not in target_size:
                    raise ValueError(f"Target missing from inventory: {cohort} {target_key}")
                difference = target_size[target_key] - source_size[source_key]
                new_label = "grow" if difference > 0 else "shrink" if difference < 0 else "stable"
                new_reason = "one_to_one_size_comparison"

        new_eligible = int(new_label in EVENTS)
        if alpha == 0.50 and beta == 0.50 and dissolve == 0.10:
            if (
                new_label != original["label"]
                or new_reason != original["reason"]
                or new_eligible != as_int(original["eligible"], "eligible")
            ):
                mismatches.append({
                    "case": "|".join(key),
                    "expected_label": original["label"],
                    "actual_label": new_label,
                    "expected_reason": original["reason"],
                    "actual_reason": new_reason,
                    "expected_eligible": original["eligible"],
                    "actual_eligible": str(new_eligible),
                })

        output.append({
            **{name: original[name] for name in KEY4},
            "baseline_label_reference_id": original["label_reference_id"],
            "label_reference_id": hashlib.sha256(
                f"{cohort}|alpha={alpha:.2f}|beta={beta:.2f}|dissolve={dissolve:.2f}".encode()
            ).hexdigest()[:24],
            "baseline_label": original["label"],
            "baseline_reason": original["reason"],
            "baseline_eligible": original["eligible"],
            "label": new_label,
            "reason": new_reason,
            "eligible": str(new_eligible),
            "baseline_status": status(original["label"], original["reason"]),
            "status": status(new_label, new_reason),
            "size": original["size"],
        })

    return output, {
        "label_rows": len(labels),
        "pair_rows": len(pairs),
        "baseline_accepted_pairs": baseline_pair_count,
        "recomputed_accepted_pairs": recomputed_pair_count,
        "inventory_rows": len(inventory),
        "baseline_mismatches": mismatches,
    }


def confusion_score(rows: list[dict], truth_field: str) -> dict:
    index = {event: i for i, event in enumerate(EVENTS)}
    matrix = [[0] * 6 for _ in range(6)]
    for row in rows:
        truth, pred = row[truth_field], row["y_pred"]
        if truth not in index or pred not in index:
            raise ValueError(f"Unknown event in score: truth={truth!r}, pred={pred!r}")
        matrix[index[truth]][index[pred]] += 1
    support = [sum(line) for line in matrix]
    predicted = [sum(matrix[i][j] for i in range(6)) for j in range(6)]
    f1_values = []
    for i in range(6):
        precision = matrix[i][i] / predicted[i] if predicted[i] else 0.0
        recall = matrix[i][i] / support[i] if support[i] else 0.0
        f1_values.append(
            2 * precision * recall / (precision + recall)
            if precision + recall else 0.0
        )
    present = [f1_values[i] for i in range(6) if support[i] > 0]
    return {
        "n": len(rows),
        "macro_f1_six": sum(f1_values) / 6,
        "macro_f1_present": sum(present) / len(present) if present else "",
        "confusion": json.dumps(matrix, separators=(",", ":")),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ged-dir", type=Path, default=GED_DIR)
    parser.add_argument("--predictions", type=Path, default=PREDICTION_FILE)
    parser.add_argument("--output", type=Path, default=OUTPUT_DIR)
    args = parser.parse_args()

    ged_dir = args.ged_dir.expanduser().resolve()
    prediction_path = args.predictions.resolve()
    output_dir = args.output.resolve()

    if not ged_dir.is_dir():
        raise FileNotFoundError(f"GED directory not found: {ged_dir}")
    if not prediction_path.is_file():
        raise FileNotFoundError(f"Predictions not found: {prediction_path}")
    if output_dir.exists():
        raise FileExistsError(f"Output already exists; choose a new path: {output_dir}")

    predictions = read_csv(prediction_path)
    pred_by_cohort: dict[str, list[dict]] = defaultdict(list)
    for row in predictions:
        pred_by_cohort[row["cohort"]].append(row)

    all_baseline_validation = []
    all_label_sensitivity = []
    all_coverage = []
    all_model_f1 = []
    all_class_counts = []
    all_run_records = []

    # Validate every cohort/config before creating output files.
    cohort_config_labels = {}
    for cohort in COHORTS:
        for config_name, alpha, beta, dissolve in CONFIGS:
            reduced, audit = reduce_cohort(cohort, ged_dir, alpha, beta, dissolve)
            cohort_config_labels[(cohort, config_name)] = reduced
            all_run_records.append({
                "cohort": cohort, "config": config_name,
                "alpha": alpha, "beta": beta, "dissolve": dissolve, **{
                    k: v for k, v in audit.items() if k != "baseline_mismatches"
                }
            })
            if config_name == "baseline":
                mismatch_rows = audit["baseline_mismatches"]
                all_baseline_validation.append({
                    "cohort": cohort,
                    "config": config_name,
                    "label_rows": audit["label_rows"],
                    "pair_rows": audit["pair_rows"],
                    "baseline_accepted_pairs": audit["baseline_accepted_pairs"],
                    "recomputed_accepted_pairs": audit["recomputed_accepted_pairs"],
                    "mismatch_count": len(mismatch_rows),
                    "status": "PASS" if not mismatch_rows and
                        audit["baseline_accepted_pairs"] == audit["recomputed_accepted_pairs"]
                        else "FAIL",
                    "first_mismatch": json.dumps(mismatch_rows[:3], ensure_ascii=False),
                })
                if mismatch_rows or audit["baseline_accepted_pairs"] != audit["recomputed_accepted_pairs"]:
                    raise ValueError(
                        f"Baseline reproduction failed for {cohort}: "
                        f"{len(mismatch_rows)} label mismatches; "
                        f"accepted pairs {audit['baseline_accepted_pairs']} vs "
                        f"{audit['recomputed_accepted_pairs']}"
                    )

    # Confirm frozen prediction truth is exactly the baseline label on its case keys.
    for cohort in COHORTS:
        baseline = cohort_config_labels[(cohort, "baseline")]
        baseline_by_key = {case_key(r): r for r in baseline}
        cohort_predictions = pred_by_cohort.get(cohort, [])
        if not cohort_predictions:
            raise ValueError(f"No frozen predictions for {cohort}")
        for pred in cohort_predictions:
            key = case_key(pred)
            if key not in baseline_by_key:
                raise ValueError(f"Prediction case absent from GED labels: {cohort} {key}")
            if pred["y_true"] != baseline_by_key[key]["label"]:
                raise ValueError(f"Frozen y_true differs from baseline GED label: {cohort} {key}")
        units = {(r["model"], r["seed"]) for r in cohort_predictions}
        if len(units) != 21:
            raise ValueError(f"Expected 7 models x 3 seeds for {cohort}; found {len(units)}")

    for cohort in COHORTS:
        baseline = cohort_config_labels[(cohort, "baseline")]
        baseline_by_key = {case_key(r): r for r in baseline}
        cohort_predictions = pred_by_cohort[cohort]
        for config_name, alpha, beta, dissolve in CONFIGS:
            current = cohort_config_labels[(cohort, config_name)]
            current_by_key = {case_key(r): r for r in current}
            counts = Counter()
            changed = 0
            for old in baseline:
                new = current_by_key[case_key(old)]
                old_status, new_status = old["status"], new["status"]
                counts[f"{old_status}_to_{new_status}"] += 1
                if old["label"] != new["label"]:
                    changed += 1

            eligible_to_unresolved = counts["eligible_to_unresolved"]
            unresolved_to_eligible = counts["unresolved_to_eligible"]
            censored_count = counts["censored_to_censored"]
            all_label_sensitivity.append({
                "cohort": cohort, "config": config_name,
                "alpha": alpha, "beta": beta, "dissolve": dissolve,
                "total_cases": len(current), "label_changes": changed,
                "eligible_to_unresolved": eligible_to_unresolved,
                "unresolved_to_eligible": unresolved_to_eligible,
                "eligible_to_censored": counts["eligible_to_censored"],
                "unresolved_to_censored": counts["unresolved_to_censored"],
                "censored_cases": censored_count,
                "reason_changes": sum(
                    old["reason"] != current_by_key[case_key(old)]["reason"]
                    for old in baseline
                ),
            })

            eligible_count = sum(r["status"] == "eligible" for r in current)
            unresolved_count = sum(r["status"] == "unresolved" for r in current)
            all_coverage.append({
                "cohort": cohort, "config": config_name,
                "alpha": alpha, "beta": beta, "dissolve": dissolve,
                "total_cases": len(current),
                "eligible": eligible_count,
                "unresolved": unresolved_count,
                "censored": sum(r["status"] == "censored" for r in current),
                "baseline_eligible_now_unresolved": eligible_to_unresolved,
                "baseline_unresolved_now_eligible": unresolved_to_eligible,
            })

            for event in (*EVENTS, "unresolved", "censored"):
                all_class_counts.append({
                    "cohort": cohort, "config": config_name,
                    "alpha": alpha, "beta": beta, "dissolve": dissolve,
                    "class_or_status": event,
                    "count": sum(
                        (r["label"] if r["status"] == "eligible" else r["status"]) == event
                        for r in current
                    ),
                })

            for (model, seed) in sorted({
                (r["model"], r["seed"]) for r in cohort_predictions
            }):
                model_rows = [
                    r for r in cohort_predictions
                    if r["model"] == model and r["seed"] == seed
                ]
                retained = [
                    r for r in model_rows
                    if current_by_key[case_key(r)]["status"] == "eligible"
                ]
                original_score = confusion_score(model_rows, "y_true")
                common_original_score = confusion_score(retained, "y_true")
                alt_rows = []
                for pred in retained:
                    alt = current_by_key[case_key(pred)]
                    alt_rows.append({**pred, "alt_y_true": alt["label"]})
                alternative_score = confusion_score(alt_rows, "alt_y_true")
                all_model_f1.append({
                    "cohort": cohort, "config": config_name,
                    "alpha": alpha, "beta": beta, "dissolve": dissolve,
                    "model": model, "seed": seed,
                    "original_n": original_score["n"],
                    "retained_n": common_original_score["n"],
                    "removed_from_scored_set": original_score["n"] - common_original_score["n"],
                    "original_macro_f1_six": original_score["macro_f1_six"],
                    "common_original_macro_f1_six": common_original_score["macro_f1_six"],
                    "alternative_macro_f1_six": alternative_score["macro_f1_six"],
                    "selection_delta": common_original_score["macro_f1_six"] - original_score["macro_f1_six"],
                    "label_delta": alternative_score["macro_f1_six"] - common_original_score["macro_f1_six"],
                    "total_delta": alternative_score["macro_f1_six"] - original_score["macro_f1_six"],
                    "original_confusion": original_score["confusion"],
                    "common_original_confusion": common_original_score["confusion"],
                    "alternative_confusion": alternative_score["confusion"],
                })

    output_dir.mkdir(parents=True, exist_ok=False)
    write_csv(output_dir / "baseline_validation.csv", all_baseline_validation)
    write_csv(output_dir / "label_sensitivity.csv", all_label_sensitivity)
    write_csv(output_dir / "coverage_sensitivity.csv", all_coverage)
    write_csv(output_dir / "model_f1_sensitivity.csv", all_model_f1)
    write_csv(output_dir / "class_sensitivity.csv", all_class_counts)
    summary = {
        "status": "complete",
        "scope": "GED threshold sensitivity on aggregate handoff evidence; no model refits",
        "event_order": list(EVENTS),
        "configs": [
            {"name": name, "alpha": alpha, "beta": beta, "dissolve": dissolve}
            for name, alpha, beta, dissolve in CONFIGS
        ],
        "cohorts": list(COHORTS),
        "prediction_rows": len(predictions),
        "baseline_validation": all_baseline_validation,
        "output_directory": str(output_dir),
        "interpretation": (
            "F1 is recomputed only on frozen prediction cases retained as eligible. "
            "Newly eligible cases without frozen predictions are not scored. "
            "Selection and label effects are reported separately."
        ),
    }
    with (output_dir / "run_summary.json").open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(summary, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write("\n")

    print(json.dumps({
        "status": "complete",
        "output_directory": str(output_dir),
        "baseline_validation": all_baseline_validation,
        "sensitivity_rows": {
            "label": len(all_label_sensitivity),
            "coverage": len(all_coverage),
            "model_f1": len(all_model_f1),
            "class": len(all_class_counts),
        },
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, KeyError) as exc:
        raise SystemExit(f"GED sensitivity failed: {exc}")
