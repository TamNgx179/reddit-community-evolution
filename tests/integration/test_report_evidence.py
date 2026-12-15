"""Synthetic on-disk stages exercise the actual frozen-input export boundary."""

import csv
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

from reddit_sna.pipelines.study_preparation import seal
from reddit_sna.reporting.evidence_closure import file_hash

script_path = Path(__file__).resolve().parents[2] / 'scripts/export_report_evidence.py'
spec = importlib.util.spec_from_file_location('report_evidence_export', script_path)
exporter = importlib.util.module_from_spec(spec)
spec.loader.exec_module(exporter)


class FrozenInputTests(unittest.TestCase):
    def make_study(self, root):
        """Minimal synthetic study with real SHA-256 manifest bindings."""
        selection=root/'stages/selection/attempt-001'
        samples=root/'stages/evaluation-samples/attempt-001'
        evaluation=root/'stages/evaluation/attempt-001'
        for directory in (selection,samples,evaluation):
            directory.mkdir(parents=True)
        (root/'protocol.json').write_text(json.dumps(dict(test_start='2018-02')),encoding='utf-8')
        (selection/'selection.json').write_text(json.dumps(dict(champion='synthetic')),encoding='utf-8')
        seal(selection,dict(status='complete'))
        sample=dict(reference_id='r',feature_month='2018-01',community_id='c',
                    label_month='2018-02',label_reference_id='l',size='2',label='grow')
        pred={k:v for k,v in sample.items() if k!='label'}
        pred.update(y_true='grow',y_pred='grow',model='synthetic',seed='42',fallback='0')
        for path,row in [(samples/'samples.csv',sample),(evaluation/'predictions.csv',pred)]:
            with path.open('w',encoding='utf-8',newline='') as handle:
                writer=csv.DictWriter(handle,fieldnames=list(row))
                writer.writeheader()
                writer.writerow(row)
        seal(samples,dict(status='complete'))
        seal(evaluation,dict(status='complete',
            selection_manifest_sha256=file_hash(selection/'complete.json'),
            sample_manifest_sha256=file_hash(samples/'complete.json')))
        freeze=dict(selection='stages/selection/attempt-001',
            selection_manifest_sha256=file_hash(selection/'complete.json'),
            protocol_sha256=file_hash(root/'protocol.json'))
        (root/'freeze.json').write_text(json.dumps(freeze),encoding='utf-8')

    def test_complete_frozen_stage_accepted(self):
        with tempfile.TemporaryDirectory() as raw:
            root=Path(raw)
            self.make_study(root)
            inputs={}
            protocol,chosen,rows,freeze=exporter.load_frozen(root,inputs,'synthetic')
            self.assertEqual(len(rows),1)
            self.assertEqual(chosen['champion'],'synthetic')
            self.assertEqual(len(inputs),8)

    def test_changed_prediction_payload_rejected(self):
        with tempfile.TemporaryDirectory() as raw:
            root=Path(raw)
            self.make_study(root)
            path=root/'stages/evaluation/attempt-001/predictions.csv'
            path.write_text(path.read_text().replace('grow','merge'),encoding='utf-8')
            with self.assertRaisesRegex(ValueError,'hash mismatch'):
                exporter.load_frozen(root,{},'synthetic')

    def test_changed_protocol_rejected(self):
        with tempfile.TemporaryDirectory() as raw:
            root=Path(raw)
            self.make_study(root)
            (root/'protocol.json').write_text('{}',encoding='utf-8')
            with self.assertRaisesRegex(ValueError,'protocol binding mismatch'):
                exporter.load_frozen(root,{},'synthetic')


if __name__=='__main__':
    unittest.main()
