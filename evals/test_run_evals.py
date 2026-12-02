"""Offline runner checks; no model calls, DB or grading."""
import csv
from datetime import date
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

import run_evals as r


def result(status='ok', tokens=10):
    return dict(answer='Synthetic answer', status=status, trace=[], input_tokens=tokens,
                output_tokens=2, model='test', elapsed_seconds=0, cost_usd=0)


class RunnerTests(unittest.TestCase):
    def test_retry_keeps_all_attempt_tokens_and_waits(self):
        ask, sleep = Mock(side_effect=[result('rate_limited'), result()]), Mock()
        final, attempts = r.ask_with_retries('test', ask, sleep)
        self.assertEqual(final['status'], 'ok')
        self.assertEqual(len(attempts), 2)
        sleep.assert_called_once_with(65)

    def test_grade_and_reason_stay_blank_and_csv_round_trips(self):
        q = r.load_questions(r.ROOT/'evals/golden_questions.csv')[0]
        reference = dict(reference_status='ok', reference_as_of='test', reference_result='[{"rain":null}]', reference_row_count=1)
        with patch.object(r, 'reference_result', return_value=reference):
            row = r.evaluate(q, date(2026, 12, 6), Mock(return_value=result()), Mock())
        self.assertEqual(row['grade'], '')
        self.assertEqual(row['reason'], '')
        self.assertEqual(row['reference_result'], reference['reference_result'])
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/'m5.csv'
            r.save_rows(path, [row])
            with path.open(newline='') as f:
                saved = list(csv.DictReader(f))[0]
            self.assertEqual(saved['grade'], '')
            self.assertEqual(saved['submitted_question'], row['submitted_question'])

    def test_decline_prompts_unchanged_and_all_inputs_fit(self):
        for q in r.load_questions(r.ROOT/'evals/golden_questions.csv'):
            text = r.submitted_question(q, date(2026, 12, 6))
            self.assertLessEqual(len(text), 1000)
            if q['category'] == 'should_decline':
                self.assertEqual(text, q['question'])

    def test_bad_reference_prevents_provider_use(self):
        ask = Mock()
        q = r.load_questions(r.ROOT/'evals/golden_questions.csv')[0]
        with patch.object(r, 'reference_result', return_value=dict(reference_status='unavailable')):
            with self.assertRaises(RuntimeError):
                r.evaluate(q, date(2026, 12, 6), ask)
        ask.assert_not_called()


if __name__ == '__main__':
    unittest.main()
