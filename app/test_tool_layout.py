"""Offline regressions for tool separation, inline answers and review status."""
import hashlib
import os
from pathlib import Path
import unittest
from unittest.mock import patch

from streamlit.testing.v1 import AppTest
import read_model


class ToolLayoutTests(unittest.TestCase):
    def page(self):
        return AppTest.from_file(str(Path(__file__).with_name('streamlit_app.py')),default_timeout=20)

    def result(self,text):
        return dict(answer=text+'\n\nSources:\nTest evidence',trace=[],usage=[],model='test',
                    status='ok',input_tokens=1,output_tokens=1,cost_usd=0,cost_basis='test',elapsed_seconds=0)

    def test_tabs_keep_chat_inline_and_newest_answer_next_to_input(self):
        with patch.dict(os.environ,dict(APP_PASSWORD='test-only',GROQ_API_KEY='test-only',AGENT_DATABASE_URL='test-only')), \
             patch.object(read_model,'load_catalog',return_value=dict(first_day=None,last_day=None,finished_at=None)), \
             patch('agent_ui.list_proposals',return_value=[]), \
             patch('chat_ui.ask',return_value=self.result('Newest answer')) as ask:
            page=self.page()
            page.session_state['chat_auth']=hashlib.sha256(b'test-only').hexdigest()
            page.session_state['chat_history']=[dict(question='Previous question',result=self.result('Previous answer'))]
            page.run()
            self.assertFalse(page.exception)
            self.assertEqual([t.label for t in page.tabs],['Dashboard','Chatbot','Agent'])
            self.assertEqual(len(page.tabs[0].chat_input),0)
            self.assertEqual(len(page.tabs[1].chat_input),1)
            self.assertFalse(page.chat_input[0].proto.is_auto_positioned_at_bottom)
            self.assertEqual(len(page.tabs[2].chat_input),0)
            self.assertTrue(any(b.label=='Run agent' for b in page.tabs[2].button))
            page.chat_input[0].set_value('New question').run()
            self.assertFalse(page.exception)
            ask.assert_called_once_with('New question', data_cache={})
            messages=page.tabs[1].get('chat_message')
            self.assertEqual(messages[0].text[0].value,'New question')
            self.assertIn('Newest answer',messages[1].text[0].value)
            earlier=next(e for e in page.expander if e.label=='Earlier chatbot questions and answers (1)')
            self.assertFalse(earlier.proto.expanded)

    def test_latest_proposal_stays_expanded_and_displays_actual_review_status(self):
        proposal=dict(proposal_id=7,run_id=8,status='pending',content='Test comparison',
                      tokens_in=10,tokens_out=5,cost_usd=0,evidence={},steps=[])
        earlier=dict(proposal,proposal_id=6,run_id=7)
        def accept(ident,status,note):
            proposal.update(status=status,reviewed_at='test timestamp',reviewer_note=note)
        with patch.dict(os.environ,dict(APP_PASSWORD='test-only',AGENT_DATABASE_URL='test-only')), \
             patch('agent_ui.list_proposals',return_value=[proposal,earlier]), \
             patch('agent_ui.review_proposal',side_effect=accept) as review, \
             patch('agent_ui.run_workflow') as workflow:
            page=AppTest.from_string('from agent_ui import render_agent\nrender_agent()',default_timeout=10)
            page.session_state['chat_auth']=hashlib.sha256(b'test-only').hexdigest()
            page.session_state['agent_last_result']=dict(proposal_id=7,status='success',message='Saved pending')
            page.run()
            latest=next(e for e in page.expander if e.label=='Agent proposal #7 · Pending · run 8')
            self.assertTrue(latest.proto.expanded)
            self.assertFalse(next(e for e in page.expander if e.label=='Saved agent proposals (1)').proto.expanded)
            next(b for b in latest.button if b.label=='Accept').click().run()
            self.assertFalse(page.exception)
            review.assert_called_once_with(7,'accepted','')
            reviewed=next(e for e in page.expander if e.label=='Agent proposal #7 · Accepted · run 8')
            self.assertTrue(reviewed.proto.expanded)
            self.assertFalse(any(b.label in ('Accept','Reject') for b in reviewed.button))
            workflow.assert_not_called()


if __name__=='__main__':unittest.main()
