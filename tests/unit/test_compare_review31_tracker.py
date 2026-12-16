"""Synthetic tests for the diagnostic 31-case comparison."""

from copy import deepcopy
import unittest

from scripts.compare_review31_tracker import build, summarize


def fixture():
    cases, answer, a, b, combined, choices = [], [], [], [], [], []
    for i in range(31):
        case = f'case-{i:04d}'
        agree = i < 12
        la, lb = ('unresolved', 'unresolved') if agree else ('merge', 'unresolved')
        label = 'stable' if i == 12 else 'unresolved'
        cases.append({'case_id': case})
        answer.append({'case_id': case, 'label': 'stable' if i == 12 else '',
                       'eligible': 1 if i == 12 else 0, 'reason': 'fixture'})
        a.append({'case_id': case, 'reviewer': 'reviewer_a', 'human_label': la})
        b.append({'case_id': case, 'reviewer': 'reviewer_b', 'human_label': lb})
        combined.append({'case_id': case, 'label_A': la, 'label_B': lb,
            'combined_label': label, 'record_status': ('matching_original_labels_retained_in_scenario'
                if agree else 'reported_agreement_on_proposed_decision')})
        if not agree:
            choices.append({'case_id': case, 'final_label': label})
    return combined, a, b, cases, answer, choices


class Review31TrackerTests(unittest.TestCase):
    def test_agreement_is_measured_from_original_forms(self):
        rows = build(*fixture())
        summary = summarize(rows)
        self.assertEqual(summary['cases'], 31)
        self.assertEqual(summary['pre_adjudication_agreement_count'], 12)
        self.assertEqual(summary['combined_tracker_match'], 31)
        self.assertEqual(summary['eligible_tracker'], 1)

    def test_duplicate_and_missing_keys_fail(self):
        data = list(fixture())
        data[0] = data[0][:-1] + data[0][:1]
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            build(*data)
        data = list(fixture())
        data[3] = data[3][:-1]
        with self.assertRaisesRegex(ValueError, 'expected 31'):
            build(*data)

    def test_changed_original_label_or_decision_fails(self):
        data = list(fixture())
        data[0] = deepcopy(data[0])
        data[0][0]['label_A'] = 'grow'
        with self.assertRaisesRegex(ValueError, 'locked original'):
            build(*data)
        data = list(fixture())
        data[0] = deepcopy(data[0])
        data[0][12]['combined_label'] = 'grow'
        with self.assertRaisesRegex(ValueError, '19-case source'):
            build(*data)

    def test_invalid_tracker_eligibility_fails(self):
        data = list(fixture())
        data[4] = deepcopy(data[4])
        data[4][0]['eligible'] = 1
        with self.assertRaisesRegex(ValueError, 'eligibility'):
            build(*data)


if __name__ == '__main__':
    unittest.main()
