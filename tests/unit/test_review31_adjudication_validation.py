"""Synthetic-only validation controls; no real reviewer decisions are used."""

import csv
import hashlib
from pathlib import Path
import tempfile
import unittest

from scripts.verify_review31_adjudication import REQUIRED, SOURCE_FIELDS, verify


class Review31ValidationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.pending = self.root / 'pending.csv'
        self.final = self.root / 'final.csv'
        self.fields = list(dict.fromkeys((*SOURCE_FIELDS, *sorted(REQUIRED))))
        self.rows = []
        for index in range(19):
            row = {name: '' for name in self.fields}
            row.update(case_id=f'fixture-{index:02d}', feature_month='2015-01', label_month='2015-02',
                       focal_source='source-0', label_A='stable', confidence_A='medium', rationale_A='fixture A',
                       label_B='unresolved', confidence_B='low', rationale_B='fixture B',
                       status='pending_human_adjudication')
            self.rows.append(row)
        self.write(self.pending, self.rows)
        self.pending_hash = hashlib.sha256(self.pending.read_bytes()).hexdigest()
        self.completed = [dict(row, status='adjudicated', final_label='unresolved', final_confidence='medium',
            final_rationale='insufficient fixture evidence', evidence_refs='fixture', remaining_ambiguities='fixture',
            observation_scope_status='unknown', observation_scope_evidence='fixture',
            phuc_reviewed='yes', dang_reviewed='yes', decided_by='synthetic reviewers',
            decided_at_with_timezone='2026-12-14T12:00:00+07:00',
            phuc_answer_key_exposure='unknown', dang_answer_key_exposure='unknown',
            answer_key_exposure_details='fixture', ai_assistance_during_adjudication='yes',
            ai_assistance_details='synthetic fixture') for row in self.rows]
        self.write(self.final, self.completed)

    def write(self, path, rows):
        with path.open('w', encoding='utf-8', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=self.fields)
            writer.writeheader()
            writer.writerows(rows)

    def test_valid_synthetic_record(self):
        result = verify(self.pending, self.final, self.pending_hash)
        self.assertEqual(result['cases'], 19)
        self.assertEqual(result['status'], 'validated_declarations')

    def test_pending_and_one_sided_are_rejected(self):
        self.write(self.final, self.rows)
        with self.assertRaisesRegex(ValueError, 'still pending'):
            verify(self.pending, self.final, self.pending_hash)
        changed = [dict(row) for row in self.completed]
        changed[0]['dang_reviewed'] = ''
        self.write(self.final, changed)
        with self.assertRaisesRegex(ValueError, 'both reviewers'):
            verify(self.pending, self.final, self.pending_hash)

    def test_missing_duplicate_and_changed_locked_data_are_rejected(self):
        for changed in (self.completed[:-1], self.completed[:-1] + self.completed[:1]):
            self.write(self.final, changed)
            with self.assertRaises(ValueError):
                verify(self.pending, self.final, self.pending_hash)
        changed = [dict(row) for row in self.completed]
        changed[0]['label_A'] = 'grow'
        self.write(self.final, changed)
        with self.assertRaisesRegex(ValueError, 'reviewer data changed'):
            verify(self.pending, self.final, self.pending_hash)

    def test_dissolve_requires_confirmed_observation_and_valid_hash(self):
        changed = [dict(row) for row in self.completed]
        changed[0]['final_label'] = 'dissolve'
        self.write(self.final, changed)
        with self.assertRaisesRegex(ValueError, 'requires confirmed'):
            verify(self.pending, self.final, self.pending_hash)
        with self.assertRaisesRegex(ValueError, 'SHA-256 mismatch'):
            verify(self.pending, self.final, '0' * 64)


if __name__ == '__main__':
    unittest.main()
