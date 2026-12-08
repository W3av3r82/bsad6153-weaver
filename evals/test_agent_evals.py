"""Offline validation of the task set, reference normalization and CSV preservation."""
import csv
from datetime import date,datetime,timezone
from decimal import Decimal
import json
from pathlib import Path
import tempfile
import unittest

import run_agent_evals as r


class AgentEvalTests(unittest.TestCase):
    def test_fact_objects_ignore_order_but_not_values(self):
        a='Missing: {"wind": 0, "rain": 1}\nTemperature: 40 F'
        b='Missing: {"rain": 1, "wind": 0}\nTemperature: 40 F'
        self.assertEqual(r.normalize_fact_objects(a),r.normalize_fact_objects(b))
        self.assertNotEqual(r.normalize_fact_objects(a),r.normalize_fact_objects(b.replace('"rain": 1','"rain": 0')))
        self.assertNotEqual(r.normalize_fact_objects(a),r.normalize_fact_objects(b.replace('40 F','41 F')))

    def test_tasks_have_decline_and_stated_criteria(self):
        tasks=r.load_tasks()
        self.assertEqual(len(tasks),3)
        self.assertEqual(sum(t['expected_outcome']=='declined' for t in tasks),1)
        self.assertTrue(all(t['success_criteria'] for t in tasks))

    def test_reference_normalizes_dates_offsets_and_decimals(self):
        self.assertTrue(r.same_value('2026-12-08',date(2026,12,8)))
        self.assertTrue(r.same_value('2026-12-08T08:00:00-06:00',datetime(2026,12,8,14,tzinfo=timezone.utc)))
        self.assertTrue(r.same_value(1.2,Decimal('1.2')))
        self.assertFalse(r.same_value(0,None))
        self.assertIn('2026-12-08',json.dumps(dict(day=date(2026,12,8)),default=r.encode))

    def test_csv_preserves_trace_and_blank_human_review(self):
        row={k:'' for k in r.FIELDS}
        row.update(task_id='A01',attempt=1,trace='[{"step":1}]',reference_result='[{"rain":null}]')
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'m6.csv'
            r.save(path,[row])
            with path.open(newline='') as handle:saved=list(csv.DictReader(handle))[0]
        self.assertEqual(saved['semantic_review'],'')
        self.assertEqual(saved['trace'],row['trace'])
        self.assertEqual(saved['reference_result'],row['reference_result'])


if __name__=='__main__':unittest.main()
