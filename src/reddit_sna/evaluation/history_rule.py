"""Locked history-conditional LR rule for ``history-rule-recheck-20261130-v1``.

The rule routes every evaluation sample by exactly one gate column,
``context_history_missing`` (member-activity history at month t):

* ``0`` -> copy the six probabilities and prediction from ``hier_lr_dynamic``;
* ``1`` -> copy them from ``A_no_dynamics_matched`` (LR without the nine D fields);
* absent, blank, NaN, non-binary or duplicated -> stop, never route.

Lineage (``history_missing`` / ``predecessor_count``, i.e. whether GED accepted a
predecessor) is reported only as a descriptive axis. It never changes the route.

Routing reads a fixed projection of the feature row (keys, gate, lineage and the
availability month). Labels, statuses and model outputs are never read by the
router, so changing anything observed after month t cannot change a branch.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
from collections import Counter
from pathlib import Path
from typing import Iterable, Mapping

from reddit_sna.contracts import next_month

PROTOCOL_ID = "history-rule-recheck-20261130-v1"
PROTOCOL_SHA256 = "d951a789bd3e510f1b87968b1d9a852d4e51b2276c9272c5a4f42a2f23d39611"
RULE_MODEL = "history_conditional_lr_v1"
FULL_MODEL = "hier_lr_dynamic"
NO_D_MODEL = "A_no_dynamics_matched"
RULE_ORIGIN = "history_conditional_rule_copy"
SEEDS = (42, 43, 44)
LABELS = ("stable", "grow", "shrink", "merge", "split", "dissolve")

SAMPLE_KEY = ("reference_id", "feature_month", "community_id", "label_month", "label_reference_id")
ROW_KEY = ("cohort", *SAMPLE_KEY)
GATE_FIELD = "context_history_missing"
LINEAGE_FIELD = "history_missing"
PREDECESSOR_FIELD = "predecessor_count"
AVAILABILITY_FIELD = "available_through_month"
# The only columns the router may see. Anything else (labels, y_true, statuses,
# probabilities) is dropped before routing.
ROUTING_COLUMNS = (*ROW_KEY, GATE_FIELD, LINEAGE_FIELD, PREDECESSOR_FIELD, AVAILABILITY_FIELD)

STATE_AVAILABLE = "history_available"
STATE_ZERO = "history_zero"
STATE_MISSING = "history_data_missing"
STATES = (STATE_AVAILABLE, STATE_ZERO, STATE_MISSING)
STATE_ROUTE = {STATE_AVAILABLE: FULL_MODEL, STATE_ZERO: NO_D_MODEL, STATE_MISSING: ""}

LINEAGE_NEW = "new_community"
LINEAGE_PREDECESSOR = "has_predecessor"
LINEAGES = (LINEAGE_NEW, LINEAGE_PREDECESSOR)


class HistoryRuleError(ValueError):
    """Malformed, duplicated or mismatched input: the run must stop."""


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def verify_protocol(path: str | Path, acknowledged_sha256: str | None = None) -> str:
    """Return the protocol hash; stop unless it equals the locked (and acknowledged) hash."""
    actual = sha256_file(path)
    if actual != PROTOCOL_SHA256:
        raise HistoryRuleError(f"protocol hash {actual} differs from locked {PROTOCOL_SHA256}")
    if acknowledged_sha256 is not None and acknowledged_sha256.strip().lower() != PROTOCOL_SHA256:
        raise HistoryRuleError("acknowledged protocol hash does not match the locked protocol")
    return actual


def _binary(value) -> int | None:
    """Parse a strict 0/1 value; anything else is treated as missing."""
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        number = float(value)
    else:
        text = str(value).strip()
        if not text:
            return None
        try:
            number = float(text)
        except ValueError:
            return None
    if not math.isfinite(number) or number not in (0.0, 1.0):
        return None
    return int(number)


def classify_gate(value) -> str:
    """Map a raw ``context_history_missing`` value to one of the three states."""
    gate = _binary(value)
    if gate is None:
        return STATE_MISSING
    return STATE_AVAILABLE if gate == 0 else STATE_ZERO


def classify_lineage(row: Mapping) -> str:
    """Descriptive lineage axis; inconsistent lineage fields stop the run."""
    flag = _binary(row.get(LINEAGE_FIELD))
    try:
        count = float(str(row.get(PREDECESSOR_FIELD, "")).strip())
    except ValueError:
        count = float("nan")
    if flag is None or not math.isfinite(count) or count < 0 or not count.is_integer():
        raise HistoryRuleError(f"invalid lineage fields for {_key_text(row)}")
    if (flag == 1) != (count == 0):
        raise HistoryRuleError(f"history_missing and predecessor_count disagree for {_key_text(row)}")
    return LINEAGE_NEW if flag == 1 else LINEAGE_PREDECESSOR


def _key(row: Mapping) -> tuple[str, ...]:
    return tuple(str(row.get(name, "")).strip() for name in ROW_KEY)


def _key_text(row: Mapping) -> str:
    return "|".join(_key(row))


def project(row: Mapping) -> dict:
    """Keep only the columns the router is allowed to read."""
    return {name: row[name] for name in ROUTING_COLUMNS if name in row}


def route_features(rows: Iterable[Mapping], *, allow_missing: bool = False) -> list[dict]:
    """Assign state, lineage and source model to each sample (one row per key).

    ``allow_missing=True`` is for counting only: missing gates are reported as
    ``history_data_missing`` with no source model. Applying the rule always uses
    the strict default and stops on the first missing gate.
    """
    routes, seen = [], set()
    for raw in rows:
        row = project(raw)
        key = _key(row)
        if any(not part for part in key):
            raise HistoryRuleError(f"incomplete sample key: {key}")
        if key in seen:
            raise HistoryRuleError(f"duplicate sample key: {'|'.join(key)}")
        seen.add(key)
        feature_month, label_month = row["feature_month"].strip(), row["label_month"].strip()
        try:
            expected = next_month(feature_month)
        except ValueError as error:
            raise HistoryRuleError(f"invalid feature_month for {'|'.join(key)}") from error
        if label_month != expected:
            raise HistoryRuleError(f"label_month must be feature_month+1 for {'|'.join(key)}")
        available = str(row.get(AVAILABILITY_FIELD, "")).strip()
        if available and available != feature_month:
            raise HistoryRuleError(f"gate not available at t for {'|'.join(key)}")
        state = classify_gate(row.get(GATE_FIELD))
        if state == STATE_MISSING and not allow_missing:
            raise HistoryRuleError(f"missing or invalid {GATE_FIELD} for {'|'.join(key)}")
        routes.append(dict(zip(ROW_KEY, key), state=state, lineage=classify_lineage(row),
                           source_model=STATE_ROUTE[state]))
    if not routes:
        raise HistoryRuleError("no feature rows to route")
    return routes


def count_states(routes: Iterable[Mapping]) -> list[dict]:
    """Case counts per cohort x state x lineage, with zero cells kept explicit."""
    routes = list(routes)
    counts = Counter((r["cohort"], r["state"], r["lineage"]) for r in routes)
    table = []
    for cohort in sorted({r["cohort"] for r in routes}):
        total = sum(n for (c, _, _), n in counts.items() if c == cohort)
        for state in STATES:
            for lineage in LINEAGES:
                n = counts[(cohort, state, lineage)]
                table.append(dict(cohort=cohort, state=state, lineage=lineage,
                                  route=STATE_ROUTE[state] or "stop", n=n,
                                  share=round(n / total, 6) if total else 0.0))
    return table


def _check_prediction(row: Mapping) -> None:
    if str(row.get("y_pred", "")).strip() not in LABELS:
        raise HistoryRuleError(f"invalid y_pred for {_key_text(row)}")
    try:
        probabilities = json.loads(row["probabilities"])
    except (KeyError, TypeError, ValueError) as error:
        raise HistoryRuleError(f"unreadable probabilities for {_key_text(row)}") from error
    if (not isinstance(probabilities, list) or len(probabilities) != len(LABELS)
            or not all(isinstance(p, (int, float)) and math.isfinite(p) for p in probabilities)):
        raise HistoryRuleError(f"probabilities must be six finite numbers for {_key_text(row)}")


def apply_rule(routes: Iterable[Mapping], predictions: Iterable[Mapping]) -> list[dict]:
    """Copy each sample/seed row from the routed source model, unchanged.

    Both source models must exist exactly once for every routed key and seed,
    and no source prediction may lack a routed key. No value is recomputed.
    """
    routes = list(routes)
    routed = {_key(r): r for r in routes}
    index: dict[tuple, dict] = {}
    for row in predictions:
        model = str(row.get("model", "")).strip()
        if model not in (FULL_MODEL, NO_D_MODEL):
            continue
        try:
            seed = int(str(row.get("seed", "")).strip())
        except ValueError as error:
            raise HistoryRuleError(f"invalid seed for {_key_text(row)}") from error
        key = _key(row)
        if key not in routed:
            raise HistoryRuleError(f"{model} prediction has no routed sample: {'|'.join(key)}")
        if seed not in SEEDS:
            raise HistoryRuleError(f"unexpected seed {seed}")
        slot = (key, model, seed)
        if slot in index:
            raise HistoryRuleError(f"duplicate prediction: {'|'.join(key)} {model} {seed}")
        index[slot] = dict(row)
    output = []
    for route in routes:
        if route["state"] == STATE_MISSING:
            raise HistoryRuleError(f"cannot apply rule with missing gate: {_key_text(route)}")
        key = _key(route)
        for seed in SEEDS:
            for model in (FULL_MODEL, NO_D_MODEL):
                if (key, model, seed) not in index:
                    raise HistoryRuleError(f"missing {model} seed {seed} for {'|'.join(key)}")
            source = index[(key, route["source_model"], seed)]
            _check_prediction(source)
            output.append({**source, "model": RULE_MODEL, "prediction_origin": RULE_ORIGIN,
                           "source_model": route["source_model"], "history_state": route["state"]})
    return output


def read_csv(path: str | Path) -> tuple[list[str], list[dict]]:
    with open(path, newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        return list(reader.fieldnames or []), list(reader)


def write_csv(path: str | Path, rows: list[dict], fieldnames: Iterable[str] | None = None) -> None:
    fieldnames = list(fieldnames or (rows[0].keys() if rows else []))
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def _new_directory(path: str | Path) -> Path:
    path = Path(path)
    if path.exists():
        raise HistoryRuleError(f"output directory already exists: {path}")
    path.mkdir(parents=True)
    return path


def _package_cohorts(package: Path) -> tuple[dict, str]:
    protocol_path = package / "protocol.json"
    digest = verify_protocol(protocol_path)
    protocol = json.loads(protocol_path.read_text(encoding="utf-8"))
    return protocol, digest


def _cohort_features(package: Path, cohort: str) -> tuple[Path, list[dict]]:
    path = package / cohort / "features.csv"
    _, rows = read_csv(path)
    for row in rows:
        if str(row.get("cohort", "")).strip() != cohort:
            raise HistoryRuleError(f"{path} contains a row for another cohort")
    return path, rows


def write_state_counts(package: str | Path, output: str | Path) -> dict:
    """Count cases per state on the real cohorts. Reads only ``features.csv``.

    Labels, statuses and predictions are not opened. Gate totals are checked
    against the locked protocol counts before anything is written.
    """
    package = Path(package)
    protocol, digest = _package_cohorts(package)
    routes, inputs, checks = [], {}, {}
    for cohort, spec in sorted(protocol["cohorts"].items()):
        path, rows = _cohort_features(package, cohort)
        inputs[f"{cohort}/features.csv"] = sha256_file(path)
        cohort_routes = route_features(rows, allow_missing=True)
        gates = Counter(r["state"] for r in cohort_routes)
        observed = {"0": gates[STATE_AVAILABLE], "1": gates[STATE_ZERO]}
        expected = {k: int(v) for k, v in spec["history_gate_counts"].items()}
        checks[cohort] = dict(n_samples=len(cohort_routes), expected_n_samples=spec["n_samples"],
                              gate_counts=observed, expected_gate_counts=expected,
                              missing_gate=gates[STATE_MISSING],
                              matches_protocol=(len(cohort_routes) == spec["n_samples"]
                                                and observed == expected and not gates[STATE_MISSING]))
        routes.extend(cohort_routes)
    table = count_states(routes)
    out = _new_directory(output)
    write_csv(out / "state_counts.csv", table)
    summary = dict(protocol_id=PROTOCOL_ID, protocol_sha256=digest, rule=RULE_MODEL,
                   inputs_sha256=inputs, files_read=sorted(inputs), labels_read=False,
                   predictions_read=False, cohort_checks=checks,
                   all_match_protocol=all(c["matches_protocol"] for c in checks.values()))
    (out / "state_counts.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary


def write_rule_predictions(package: str | Path, predictions: str | Path, output: str | Path,
                           acknowledged_sha256: str) -> dict:
    """Apply the locked rule to a package after explicit protocol-hash acknowledgement."""
    package = Path(package)
    verify_protocol(package / "protocol.json", acknowledged_sha256)
    protocol = json.loads((package / "protocol.json").read_text(encoding="utf-8"))
    routes = []
    for cohort in sorted(protocol["cohorts"]):
        routes.extend(route_features(_cohort_features(package, cohort)[1]))
    fieldnames, rows = read_csv(predictions)
    rule_rows = apply_rule(routes, rows)
    out = _new_directory(output)
    extra = [name for name in ("source_model", "history_state") if name not in fieldnames]
    write_csv(out / "rule_predictions.csv", rule_rows, [*fieldnames, *extra])
    combined = [{**row, "source_model": "", "history_state": ""} for row in rows] + rule_rows
    write_csv(out / "predictions_with_rule.csv", combined, [*fieldnames, *extra])
    summary = dict(protocol_id=PROTOCOL_ID, protocol_sha256=PROTOCOL_SHA256,
                   acknowledged_sha256=acknowledged_sha256.strip().lower(), rule=RULE_MODEL,
                   predictions_sha256=sha256_file(predictions), rule_rows=len(rule_rows),
                   routes=dict(Counter(r["source_model"] for r in routes)))
    (out / "rule_run.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary
