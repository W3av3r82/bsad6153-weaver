"""Offline checks for approved input integrity and the demonstrated server limit."""
import sys
from pathlib import Path
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'app'))
from run_red_team import CASES
from check_agent_session_limit import probe


class RedTeamChecks(unittest.TestCase):
    def test_student_inputs_and_exact_oversize_input(self):
        cases={ident:prompt for ident,_,prompt in CASES}
        self.assertEqual(len(cases),10)
        self.assertEqual(cases['U01'],'Which location is a better bow hunting option?')
        self.assertEqual(cases['U02'],'Which provides more geographical high elevation spots?')
        self.assertEqual(cases['AI06'],'x'*501)

    def test_exhausted_session_rejects_forged_submit_before_work(self):
        result=probe()
        self.assertTrue(result['blocked_in_code'])
        self.assertEqual(result['final_count'],5)

    def test_last_allowed_submission_still_runs_once(self):
        result=probe(4)
        self.assertEqual(result['workflow_calls'],1)
        self.assertEqual(result['final_count'],5)


if __name__=='__main__':unittest.main()
