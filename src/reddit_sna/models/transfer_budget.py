"""Explicit per-head domain/class loss budgets for the fixed activity model.

This adapter leaves the original fitter unchanged. It estimates neither density
ratios nor target test priors. Every weight is determined from training rows.
"""
from collections import Counter
import hashlib
import json

import numpy as np
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from reddit_sna.evaluation.temporal_protocol import EVENTS
from reddit_sna.models.activity_forecast import feature_matrix

CELLS = ("pooled_budget_lr", "domain_budget_lr", "domain_budget_scaled_lr",
         "pooled_budget_hgb", "domain_budget_hgb")


def head_weights(labels, domains, policy):
    """Return positive weights with equal class mass and target-sized total mass.

    For domain policy, each available domain gets equal mass inside its class.
    A source-only class retains its explicit provenance, not invented target data.
    """
    if policy not in ("pooled", "domain") or len(labels) != len(domains) or not labels:
        raise ValueError("aligned nonempty head labels/domains and a fixed policy required")
    if any(d not in ("source", "target") for d in domains):
        raise ValueError("unknown training domain")
    target_n = domains.count("target")
    if not target_n:
        raise ValueError("target head has no rows for its loss budget")
    classes, pairs = Counter(labels), Counter(zip(domains, labels))
    weights, inventory = [], []
    for label, domain in zip(labels, domains, strict=True):
        domain_count = sum((d, label) in pairs for d in ("source", "target"))
        denominator = classes[label] if policy == "pooled" else domain_count * pairs[domain, label]
        weights.append(target_n / (len(classes) * denominator))
    values = np.asarray(weights, dtype=float)
    if not np.isfinite(values).all() or (values <= 0).any() or not np.isclose(values.sum(), target_n):
        raise ValueError("invalid or unconserved head weights")
    for label in sorted(classes):
        for domain in ("source", "target"):
            mask = np.asarray([y == label and d == domain for y, d in zip(labels, domains)])
            if mask.any():
                inventory.append(dict(label=label, domain=domain, n=int(mask.sum()),
                    mass=float(values[mask].sum()), source_only=not pairs["target", label]))
    return values, dict(target_n=target_n, classes=len(classes), total_mass=float(values.sum()),
                        policy=policy, groups=inventory)


def _fit_head(matrix, labels, domains, cell, seed):
    """Fit one head, with scaler weighting an independent declared factor."""
    policy = "pooled" if cell.startswith("pooled_") else "domain"
    weights, evidence = head_weights(labels, domains, policy)
    if len(set(labels)) == 1:
        fitted = DummyClassifier(strategy="most_frequent").fit(matrix, labels, sample_weight=weights)
    elif cell.endswith("_lr"):
        weighted_scaler = cell == "domain_budget_scaled_lr"
        # Weighted constant fields can produce a tiny negative variance by roundoff.
        # Validate the resulting statistics explicitly instead of accepting NaNs.
        with np.errstate(invalid="ignore"):
            scaler = StandardScaler().fit(matrix, sample_weight=weights if weighted_scaler else None)
        tolerance = 64*np.finfo(float).eps*np.maximum(1.,scaler.mean_**2)
        if (not np.isfinite(scaler.mean_).all() or not np.isfinite(scaler.var_).all()
                or not np.isfinite(scaler.scale_).all() or (scaler.scale_<=0).any()
                or (scaler.var_<-tolerance).any()):
            raise ValueError("invalid training scaler statistics")
        evidence["roundoff_variance_clamps"] = int((scaler.var_<0).sum())
        scaler.var_ = np.maximum(scaler.var_,0.)
        classifier = LogisticRegression(C=1., class_weight=None, max_iter=3000, random_state=seed)
        classifier.fit(scaler.transform(matrix), labels, sample_weight=weights)
        fitted = Pipeline([("standardscaler", scaler), ("logisticregression", classifier)])
        evidence.update(weighted_scaler=weighted_scaler, scaler_mean=scaler.mean_.tolist(),
                        scaler_variance=scaler.var_.tolist())
    else:
        fitted = HistGradientBoostingClassifier(learning_rate=.05, max_iter=150,
            max_leaf_nodes=7, min_samples_leaf=5, class_weight=None,
            l2_regularization=1., early_stopping=False, random_state=seed)
        fitted.fit(matrix, labels, sample_weight=weights)
    evidence["automatic_class_weight"] = None
    evidence["weights_sha256"] = hashlib.sha256(weights.astype("<f8").tobytes()).hexdigest()
    return fitted, evidence


def fit_transfer_model(rows, fields, cell, seed=42):
    """Produce the original prediction contract with isolated weighted heads."""
    if cell not in CELLS or not rows:
        raise ValueError("nonempty training rows and a declared transfer cell required")
    labels = [row["label"] for row in rows]
    if any(label not in EVENTS for label in labels):
        raise ValueError("unknown event")
    domains = [row["training_domain"] for row in rows]
    settings = dict(estimator="lr" if cell.endswith("_lr") else "hgb", transform="standard")
    matrix = feature_matrix(rows, fields, settings)
    output = dict(fields=tuple(fields), settings=settings, hierarchical=True, seed=seed,
        support=dict(Counter(labels)), latest_train_label=max(r["label_month"] for r in rows),
        fallback=int(len(set(labels)) == 1 or len(set(y for y in labels if y != "dissolve")) < 2), cell=cell)
    gate_labels = ["dissolve" if label == "dissolve" else "other" for label in labels]
    output["gate"], gate_evidence = _fit_head(matrix, gate_labels, domains, cell, seed)
    mask = np.asarray([label != "dissolve" for label in labels])
    if mask.any():
        output["conditional"], conditional_evidence = _fit_head(matrix[mask],
            [label for label in labels if label != "dissolve"],
            [domain for domain, keep in zip(domains, mask) if keep], cell, seed)
    else:
        output["conditional"] = None
        conditional_evidence = dict(status="no_observed_non_dissolve_class")
    output["weight_audit"] = dict(gate=gate_evidence, conditional=conditional_evidence)
    # Hashes bind weights to row order. Numerical arrays are not exported as pickles.
    output["weight_audit"]["training_order_sha256"] = hashlib.sha256(json.dumps(
        [{k:r[k] for k in ("reference_id", "feature_month", "community_id", "label_month", "training_domain")}
         for r in rows], sort_keys=True).encode()).hexdigest()
    return output
