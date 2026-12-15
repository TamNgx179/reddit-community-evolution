"""Reconcile a report with frozen predictions, partitions and diagnostic evidence.

This module never fits a model or changes tracker labels. Supports count unique
community-months, while metrics average over model seeds on those same cases.
"""

from collections import Counter, defaultdict
import csv
import hashlib
import json
from pathlib import Path

import numpy as np

from reddit_sna.contracts import next_month
from reddit_sna.evaluation.activity_forecast import evaluate_activity_predictions
from reddit_sna.evaluation.research import EVENTS, KEY, score


def prediction_evidence(rows, seeds, models, months, primary, contrasts,
                        draws=2000, block_length=3, bootstrap_seed=2026):
    """Validate the entire inventory before computing any matched contrast.

    Reuse the study evaluator's paired moving-block algorithm. Each resample
    uses identical month indices for both models and every seed. Seeds remain
    repeated fits, not extra independent observations. A contrast is descriptive
    unless its interval and measurement interpretation justify a stronger claim.
    """
    if not seeds or len(set(seeds)) != len(seeds) or len(set(models)) != len(models):
        raise ValueError("Unique nonempty seeds and model inventory required")
    if not contrasts or primary in contrasts or not set(contrasts) <= set(models):
        raise ValueError("Contrasts must name available non-primary models")
    if (months != sorted(set(months)) or not months
            or any(next_month(a) != b for a, b in zip(months, months[1:]))):
        raise ValueError("Contiguous ordered evaluation months required")
    if draws < 1 or block_length < 1 or len(months) < 3 * block_length:
        raise ValueError("Positive draws and at least three temporal blocks required")
    if any(row.get('window', 'final') != 'final' for row in rows):
        raise ValueError("Report evidence requires the frozen final window only")
    evaluated = {}
    for reference in contrasts:
        evaluated[reference] = evaluate_activity_predictions(
            rows, seeds, models, months, primary, reference,
            [m for m in models if m != primary], draws, block_length, bootstrap_seed)
    groups = defaultdict(list)
    for row in rows:
        groups[row['model'], int(row['seed'])].append(row)
    class_seed, class_mean, overall, confusion = [], [], [], []
    metrics = {unit: score(values) for unit, values in groups.items()}
    for model in models:
        for seed in seeds:
            metric = metrics[model, seed]
            overall.append(dict(model=model, seed=seed, unique_cases=metric['n'],
                                macro_f1=metric['macro_f1_six']))
            for event in EVENTS:
                values = metric['per_class'][event]
                ix = EVENTS.index(event)
                class_seed.append(dict(model=model, seed=seed, event=event, **values,
                    to_dissolve=metric['confusion'][ix][EVENTS.index('dissolve')]))
                for target, count in zip(EVENTS, metric['confusion'][ix]):
                    confusion.append(dict(model=model, seed=seed, true_event=event,
                                          predicted_event=target, count=count))
        for event in EVENTS:
            selected = [r for r in class_seed if r['model'] == model and r['event'] == event]
            supports = {r['support'] for r in selected}
            if len(supports) != 1:
                raise ValueError("Seed repetitions must preserve unique event support")
            class_mean.append(dict(model=model, event=event, support=supports.pop(),
                **{f'{name}_mean': float(np.mean([r[name] for r in selected]))
                   for name in ('precision', 'recall', 'f1', 'to_dissolve')}))
    comparisons = []
    for reference, result in evaluated.items():
        interval = result['intervals'][reference]
        comparisons.append(dict(primary=primary, reference=reference,
            primary_macro_f1=result['mean_macro_f1'][primary],
            reference_macro_f1=result['mean_macro_f1'][reference],
            delta=result['delta_vs_champion'], **interval,
            bootstrap_seed=bootstrap_seed, model_seeds=','.join(map(str, seeds))))
    first = rows[0]
    unique = {tuple(r[k] for k in KEY) for r in rows}
    return dict(per_class_seed=class_seed, per_class_mean=class_mean, overall=overall,
        confusion=confusion, contrasts=comparisons,
        inventory=dict(unique_cases=len(unique), seeds=list(seeds), models=list(models),
            months=list(months), window='final', reference_id=first['reference_id'],
            label_reference_id=first['label_reference_id'],
            aggregation='mean of per-seed metrics on identical unique cases',
            bootstrap='paired moving month blocks shared across models and seeds'))


def community_summary(membership, month):
    """Summarize the complete partition, never the explorer's displayed subset."""
    owners, references = {}, set()
    for row in membership:
        if (row['month'] != month or not row['user_id'] or not row['community_id']
                or not row['reference_id']):
            raise ValueError("Invalid monthly membership")
        if row['user_id'] in owners:
            raise ValueError("Duplicate member in hard partition")
        owners[row['user_id']] = row['community_id']
        references.add(row['reference_id'])
    if not owners or len(references) != 1:
        raise ValueError("One nonempty partition reference required")
    sizes = sorted(Counter(owners.values()).values())
    return dict(month=month, reference_id=references.pop(), communities=len(sizes),
        assigned_users=len(owners), minimum=min(sizes), median=float(np.median(sizes)),
        p90=float(np.quantile(sizes, .9)), largest=max(sizes),
        largest_member_fraction=max(sizes) / len(owners),
        groups_le4=sum(v <= 4 for v in sizes),
        members_le4=sum(v for v in sizes if v <= 4),
        scope='all seed-0 reply-endpoint communities in this cohort month')


def write_tables(output, evidence, inputs):
    """Write new evidence only, binding every input and output to SHA-256.

    Refuse overwrites so a later run cannot silently replace a reviewed result.
    Input paths are supplied explicitly and hashed independently of the caller.
    """
    output = Path(output)
    if output.exists():
        raise FileExistsError('Evidence output already exists')
    hashes = {}
    for name, raw in inputs.items():
        path = Path(raw)
        if not path.is_file():
            raise FileNotFoundError(f'Required evidence input missing: {name}')
        # Logical input IDs remain portable across machines. Do not publish a
        # coordinator's absolute home path or raw reviewer packet contents.
        hashes[name] = dict(file_name=path.name, sha256=file_hash(path))
    output.mkdir(parents=True)
    for name, rows in evidence.items():
        if isinstance(rows, list) and rows and all(isinstance(r, dict) for r in rows):
            with (output / f'{name}.csv').open('x', encoding='utf-8', newline='') as handle:
                writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)
        else:
            (output / f'{name}.json').write_text(json.dumps(rows, indent=2), encoding='utf-8')
    manifest = dict(schema_version=1, purpose='frozen-output report evidence, no refitting',
        inputs=hashes, outputs={p.name: file_hash(p) for p in sorted(output.iterdir())})
    (output / 'manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    return manifest


def file_hash(path):
    """Stream large graph inputs without retaining their bytes in memory."""
    digest = hashlib.sha256()
    with Path(path).open('rb') as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def diagnostic_case(case, tracker, adjudication):
    """Recount focal member/edge evidence without generating a reviewer label.

    The display is a diagnostic example selected for disagreement, not a random
    sample estimating tracker accuracy. Use local A/B/C labels in the figure.
    """
    if (case['case_id'] != tracker['case_id']
            or case['case_id'] != adjudication['case_id']):
        raise ValueError('Diagnostic case IDs must agree')
    focal = sorted(case['current_groups'][case['focal_source']])
    if not focal or len(set(focal)) != len(focal):
        raise ValueError('Unique nonempty focal membership required')
    ownership = {}
    for cid, members in case['next_groups'].items():
        for member in members:
            if member in ownership:
                raise ValueError('Target memberships must be a hard partition')
            ownership[member] = cid
    def internal(edges):
        output = {}
        for edge in edges:
            if edge['source'] in focal and edge['target'] in focal:
                key = tuple(sorted((edge['source'], edge['target'])))
                weight = float(edge['weight'])
                if key[0] == key[1] or key in output or not np.isfinite(weight) or weight <= 0:
                    raise ValueError('Unique positive undirected focal edges required')
                output[key] = weight
        return output
    before, after = internal(case['source_incident_edges']), internal(case['target_incident_edges'])
    retained = sum(member in ownership for member in focal)
    targets = Counter(ownership[u] for u in focal if u in ownership)
    names = {u: chr(65 + i) for i, u in enumerate(focal)}
    return dict(case_id=case['case_id'], feature_month=case['feature_month'],
        label_month=case['label_month'], source_members=len(focal), observed_members=retained,
        target_sizes={cid: len(case['next_groups'][cid]) for cid in targets},
        target_overlap=dict(targets), edges_before=len(before), edges_after=len(after),
        persistent_edges=len(set(before) & set(after)), tracker_label=tracker['label'] or 'unresolved',
        reviewed_label=adjudication['final_label'],
        display_edges_before=[dict(source=names[u], target=names[v], weight=w) for (u,v),w in before.items()],
        display_edges_after=[dict(source=names[u], target=names[v], weight=w) for (u,v),w in after.items()],
        selection='main-0010, existing adjudicated diagnostic disagreement about a large successor',
        scope='focal users and their mutual edges only, not the entire successor graph',
        interpretation='Tracker topology and preservation of a focal interaction core measure different properties')
