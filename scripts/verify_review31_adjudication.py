"""Validate a completed 19-case review against its locked pending template.

This verifies the supplied declarations and file bytes; it cannot independently
prove that the named reviewers actually performed or approved the review.
"""

import argparse
import csv
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path


EVENTS = frozenset(('stable', 'grow', 'shrink', 'merge', 'split', 'dissolve', 'unresolved'))
CONFIDENCE = frozenset(('low', 'medium', 'high'))
EXPOSURE = frozenset(('yes', 'no', 'unknown'))
REQUIRED = frozenset(('case_id', 'status', 'final_label', 'final_confidence',
    'final_rationale', 'evidence_refs', 'remaining_ambiguities', 'observation_scope_status',
    'observation_scope_evidence', 'phuc_reviewed', 'dang_reviewed', 'decided_by',
    'decided_at_with_timezone', 'phuc_answer_key_exposure', 'dang_answer_key_exposure',
    'answer_key_exposure_details', 'ai_assistance_during_adjudication', 'ai_assistance_details'))
SOURCE_FIELDS = ('case_id', 'feature_month', 'label_month', 'focal_source',
                 'label_A', 'confidence_A', 'rationale_A',
                 'label_B', 'confidence_B', 'rationale_B')


def digest(path):
    hasher = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            hasher.update(block)
    return hasher.hexdigest()


def read_table(path):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        reader = csv.DictReader(stream)
        fields = reader.fieldnames or []
        if len(fields) != len(set(fields)) or not REQUIRED.issubset(fields) or not set(SOURCE_FIELDS).issubset(fields):
            raise ValueError('Missing or duplicate required columns')
        rows = list(reader)
    if any(None in row or any(value is None for value in row.values()) for row in rows):
        raise ValueError('Malformed CSV row')
    ids = [row['case_id'].strip() for row in rows]
    if len(ids) != 19 or len(set(ids)) != 19 or any(not value for value in ids):
        raise ValueError('Expected exactly 19 distinct case IDs')
    return {row['case_id'].strip(): row for row in rows}


def verify(pending_path, final_path, expected_pending_sha256):
    pending_path, final_path = Path(pending_path).resolve(), Path(final_path).resolve()
    if pending_path == final_path:
        raise ValueError('Final file must be separate from original pending template')
    if digest(pending_path).lower() != expected_pending_sha256.strip().lower():
        raise ValueError('Pending template SHA-256 mismatch')
    pending, final = read_table(pending_path), read_table(final_path)
    if set(pending) != set(final):
        raise ValueError('Final case IDs differ from the locked pending template')
    for case_id in sorted(final):
        before, row = pending[case_id], final[case_id]
        if any(before[field] != row[field] for field in SOURCE_FIELDS):
            raise ValueError(f'{case_id}: original case or reviewer data changed')
        if row['status'].strip() != 'adjudicated':
            raise ValueError(f'{case_id}: adjudication is still pending')
        if row['final_label'].strip() not in EVENTS or row['final_confidence'].strip() not in CONFIDENCE:
            raise ValueError(f'{case_id}: invalid final label or confidence')
        for field in ('final_rationale', 'evidence_refs', 'remaining_ambiguities',
                      'observation_scope_evidence', 'decided_by', 'answer_key_exposure_details'):
            if not row[field].strip():
                raise ValueError(f'{case_id}: missing {field}')
        if row['observation_scope_status'].strip() not in ('confirmed', 'not_confirmed', 'unknown'):
            raise ValueError(f'{case_id}: invalid observation scope')
        if row['final_label'].strip() == 'dissolve' and row['observation_scope_status'].strip() != 'confirmed':
            raise ValueError(f'{case_id}: dissolve requires confirmed observation scope')
        if any(row[field].strip().lower() != 'yes' for field in ('phuc_reviewed', 'dang_reviewed')):
            raise ValueError(f'{case_id}: both reviewers must explicitly record review')
        if any(row[field].strip().lower() not in EXPOSURE for field in
               ('phuc_answer_key_exposure', 'dang_answer_key_exposure')):
            raise ValueError(f'{case_id}: invalid answer-key exposure')
        ai = row['ai_assistance_during_adjudication'].strip().lower()
        if ai not in ('yes', 'no') or (ai == 'yes' and not row['ai_assistance_details'].strip()):
            raise ValueError(f'{case_id}: missing AI assistance declaration')
        try:
            timestamp = datetime.fromisoformat(row['decided_at_with_timezone'].replace('Z', '+00:00'))
            if timestamp.tzinfo is None or timestamp.utcoffset() is None:
                raise ValueError('Timezone required')
        except ValueError as error:
            raise ValueError(f'{case_id}: invalid timestamp or timezone') from error
    return dict(status='validated_declarations', cases=len(final),
                pending_sha256=digest(pending_path), final_sha256=digest(final_path),
                generated_utc=datetime.now(timezone.utc).isoformat(),
                limitation='File checks do not authenticate reviewer identity, independent review, or social ground truth.')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pending', type=Path, required=True)
    parser.add_argument('--pending-sha256', required=True)
    parser.add_argument('--final', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(argv)
    output = args.output.resolve()
    if output.exists():
        raise FileExistsError('Use a new report path')
    result = verify(args.pending, args.final, args.pending_sha256)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open('x', encoding='utf-8') as stream:
        json.dump(result, stream, indent=2)
        stream.write('\n')
    print(json.dumps(result, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
