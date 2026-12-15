"""Independent re-check of leakage, coverage denominators and paired month-block CIs.

The module reads frozen tables only. It never fits a model, edits a label or
changes a prediction. Every check returns plain data frames so that the CLI in
``scripts/recheck_leakage_coverage_ci.py`` can write them unchanged.

The bootstrap here is re-implemented on purpose instead of importing the team
evaluators, so that agreement with ``locked_metrics`` and
``cross_cohort_comparison`` is evidence rather than a tautology.
"""

from __future__ import annotations

from itertools import combinations
from typing import Iterable, Sequence

import numpy as np
import pandas as pd

LABELS = ("stable", "grow", "shrink", "merge", "split", "dissolve")
SAMPLE_KEY = ["reference_id", "feature_month", "community_id", "label_month", "label_reference_id"]
SIZE_BINS = [(2, 2, "2"), (3, 4, "3-4"), (5, 20, "5-20"), (21, None, ">20")]
RESOLVED_REASONS = {
    "below_dissolve_threshold",
    "multiple_predecessors",
    "multiple_successors",
    "one_to_one_size_comparison",
}
UNRESOLVED_REASON = "weak_overlap_unresolved"
CENSORED_REASON = "final_snapshot_censored"
# Columns that carry the outcome or its derivations and must never be model inputs.
FORBIDDEN_INPUTS = {"label", "y_true", "y_pred", "eligible", "reason", "label_month", "label_reference_id"}


def month_shift(month: str, k: int) -> str:
    """Return ``YYYY-MM`` shifted by ``k`` calendar months."""
    year, mon = (int(part) for part in month.split("-"))
    index = year * 12 + (mon - 1) + k
    return f"{index // 12:04d}-{index % 12 + 1:02d}"


def _check(rows: list, area: str, name: str, observed, expected, passed: bool, note: str = "") -> None:
    rows.append({"area": area, "check": name, "observed": observed, "expected": expected,
                 "passed": bool(passed), "note": note})


# --------------------------------------------------------------------------- leakage
def leakage_checks(
    labels: pd.DataFrame,
    features: pd.DataFrame,
    samples: pd.DataFrame,
    predictions: pd.DataFrame,
    protocol: dict,
    *,
    cohort: str,
) -> pd.DataFrame:
    """Cutoff, join, eligibility, input-list and matched-sample checks for one cohort."""
    rows: list[dict] = []
    area = f"leakage:{cohort}"

    next_month = labels.feature_month.map(lambda m: month_shift(m, 1))
    bad = int((labels.label_month != next_month).sum())
    _check(rows, area, "label_month == feature_month + 1 (labels)", bad, 0, bad == 0)

    pnext = predictions.feature_month.map(lambda m: month_shift(m, 1))
    bad = int((predictions.label_month != pnext).sum())
    _check(rows, area, "label_month == feature_month + 1 (predictions)", bad, 0, bad == 0)

    if "available_through_month" in features:
        bad = int((features.available_through_month > features.feature_month).sum())
        _check(rows, area, "available_through_month <= feature_month", bad, 0, bad == 0)

    fields = sorted({f for group in protocol.get("fields", {}).values() for f in group}
                    | {f for group in protocol.get("variants", {}).values() for f in group})
    forbidden = sorted(set(fields) & FORBIDDEN_INPUTS)
    _check(rows, area, "declared model inputs contain no outcome column", ",".join(forbidden) or "none",
           "none", not forbidden)
    missing = sorted(set(fields) - set(samples.columns))
    _check(rows, area, "declared model inputs exist in samples", ",".join(missing) or "none", "none",
           not missing)

    test_start = protocol.get("test_start")
    if test_start:
        early = int((predictions.label_month < test_start).sum())
        windowed = "window" in predictions
        if windowed:
            early = int(((predictions.label_month < test_start) & (predictions.window == "main")).sum())
        _check(rows, area, "main-window predictions start at test_start", early, 0, early == 0,
               f"test_start={test_start}")
        main = predictions[predictions.window == "main"] if windowed else predictions
        last_dev_label = samples.loc[samples.label_month < test_start, "label_month"].max()
        first_test_feature = main.feature_month.min()
        _check(rows, area, "last fit/validation label month <= first test feature month",
               f"{last_dev_label} vs {first_test_feature}", "<=",
               bool(last_dev_label <= first_test_feature),
               "labels used for fitting/selection are observable before the first test forecast")

    group_cols = ["model", "seed"] + (["window"] if "window" in predictions else [])
    dup = int(predictions.duplicated(SAMPLE_KEY + group_cols).sum())
    _check(rows, area, "duplicate prediction rows", dup, 0, dup == 0)

    label_key = labels.set_index(SAMPLE_KEY) if "label_reference_id" in labels else None
    if label_key is not None:
        dup = int(labels.duplicated(SAMPLE_KEY).sum())
        _check(rows, area, "duplicate label keys", dup, 0, dup == 0)
        joined = predictions.merge(labels[SAMPLE_KEY + ["label", "eligible"]], on=SAMPLE_KEY,
                                   how="left", validate="many_to_one", indicator=True)
        orphan = int((joined._merge != "both").sum())
        _check(rows, area, "predictions without a label row", orphan, 0, orphan == 0)
        mismatch = int((joined.y_true != joined.label).sum())
        _check(rows, area, "y_true differs from frozen label", mismatch, 0, mismatch == 0)
        inel = int((joined.eligible != 1).sum())
        _check(rows, area, "predictions on ineligible (unresolved/censored) rows", inel, 0, inel == 0)

    if "label" in samples and label_key is not None:
        merged = samples.merge(labels[SAMPLE_KEY + ["label"]], on=SAMPLE_KEY, how="left",
                               suffixes=("", "_frozen"))
        bad = int((merged.label != merged.label_frozen).sum())
        _check(rows, area, "samples.label equals labels.label", bad, 0, bad == 0)

    common = [c for c in features.columns if c in samples.columns and c not in SAMPLE_KEY
              and c not in {"available_through_month", "size"}]
    if common and "available_through_month" in features:
        key = ["reference_id", "feature_month", "community_id"]
        merged = samples[key + common].merge(features[key + common], on=key, how="left",
                                             suffixes=("", "_f"))
        diff = 0
        for col in common:
            a, b = merged[col], merged[f"{col}_f"]
            both_nan = a.isna() & b.isna()
            if pd.api.types.is_numeric_dtype(a) and pd.api.types.is_numeric_dtype(b):
                diff += int((~both_nan & ~np.isclose(a.fillna(0), b.fillna(0), equal_nan=True)).sum())
            else:
                diff += int((~both_nan & (a.astype(str) != b.astype(str))).sum())
        _check(rows, area, "sample feature values equal month-t feature table", diff, 0, diff == 0,
               f"{len(common)} shared feature columns")

    sets = {k: frozenset(map(tuple, g[SAMPLE_KEY].itertuples(index=False, name=None)))
            for k, g in predictions.groupby(group_cols)}
    by_window: dict = {}
    for k, s in sets.items():
        by_window.setdefault(k[2] if len(k) > 2 else "all", set()).add(s)
    distinct = {w: len(v) for w, v in by_window.items()}
    _check(rows, area, "distinct sample sets per window across model x seed", str(distinct),
           "1 per window", all(v == 1 for v in distinct.values()),
           f"{len(sets)} model/seed groups")
    return pd.DataFrame(rows)


def single_feature_signal(samples: pd.DataFrame, fields: Iterable[str], *, train_before: str,
                          bins: int = 10) -> pd.DataFrame:
    """Normalized mutual information between each input and the label on fit months only.

    A value close to 1 would mean one input almost determines the label, which is
    the usual symptom of an outcome leaking into features. Informational, not a proof.
    """
    data = samples[samples.label_month < train_before]
    y = data.label.astype(str)
    hy = _entropy(y.value_counts(normalize=True).to_numpy())
    out = []
    for field in fields:
        x = data[field]
        if pd.api.types.is_numeric_dtype(x) and x.nunique(dropna=True) > bins:
            x = pd.qcut(x.rank(method="first"), bins, labels=False)
        x = x.astype(str)
        joint = pd.crosstab(x, y, normalize=True).to_numpy()
        px, py = joint.sum(1, keepdims=True), joint.sum(0, keepdims=True)
        with np.errstate(divide="ignore", invalid="ignore"):
            mi = np.nansum(joint * np.log(joint / (px @ py)))
        out.append({"feature": field, "n_fit_rows": len(data), "nmi_label": float(mi / hy) if hy else 0.0})
    return pd.DataFrame(out).sort_values("nmi_label", ascending=False, ignore_index=True)


def _entropy(p: np.ndarray) -> float:
    p = p[p > 0]
    return float(-(p * np.log(p)).sum())


# -------------------------------------------------------------------------- coverage
def _status(labels: pd.DataFrame) -> pd.Series:
    status = pd.Series("other", index=labels.index)
    status[labels.reason.isin(RESOLVED_REASONS) & (labels.eligible == 1)] = "eligible"
    status[labels.reason == UNRESOLVED_REASON] = "unresolved"
    status[labels.reason == CENSORED_REASON] = "censored"
    return status


def size_stratum(size: pd.Series) -> pd.Series:
    out = pd.Series("<2", index=size.index, dtype=object)
    for low, high, name in SIZE_BINS:
        mask = size >= low if high is None else size.between(low, high)
        out[mask] = name
    return out


def split_of(label_month: pd.Series, protocol: dict) -> pd.Series:
    val, test = protocol["validation_start"], protocol["test_start"]
    return pd.Series(np.select([label_month < val, label_month < test], ["fit", "validation"], "test"),
                     index=label_month.index)


def coverage_table(labels: pd.DataFrame, by: Sequence[str] | None = None) -> pd.DataFrame:
    """Community-month and member-month coverage, censored counted separately.

    coverage = eligible / (eligible + unresolved); censored rows are excluded from the
    denominator and reported in their own column. Member-month weights each row by size,
    so repeated users across months are counted once per month.
    """
    data = labels.assign(status=_status(labels))
    other = int((data.status == "other").sum())
    if other:
        raise ValueError(f"{other} label rows have an unknown eligibility reason")
    keys = list(by or [])
    if not keys:
        data["scope"] = "all"
        keys = ["scope"]
    grouped = data.groupby(keys + ["status"]).agg(n=("size", "size"), members=("size", "sum"))
    wide = grouped.unstack("status", fill_value=0)
    out = pd.DataFrame(index=wide.index)
    for kind in ("eligible", "unresolved", "censored"):
        out[kind] = wide["n"][kind] if kind in wide["n"] else 0
        out[f"{kind}_members"] = wide["members"][kind] if kind in wide["members"] else 0
    denom = out.eligible + out.unresolved
    out["community_month_coverage"] = np.where(denom > 0, out.eligible / denom.where(denom > 0, 1), np.nan)
    mdenom = out.eligible_members + out.unresolved_members
    out["member_month_coverage"] = np.where(mdenom > 0, out.eligible_members / mdenom.where(mdenom > 0, 1),
                                            np.nan)
    return out.reset_index()


def size_distribution(labels: pd.DataFrame) -> pd.DataFrame:
    """Quantiles of community size by eligibility status (not only the median)."""
    data = labels.assign(status=_status(labels))
    qs = [0.1, 0.25, 0.5, 0.75, 0.9, 0.99]
    rows = []
    for status, group in data.groupby("status"):
        row = {"status": status, "n": len(group), "mean": group["size"].mean()}
        row.update({f"q{int(q * 100)}": group["size"].quantile(q) for q in qs})
        row["share_size_2"] = float((group["size"] == 2).mean())
        rows.append(row)
    return pd.DataFrame(rows)


# --------------------------------------------------------------------- metrics / CI
def confusion(y_true: Sequence[str], y_pred: Sequence[str]) -> np.ndarray:
    index = {label: i for i, label in enumerate(LABELS)}
    m = np.zeros((6, 6), dtype=np.int64)
    for t, p in zip(y_true, y_pred):
        m[index[t], index[p]] += 1
    return m


def macro_f1_six(m: np.ndarray) -> float:
    """Macro-F1 over all six classes; absent classes contribute F1 = 0."""
    tp = np.diag(m).astype(float)
    support, predicted = m.sum(1), m.sum(0)
    precision = np.divide(tp, predicted, out=np.zeros(6), where=predicted > 0)
    recall = np.divide(tp, support, out=np.zeros(6), where=support > 0)
    denom = precision + recall
    f1 = np.divide(2 * precision * recall, denom, out=np.zeros(6), where=denom > 0)
    return float(f1.mean())


def macro_f1_present(m: np.ndarray) -> float:
    """Macro-F1 over classes present in truth or prediction (scikit-learn default)."""
    tp = np.diag(m).astype(float)
    support, predicted = m.sum(1), m.sum(0)
    present = (support + predicted) > 0
    precision = np.divide(tp, predicted, out=np.zeros(6), where=predicted > 0)
    recall = np.divide(tp, support, out=np.zeros(6), where=support > 0)
    denom = precision + recall
    f1 = np.divide(2 * precision * recall, denom, out=np.zeros(6), where=denom > 0)
    return float(f1[present].mean()) if present.any() else 0.0


def monthly_confusions(predictions: pd.DataFrame, models: Iterable[str]) -> dict:
    out = {}
    sub = predictions[predictions.model.isin(list(models))]
    for (model, seed, month), g in sub.groupby(["model", "seed", "label_month"]):
        out[(model, int(seed), month)] = confusion(g.y_true, g.y_pred)
    return out


def calendar_months(observed: Iterable[str]) -> list[str]:
    observed = sorted(set(observed))
    months, current = [], observed[0]
    while current <= observed[-1]:
        months.append(current)
        current = month_shift(current, 1)
    return months


def block_bootstrap(
    cms: dict,
    models: Sequence[str],
    seeds: Sequence[int],
    months: Sequence[str],
    *,
    pairs: Sequence[tuple[str, str]] | None = None,
    draws: int = 2000,
    block_length: int = 3,
    seed: int = 2026,
    circular: bool = False,
    scorer=macro_f1_six,
) -> pd.DataFrame:
    """Paired moving-block bootstrap of seed-averaged Macro-F1 differences.

    One month sequence is drawn per replicate and reused for every model and seed.
    Non-circular blocks start in ``[0, n - L]`` (the locked protocol); circular blocks
    wrap around the calendar and are offered only as a sensitivity check.
    """
    months = list(months)
    n = len(months)
    pairs = list(pairs or combinations(models, 2))
    zero = np.zeros((6, 6), dtype=np.int64)
    stack = {(m, s): np.stack([cms.get((m, s, t), zero) for t in months]) for m in models for s in seeds}

    def model_score(model: str, idx: np.ndarray) -> float:
        return float(np.mean([scorer(stack[(model, s)][idx].sum(0)) for s in seeds]))

    full = np.arange(n)
    observed = {m: model_score(m, full) for m in models}
    if n < block_length:
        return pd.DataFrame([{"model_a": a, "model_b": b, "delta": observed[a] - observed[b],
                              "ci_low": np.nan, "ci_high": np.nan, "status": "insufficient_months"}
                             for a, b in pairs])
    rng = np.random.default_rng(seed)
    n_blocks = -(-n // block_length)
    upper = n if circular else n - block_length + 1
    deltas = {p: np.empty(draws) for p in pairs}
    for d in range(draws):
        starts = rng.integers(0, upper, size=n_blocks)
        idx = ((starts[:, None] + np.arange(block_length)[None, :]) % n).ravel()[:n]
        scores = {m: model_score(m, idx) for m in models}
        for a, b in pairs:
            deltas[(a, b)][d] = scores[a] - scores[b]
    rows = []
    for a, b in pairs:
        values = deltas[(a, b)]
        low, high = np.quantile(values, [0.025, 0.975])
        rows.append({"model_a": a, "model_b": b, "delta": observed[a] - observed[b],
                     "ci_low": float(low), "ci_high": float(high),
                     "includes_zero": bool(low <= 0 <= high),
                     "share_draws_positive": float((values > 0).mean()),
                     "draws": draws, "block_length": block_length, "bootstrap_seed": seed,
                     "circular": circular, "n_months": n,
                     "status": "percentile_paired_block_bootstrap"})
    return pd.DataFrame(rows)
