"""Synthetic tests for scientific report reconciliation and negative controls."""

from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from sklearn.metrics import f1_score

from reddit_sna.evaluation.research import EVENTS
from reddit_sna.reporting.evidence_closure import (
    community_summary, diagnostic_case, file_hash, prediction_evidence, write_tables,
)


def predictions():
    """Nine months, repeated identical seeds, deliberately absent stable class."""
    return [dict(reference_id='synthetic', feature_month=f'2018-{month:02d}',
        community_id=f'c{index}', label_month=f'2018-{month+1:02d}',
        label_reference_id='labels-v1', size='4', model=model, seed=seed,
        y_true=event, y_pred=event if index % 2 else 'dissolve', fallback=0)
        for model in ('primary', 'control') for seed in (42,43,44)
        for month in range(1,10) for index,event in enumerate(EVENTS[1:])]


def evaluate(rows=None, **kwargs):
    return prediction_evidence(predictions() if rows is None else rows, [42,43,44],
        ['primary','control'], [f'2018-{m:02d}' for m in range(2,11)],
        'primary', ['control'], draws=20, **kwargs)


class PredictionEvidenceTests(unittest.TestCase):
    def test_fixed_six_classes_and_unique_support(self):
        rows = predictions()
        result = evaluate(rows)
        one = [r for r in rows if r['seed']==42 and r['model']=='primary']
        actual = next(r['macro_f1'] for r in result['overall'] if r['model']=='primary')
        expected = f1_score([r['y_true'] for r in one], [r['y_pred'] for r in one],
                            labels=list(EVENTS), average='macro', zero_division=0)
        self.assertAlmostEqual(actual, expected)
        self.assertEqual(result['inventory']['unique_cases'],45)
        self.assertEqual(sum(r['support'] for r in result['per_class_mean'] if r['model']=='primary'),45)
        absent = next(r for r in result['per_class_mean'] if r['model']=='primary' and r['event']=='stable')
        self.assertEqual((absent['support'], absent['f1_mean']), (0,0))

    def test_identical_models_zero_interval_and_deterministic(self):
        left, right = evaluate(), evaluate()
        self.assertEqual(left,right)
        result = left['contrasts'][0]
        self.assertEqual((result['delta'],result['low'],result['high']), (0,0,0))

    def test_duplicate_prediction_rejected(self):
        rows = predictions()
        with self.assertRaisesRegex(ValueError,'Duplicate prediction'):
            evaluate(rows+[deepcopy(rows[0])])

    def test_truth_disagreement_rejected(self):
        rows = predictions()
        rows[-1]['y_true']='grow'
        with self.assertRaisesRegex(ValueError,'truth mismatch'):
            evaluate(rows)

    def test_missing_case_rejected(self):
        with self.assertRaisesRegex(ValueError,'same complete sample'):
            evaluate(predictions()[:-1])

    def test_missing_seed_rejected(self):
        with self.assertRaises(ValueError):
            evaluate([r for r in predictions() if not (r['seed']==44 and r['model']=='control')])

    def test_unknown_event_rejected(self):
        rows=predictions()
        rows[0]['y_pred']='unresolved'
        with self.assertRaisesRegex(ValueError,'Unknown research event'):
            evaluate(rows)

    def test_nonconsecutive_month_key_rejected(self):
        rows=predictions()
        rows[0]['label_month']='2018-04'
        with self.assertRaisesRegex(ValueError,'prediction key'):
            evaluate(rows)

    def test_insufficient_blocks_rejected(self):
        with self.assertRaisesRegex(ValueError,'three temporal blocks'):
            evaluate(block_length=4)

    def test_mixed_evaluation_window_rejected(self):
        rows=predictions()
        rows[0]['window']='development'
        with self.assertRaisesRegex(ValueError,'final window'):
            evaluate(rows)


class CommunityEvidenceTests(unittest.TestCase):
    def test_partition_counts_not_display_sample(self):
        rows=[dict(month='2018-01',reference_id='r',user_id=f'u{i}',community_id='a' if i<4 else 'b') for i in range(5)]
        result=community_summary(rows,'2018-01')
        self.assertEqual((result['assigned_users'],result['communities'],result['largest']), (5,2,4))
        self.assertEqual(result['largest_member_fraction'],.8)

    def test_duplicate_member_rejected(self):
        row=dict(month='2018-01',reference_id='r',user_id='u',community_id='a')
        with self.assertRaisesRegex(ValueError,'Duplicate member'):
            community_summary([row,row],'2018-01')

    def test_mixed_partition_reference_rejected(self):
        rows=[dict(month='2018-01',reference_id=f'r{i}',user_id=f'u{i}',community_id='a') for i in range(2)]
        with self.assertRaisesRegex(ValueError,'partition reference'):
            community_summary(rows,'2018-01')

    def test_empty_partition_reference_rejected(self):
        row=dict(month='2018-01',reference_id='',user_id='u',community_id='a')
        with self.assertRaisesRegex(ValueError,'Invalid monthly membership'):
            community_summary([row],'2018-01')

    def test_diagnostic_preserves_disagreement(self):
        case=dict(case_id='synthetic-case',feature_month='2018-01',label_month='2018-02',
            focal_source='s',current_groups={'s':['u','v']},next_groups={'t':['u','v','w']},
            source_incident_edges=[dict(source='u',target='v',weight=2)],target_incident_edges=[])
        result=diagnostic_case(case,dict(case_id='synthetic-case',label='grow'),
            dict(case_id='synthetic-case',final_label='unresolved'))
        self.assertEqual((result['tracker_label'],result['reviewed_label']),('grow','unresolved'))
        self.assertEqual((result['edges_before'],result['edges_after'],result['observed_members']),(1,0,2))
        self.assertEqual(result['display_edges_before'][0]['source'], 'A')
        self.assertEqual(result['display_edges_before'][0]['target'], 'B')


class EvidenceManifestTests(unittest.TestCase):
    def test_hashes_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as raw:
            root=Path(raw)
            source=root/'input.csv'
            source.write_text('synthetic input',encoding='utf-8')
            output=root/'result'
            result=write_tables(output,dict(summary=dict(n=2)),dict(synthetic=source))
            self.assertEqual(result['inputs']['synthetic']['sha256'],file_hash(source))
            self.assertEqual(result['outputs']['summary.json'],file_hash(output/'summary.json'))
            self.assertEqual(json.loads((output/'manifest.json').read_text()),result)
            with self.assertRaises(FileExistsError):
                write_tables(output,{},dict(synthetic=source))

    def test_missing_required_input_leaves_no_output(self):
        with tempfile.TemporaryDirectory() as raw:
            output=Path(raw)/'result'
            with self.assertRaises(FileNotFoundError):
                write_tables(output,{},dict(required=Path(raw)/'missing.csv'))
            self.assertFalse(output.exists())


if __name__ == '__main__':
    unittest.main()
