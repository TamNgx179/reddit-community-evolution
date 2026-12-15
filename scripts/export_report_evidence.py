"""Export report evidence from immutable studies without loading fitted pickles.

Example: python scripts/export_report_evidence.py --artifact-root artifacts
    --output reports/tables/report-evidence-closure
The input artifact root may be outside the checkout. Output is always new.
"""

import argparse
import csv
import gzip
import hashlib
import json
from pathlib import Path
import platform
import zipfile

import numpy as np

from reddit_sna.evaluation.temporal_protocol import PRIMARY, months
from reddit_sna.pipelines.study_preparation import verified
from reddit_sna.pipelines.temporal_study import _complete
from reddit_sna.reporting.evidence_closure import (
    community_summary, diagnostic_case, file_hash, prediction_evidence, write_tables,
)


def read_csv(path):
    with Path(path).open(encoding='utf-8-sig', newline='') as handle:
        return list(csv.DictReader(handle))


def load_frozen(root, inputs, cohort):
    """Verify existing hash bindings and truth/sample alignment independently."""
    root = Path(root).resolve()
    freeze_path = root / 'freeze.json'
    freeze = json.loads(freeze_path.read_text(encoding='utf-8'))
    protocol_path = root / 'protocol.json'
    selection = (root / freeze['selection']).resolve()
    samples = root / 'stages/evaluation-samples/attempt-001'
    evaluation = root / 'stages/evaluation/attempt-001'
    if not selection.is_relative_to(root):
        raise ValueError('Frozen selection path escapes study')
    for directory in (selection, samples, evaluation):
        verified(directory)
    if file_hash(selection / 'complete.json') != freeze['selection_manifest_sha256']:
        raise ValueError('Frozen selection binding mismatch')
    if file_hash(protocol_path) != freeze['protocol_sha256']:
        raise ValueError('Frozen protocol binding mismatch')
    manifest = json.loads((evaluation / 'complete.json').read_text(encoding='utf-8'))
    if (manifest['selection_manifest_sha256'] != file_hash(selection / 'complete.json')
            or manifest['sample_manifest_sha256'] != file_hash(samples / 'complete.json')):
        raise ValueError('Frozen evaluation source binding mismatch')
    protocol = json.loads(protocol_path.read_text(encoding='utf-8'))
    chosen = json.loads((selection / 'selection.json').read_text(encoding='utf-8'))
    predictions = read_csv(evaluation / 'predictions.csv')
    from reddit_sna.evaluation.research import KEY
    expected = {}
    for row in read_csv(samples / 'samples.csv'):
        if row['label_month'] < protocol['test_start']:
            continue
        key = tuple(row[k] for k in KEY)
        if key in expected:
            raise ValueError('Duplicate source sample')
        expected[key] = row
    if {tuple(r[k] for k in KEY) for r in predictions} != set(expected):
        raise ValueError('Frozen predictions and sample populations differ')
    for row in predictions:
        sample = expected[tuple(row[k] for k in KEY)]
        if row['y_true'] != sample['label'] or row['size'] != sample['size']:
            raise ValueError('Frozen prediction truth or size differs from samples')
    for name, path in {'freeze': freeze_path, 'protocol': protocol_path,
            'selection': selection / 'selection.json', 'selection_manifest': selection / 'complete.json',
            'sample_manifest': samples / 'complete.json', 'samples': samples / 'samples.csv',
            'predictions': evaluation / 'predictions.csv', 'evaluation_manifest': evaluation / 'complete.json'}.items():
        inputs[f'{cohort}/{name}'] = path
    return protocol, chosen, predictions, freeze


def plot_diagnostic(case, path):
    """Fixed focal-node positions show edge loss without layout-induced motion."""
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.patches import Ellipse
    count = case['source_members']
    positions = {chr(65+i): (np.cos(2*np.pi*i/count), np.sin(2*np.pi*i/count))
                 for i in range(count)}
    fig, axes = plt.subplots(1, 2, figsize=(8, 3.2))
    for ax, title, edges in zip(axes,
            [case['feature_month'], case['label_month']],
            [case['display_edges_before'], case['display_edges_after']]):
        ax.add_patch(Ellipse((0, 0), 3.2, 3.0, facecolor='#e9eff4', edgecolor='#c4d3df'))
        for edge in edges:
            a, b = positions[edge['source']], positions[edge['target']]
            ax.plot([a[0], b[0]], [a[1], b[1]], color='#176c74', linewidth=2.5, zorder=2)
        for name, (x, y) in positions.items():
            ax.scatter(x, y, s=450, color='#176c74', zorder=3)
            ax.text(x, y, name, ha='center', va='center', color='white', weight='bold', zorder=4)
        ax.set(title=title, xlim=(-1.9, 1.9), ylim=(-1.8, 1.8), aspect='equal')
        ax.axis('off')
    axes[0].text(0, -1.65, f"{count} focal members, {case['edges_before']} internal edges", ha='center', fontsize=10)
    target_size = next(iter(case['target_sizes'].values()))
    axes[1].text(0, -1.65, f"Same {count} members in target n={target_size:,}\n{case['edges_after']} mutual edge remains", ha='center', fontsize=10)
    fig.suptitle('Co-membership in a large target does not establish a persistent interaction core', fontsize=10)
    fig.tight_layout()
    fig.savefig(path, dpi=200, bbox_inches='tight')
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--artifact-root', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError('Evidence output already exists')
    artifact = args.artifact_root.resolve()
    inputs, cohort_rows, cohort_contrasts = {}, [], []
    cohorts = {'full-study': artifact / 'temporal/activity-study-001',
        'political': artifact / 'confirmation/political-cohort-001',
        'ideological': artifact / 'prospective/ideological-001',
        'admissions': artifact / 'prospective/college-admissions-001',
        'hockey': artifact / 'prospective/hockey-community-001'}
    evidence = {}
    for name, root in cohorts.items():
        protocol, selection, predictions, freeze = load_frozen(root, inputs, name)
        references = ['hier_hgb_dynamic']
        if name == 'full-study':
            references += ['hier_hgb_static', 'A_no_dynamics_matched', 'A_flat_matched']
        # Every declared model is validated even if the report shows a smaller view.
        result = prediction_evidence(predictions, protocol['seeds'], selection['models'],
            months(protocol['test_start'], protocol['end']), PRIMARY, references)
        for contrast in result['contrasts']:
            cohort_contrasts.append(dict(cohort=name, **contrast))
        declared = selection['champion']
        selected = selection.get('selected', {})
        dev = selected.get(declared, {}).get('macro_f1')
        # Later cohorts can inherit a champion rather than select it locally.
        policy = selection.get('selection_policy', 'original expanding development selection')
        cohort_rows.append(dict(cohort=name, unique_cases=result['inventory']['unique_cases'],
            label_start=protocol['test_start'], label_end_exclusive=protocol['end'],
            declared_reference=declared, development_macro_f1=dev,
            reference_policy=policy,
            comparison_scope='retrospective frozen-prediction replay, no new unseen certification'))
        if name == 'full-study':
            evidence.update(result)
            main_protocol, main_root, main_freeze = protocol, root, freeze
            main_selection = selection
    evidence['cohort_inventory'] = cohort_rows
    evidence['cohort_contrasts'] = cohort_contrasts
    community_rows, corpora = [], None
    bindings = json.loads((main_root / 'stages/evaluation-samples/attempt-001/complete.json')
                          .read_text(encoding='utf-8'))['input_month_manifests']
    for month in months(main_protocol['start'], main_protocol['end']):
        directory = _complete(main_root, f'month-{month}')
        if directory is None:
            raise ValueError(f'No complete frozen snapshot for {month}')
        if file_hash(directory / 'complete.json') != bindings[month]:
            raise ValueError(f'Snapshot differs from evaluated sample source for {month}')
        verified(directory)
        path = directory / f'memberships/{month}/membership-seed0.csv'
        row = community_summary(read_csv(path), month)
        detection_path = directory / 'detection.json'
        detection = json.loads(detection_path.read_text(encoding='utf-8'))
        canonical = next(r for r in detection['months'][0]['runs'] if r['seed'] == 0)
        if canonical['communities'] != row['communities'] or canonical['assigned_users'] != row['assigned_users']:
            raise ValueError('Partition recount differs from frozen detection')
        row['all_communities_connected'] = canonical['all_communities_connected']
        row['weighted_modularity'] = canonical['modularity']
        community_rows.append(row)
        snapshot_path = directory / 'snapshots.json'
        this_corpora = json.loads(snapshot_path.read_text(encoding='utf-8'))['declared_corpora']
        if corpora is not None and this_corpora != corpora:
            raise ValueError('Source corpus collection changed between snapshots')
        corpora = this_corpora
        for label, source in [('membership', path), ('detection', detection_path),
                              ('manifest', directory / 'complete.json'), ('snapshots', snapshot_path)]:
            inputs[f'full-study/{month}/{label}'] = source
    evidence['community_months'] = community_rows
    evidence['method_details'] = dict(corpora=corpora, main_selected_reference=main_selection['champion'],
        reference_validation_score=main_selection['selected'][main_selection['champion']]['macro_f1'],
        models=main_selection['definitions'], historical_source_hashes=main_freeze['critical_source_hashes'],
        bootstrap_draws=2000, block_length=3, bootstrap_seed=2026,
        graph_scope='one monthly graph across retained corpora within each cohort, shared author identities',
        target_scope='GED-adapted tracker labels, not independent social ground truth')
    packet = artifact / 'diagnostics/midterm2-reference-label-audit-20261031-003/main-reviewer_1.zip'
    key = packet.parent / 'coordinator/answer_key.json'
    report_root = Path(__file__).resolve().parents[1]
    adjudication_path = report_root / 'reports/tables/human-review-20261107/01_agreement_adjudication/adjudication.csv'
    entry = 'main/cases/main-0010.json.gz'
    with zipfile.ZipFile(packet) as archive:
        payload = gzip.decompress(archive.read(entry))
        case = json.loads(payload)
    tracker = next(r for r in json.loads(key.read_text(encoding='utf-8')) if r['case_id'] == 'main-0010')
    adjudication = next(r for r in read_csv(adjudication_path) if r['case_id'] == 'main-0010')
    evidence['diagnostic_case'] = diagnostic_case(case, tracker, adjudication)
    evidence['diagnostic_case']['entry_sha256'] = hashlib.sha256(payload).hexdigest()
    evidence['diagnostic_case']['packet_entry'] = entry
    inputs.update(diagnostic_packet=packet, diagnostic_answer_key=key, adjudication=adjudication_path)
    evidence['runtime'] = dict(python=platform.python_version(), numpy=np.__version__,
        export_script_sha256=file_hash(Path(__file__)),
        evidence_module_sha256=file_hash(report_root / 'src/reddit_sna/reporting/evidence_closure.py'),
        historical_predictions_preserved=True, new_human_annotations_created=False)
    manifest = write_tables(args.output, evidence, inputs)
    figure = args.output / 'diagnostic_community.png'
    plot_diagnostic(evidence['diagnostic_case'], figure)
    manifest['outputs'][figure.name] = file_hash(figure)
    (args.output / 'manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    print(json.dumps(dict(output=str(args.output), cases=evidence['inventory']['unique_cases'],
        contrasts=evidence['contrasts'], diagnostic=evidence['diagnostic_case']), indent=2))


if __name__ == '__main__':
    main()
