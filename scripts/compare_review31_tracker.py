"""Compare coordinator's reported 31-case scenario with locked tracker labels.

The source is a deliberately sampled diagnostic panel with AI-assisted and
non-independent review. The result is descriptive, not social-label accuracy.
"""

import argparse
from collections import Counter
import csv
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil

LABELS = ('stable', 'grow', 'shrink', 'merge', 'split', 'dissolve', 'unresolved')
HASHES = {
    'cases': '2e08ce323d10cec3ecfa0f01c4fb9b3ac101044b01acb2d0f989e3be8599c628',
    'answer': 'd738df00bac917041295588405b98c5abf8999142285215285b9b9cc5e45847c',
    'a': '934aa0c9614639da38c365a271deda34d344dfa96f524a899816bf0f7fa7c016',
    'b': '5783e08e094e43e08940d166d630d5691e4e61bb23a7813b056f8e31c4cfd6a3',
    'combined': '1f9c77877bbf21d68047aa4704692b497f2e8c5acde6ead81cc743ce3c81f381',
    'choices': '7d7d64dd69c98755a1a8c97b43ce774b7fcf8ac7b01e99d6e2c83d327a2efac9',
    'manifest': '5dfdfb795050e87afd9fc69dd331e132ad76d2d88653e164a9623cdd910931b0',
    'receipt': '484154304e6b3a5d8cd438b30cb371ee6c349e1a83c8ada46b461ce7397f5cc2',
}


def sha256(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def read_csv(path):
    with Path(path).open(encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames or len(set(reader.fieldnames)) != len(reader.fieldnames):
            raise ValueError('Missing or duplicate CSV headers')
        rows = list(reader)
    if any(None in r or any(v is None for v in r.values()) for r in rows):
        raise ValueError('Malformed CSV row')
    return rows


def keyed(rows, name, count=31):
    result = {}
    for row in rows:
        case = row.get('case_id')
        if not isinstance(case, str) or not case.strip() or case in result:
            raise ValueError(f'{name}: duplicate or missing case_id')
        result[case] = row
    if len(result) != count:
        raise ValueError(f'{name}: expected {count} cases')
    return result


def build(combined, first, second, cases, answer, choices):
    """Join verified input rows. ``choices`` are the 19 unilateral decisions."""
    tables = [keyed(rows, name) for name, rows in (
        ('combined', combined), ('reviewer A', first), ('reviewer B', second),
        ('cases', cases), ('tracker', answer))]
    c, a, b, g, t = tables
    if any(set(table) != set(c) for table in tables[1:]):
        raise ValueError('Missing or extra IDs across 31-case inputs')
    proposed = keyed(choices, '19 decisions', count=19)
    rows = []
    for case in sorted(c):
        cr, ar, br, target = c[case], a[case], b[case], t[case]
        if ar.get('reviewer') != 'reviewer_a' or br.get('reviewer') != 'reviewer_b':
            raise ValueError('Unexpected reviewer role')
        la, lb, lc = ar['human_label'], br['human_label'], cr['combined_label']
        if any(x not in LABELS for x in (la, lb, lc)):
            raise ValueError('Invalid reviewer/combined label')
        if cr['label_A'] != la or cr['label_B'] != lb:
            raise ValueError('Coordinator labels do not match locked original forms')
        agrees = la == lb
        if agrees:
            if case in proposed or lc != la or cr['record_status'] != 'matching_original_labels_retained_in_scenario':
                raise ValueError('Matching original label was not retained in scenario')
        else:
            if case not in proposed or lc != proposed[case]['final_label'] or cr['record_status'] != 'reported_agreement_on_proposed_decision':
                raise ValueError('Reported decision differs from the 19-case source')
        machine = target.get('label') or 'unresolved'
        eligible = str(target.get('eligible'))
        if machine not in LABELS or eligible not in ('0', '1') or (eligible == '0') != (machine == 'unresolved'):
            raise ValueError('Invalid tracker eligibility/label')
        rows.append(dict(case_id=case, reviewer_a=la, reviewer_b=lb,
            combined_label=lc, tracker_label=machine, tracker_eligible=eligible,
            tracker_reason=target.get('reason', ''), review_status=cr['record_status'],
            a_b_match=int(agrees), combined_tracker_match=int(lc == machine)))
    if len(proposed) != sum(not r['a_b_match'] for r in rows):
        raise ValueError('19-case source contains unexpected cases')
    return rows


def summarize(rows):
    n = len(rows)
    if not n:
        raise ValueError('Empty comparison')
    count_a = Counter(r['reviewer_a'] for r in rows)
    count_b = Counter(r['reviewer_b'] for r in rows)
    observed = sum(r['a_b_match'] for r in rows) / n
    chance = sum(count_a[label] * count_b[label] for label in LABELS) / (n * n)
    kappa = (observed - chance) / (1 - chance) if chance < 1 else None
    return dict(cases=n, pre_adjudication_agreement_count=sum(r['a_b_match'] for r in rows),
        pre_adjudication_agreement=observed, pre_adjudication_kappa=kappa,
        kappa_note='undefined: degenerate marginals' if kappa is None else 'unweighted Cohen kappa',
        combined_labels=dict(Counter(r['combined_label'] for r in rows)),
        tracker_labels=dict(Counter(r['tracker_label'] for r in rows)),
        combined_tracker_match=sum(r['combined_tracker_match'] for r in rows),
        eligible_tracker=sum(r['tracker_eligible'] == '1' for r in rows),
        eligible_matches=sum(r['combined_tracker_match'] for r in rows if r['tracker_eligible'] == '1'),
        limitations='Diagnostic targeted panel; AI-assisted, not independent human agreement, social ground truth, or population accuracy.')


def write_csv(path, fields, rows):
    with Path(path).open('x', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def run(paths, output):
    output = Path(output).resolve()
    if output.exists():
        raise FileExistsError('Use a new output directory')
    for name, expected in HASHES.items():
        if sha256(paths[name]) != expected:
            raise ValueError(f'Unexpected or changed input: {name}')
    manifest = json.loads(Path(paths['manifest']).read_text(encoding='utf-8'))
    if (manifest.get('seed'), manifest.get('per_stratum'), manifest.get('sampled_cases')) != (20261120, 5, 31):
        raise ValueError('Unexpected packet selection protocol')
    if (manifest['artifact_hashes']['reviewer/cases.json'] != HASHES['cases'] or
            manifest['artifact_hashes']['coordinator/answer_key.json'] != HASHES['answer']):
        raise ValueError('Packet manifest does not bind selected case/key bytes')
    rows = build(read_csv(paths['combined']), read_csv(paths['a']), read_csv(paths['b']),
                 json.loads(Path(paths['cases']).read_text(encoding='utf-8')),
                 json.loads(Path(paths['answer']).read_text(encoding='utf-8')),
                 read_csv(paths['choices']))
    summary = summarize(rows)
    counts = Counter((r['tracker_label'], r['combined_label']) for r in rows)
    eligible = Counter((r['tracker_label'], r['combined_label']) for r in rows if r['tracker_eligible'] == '1')
    output.mkdir(parents=True, exist_ok=False)
    write_csv(output / 'doi_chieu_31_ca.csv', tuple(rows[0]), rows)
    for name, matrix in (('confusion_tracker_vs_combined_all.csv', counts),
                         ('confusion_tracker_vs_combined_eligible.csv', eligible)):
        write_csv(output / name, ('tracker_label', 'combined_label', 'count'),
                  [dict(tracker_label=a, combined_label=b, count=matrix[a, b]) for a in LABELS for b in LABELS])
    summary.update(input_sha256={name: sha256(path) for name, path in paths.items()},
                   generated_utc=datetime.now(timezone.utc).isoformat(),
                   reported_acceptance='Coordinator summary based on Phuc-reported agreement; individual review not certified')
    (output / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    inputs = output / 'inputs'
    inputs.mkdir()
    for name, filename in (('a','reviewer_a_locked.csv'),('b','reviewer_b_locked.csv'),
                           ('combined','combined_31_reported_agreement.csv'),('receipt','tam_receipt_README.md')):
        shutil.copy2(paths[name], inputs / filename)
    for name, expected in HASHES.items():
        if sha256(paths[name]) != expected:
            raise ValueError(f'Input changed during execution: {name}')
    inventory = {p.relative_to(output).as_posix(): sha256(p) for p in sorted(output.rglob('*')) if p.is_file()}
    (output / 'manifest.json').write_text(json.dumps(dict(status='complete', files=inventory), indent=2)+'\n', encoding='utf-8')
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('cases','answer','manifest','a','b','combined','choices','receipt','output'):
        parser.add_argument('--'+name, required=True, type=Path)
    args = parser.parse_args()
    result = run({name:getattr(args,name) for name in ('cases','answer','manifest','a','b','combined','choices','receipt')}, args.output)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
