"""Offline agent checks: no real credentials, DB writes, API requests or user grades."""
import unittest
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace as N
from unittest.mock import patch, MagicMock

import agent_store as store
import agent_workflow as workflow
from db_deadline import WORK_DEADLINE, remaining


class EvidenceTests(unittest.TestCase):
    def test_unknown_and_out_of_scope_ids_rejected(self):
        allowed = {('hourly_weather', 7)}
        for cite in [dict(table='hourly_weather',id=8),dict(table='agent_proposals',id=7),
                     dict(table='hourly_weather',id=True),dict(table='hourly_weather',id=7,status='accepted')]:
            with self.subTest(cite=cite),self.assertRaises(ValueError):
                store.validate_citations([cite],allowed)
        self.assertEqual(store.validate_citations([dict(table='hourly_weather',id=7)],allowed),allowed)

    def test_nonexistent_id_stops_insert(self):
        conn=MagicMock()
        conn.execute.return_value.fetchone.return_value=dict(run_id=1)
        conn.execute.return_value.fetchall.return_value=[]
        with patch.object(store,'connect_role') as connect:
            connect.return_value.__enter__.return_value=conn
            with self.assertRaises(ValueError):
                store.save_proposal('text',dict(citations=[dict(table='hourly_weather',id=7)]),
                    run_id=1,allowed={('hourly_weather',7)},steps=[],tokens_in=0,tokens_out=0)
        self.assertFalse(any('INSERT INTO public.agent_proposals' in call.args[0] for call in conn.execute.call_args_list))

    def test_review_cannot_change_content_and_checks_pending(self):
        conn=MagicMock()
        conn.execute.return_value.fetchone.return_value=dict(proposal_id=1,status='accepted')
        with patch.object(store,'connect_role') as connect:
            connect.return_value.__enter__.return_value=conn
            store.review_proposal(1,'accepted','My review')
            connect.assert_called_once_with('app_reader',write=True)
        sql,params=conn.execute.call_args.args
        self.assertIn("status='pending'",sql)
        self.assertNotIn('SET content',sql)
        self.assertEqual(params,('accepted','My review',1))

    def test_old_review_cannot_overwrite(self):
        with patch.object(store,'connect_role') as connect:
            connect.return_value.__enter__.return_value.execute.return_value.fetchone.return_value=None
            with self.assertRaises(ValueError):store.review_proposal(1,'rejected','changed mind')

    def test_invalid_inputs_no_run_or_provider(self):
        with patch.object(workflow,'start_run') as start:
            result=workflow.run_workflow('2026-12-06','Morning',['Wichita'],'')
        start.assert_not_called()
        self.assertIsNone(result['run_id'])

    def test_deadline_stops_work(self):
        from time import monotonic
        token=WORK_DEADLINE.set(monotonic()-1)
        try:
            with self.assertRaises(TimeoutError):remaining()
        finally:WORK_DEADLINE.reset(token)

    def test_cost_reservation_declines_huge_request(self):
        with self.assertRaises(workflow.WorkflowStop):workflow.cost_reservation([dict(content='x'*10000)])
        self.assertLessEqual(workflow.cost_reservation([dict(content='small')])['paid_equivalent_reserved_usd'],.1)

    def test_model_cannot_add_review_action_or_numeric_claim(self):
        weather=dict(records=[dict(weather_id=7,town='Marquette, KS, United States')])
        allowed={('hourly_weather',7)}
        for draft in [dict(explanation='Wind is 80 mph',citations=[dict(table='hourly_weather',id=7)]),
                      dict(explanation='Windy.',citations=[dict(table='hourly_weather',id=7)],status='accepted')]:
            with self.assertRaises(ValueError):workflow.validate_draft(draft,allowed,weather,['Marquette'])


class FixedWorkflowTests(unittest.TestCase):
    def test_fixed_happy_path_calls_model_once_and_saves_pending(self):
        import json
        fresh=dict(stale=False,freshness_unknown=False,records=[dict(table='sync_runs',run_id=3,age_hours=1)])
        astro=[]
        records=[]
        summaries=[]
        for loc,town in enumerate(['Marquette','Elk City'],1):
            astro.append(dict(town=town,row_count=1,records=[dict(day_id=loc,location_id=loc,moon_phase=.5)]))
            records.append(dict(table='hourly_weather',town=town+', KS, United States',weather_id=loc,
                location_id=loc,valid_at='2026-12-06T14:00:00+00:00',wind_direction_deg=90,wind_from='E'))
            summaries.append(dict(town=town+', KS, United States',start='2026-12-06T14:00:00+00:00',
                end='2026-12-06T15:00:00+00:00',expected_hours=1,available_hours=1,missing_fields={},
                rain_complete=False,wind_rotation_steps=[],source_counts={'fcst':1}))
        weather=dict(records=records,summaries=summaries)
        client=MagicMock()
        client.chat.completions.create.return_value=N(usage=N(prompt_tokens=100,completion_tokens=50),
            choices=[N(finish_reason='stop',message=N(content=json.dumps(dict(
                explanation='Both towns have stored weather available.',
                citations=[dict(table='hourly_weather',id=1),dict(table='hourly_weather',id=2)]))))])
        def save(content,evidence,**kwargs):
            self.assertNotIn('status',evidence)
            return dict(proposal_id=1,status='pending',steps=kwargs['steps']+[dict(step=8,name='save_proposal')])
        with patch.object(workflow,'start_run',return_value=1),patch.object(workflow,'record_trace'), \
             patch.object(workflow,'finish_run') as finish,patch.object(workflow,'save_proposal',side_effect=save), \
             patch.object(workflow,'run_tool',side_effect=[fresh,*astro,weather]):
            result=workflow.run_workflow('2026-12-06','Morning',['Marquette','Elk City'],client=client)
        self.assertEqual(result['status'],'success')
        self.assertEqual(len(result['steps']),8)
        self.assertEqual(client.chat.completions.create.call_count,1)
        finish.assert_not_called()

    def test_missing_astronomy_declines_without_model_or_save(self):
        results=[dict(records=[],stale=True,freshness_unknown=True),dict(records=[],row_count=0)]
        client=MagicMock()
        with patch.object(workflow,'start_run',return_value=1),patch.object(workflow,'record_trace'), \
             patch.object(workflow,'finish_run') as finish,patch.object(workflow,'save_proposal') as save, \
             patch.object(workflow,'run_tool',side_effect=results):
            result=workflow.run_workflow('2099-12-06','Morning',['Marquette'],client=client)
        self.assertEqual(result['status'],'declined')
        client.chat.completions.create.assert_not_called()
        save.assert_not_called()
        self.assertLessEqual(len(result['steps']),8)
        finish.assert_called_once()

    def test_explanation_numbers_are_not_needed_in_code_facts(self):
        start=datetime(2026,12,6,14,tzinfo=timezone.utc)
        row=dict(weather_id=7,location_id=1,valid_at=start.isoformat(),source='fcst',temperature_f=40,
                 wind_speed_mph=5,wind_direction_deg=90,precipitation_in=None,precipitation_probability_pct=None,
                 wind_from='E',town='Marquette, KS, United States')
        summary=dict(town=row['town'],start=start.isoformat(),end=(start+timedelta(hours=1)).isoformat(),
            expected_hours=1,available_hours=1,missing_fields={'precipitation_in':1},
            temperature_range_f=[40,40],wind_speed_range_mph=[5,5],available_rain_sum_in=None,
            rain_complete=False,source_counts={'fcst':1,'obs':0})
        fresh=dict(stale=True,freshness_unknown=False,records=[dict(age_hours=15.2)])
        astro=dict(town='Marquette',records=[dict(moon_phase=.5)])
        text=workflow.render_content(dict(hunt_date='2026-12-06',window='Morning',preferences=''),
             fresh,[astro],dict(summaries=[summary],records=[row]),'Qualitative explanation.')
        self.assertIn('15.20 hours old',text)
        self.assertIn('Rain: Unavailable',text)
        self.assertNotIn('Rain: 0',text)
        self.assertIn('Last wind reading',text)

class AgentPageTests(unittest.TestCase):
    def page(self):
        from streamlit.testing.v1 import AppTest
        return AppTest.from_string('from agent_ui import render_agent\nrender_agent()',default_timeout=10)

    def test_signed_out_never_reads_proposals(self):
        import os
        with patch.dict(os.environ,{'APP_PASSWORD':'test-only','AGENT_DATABASE_URL':'fake'}), \
             patch('agent_ui.list_proposals') as proposals:
            page=self.page().run()
        self.assertFalse(page.exception)
        self.assertEqual(len(page.button),0)
        proposals.assert_not_called()

    def test_human_accept_button_is_separate_from_model_workflow(self):
        import os,hashlib
        proposal=dict(proposal_id=1,run_id=1,status='pending',content='Test proposal',
            tokens_in=10,tokens_out=10,cost_usd=0,evidence={},steps=[])
        with patch.dict(os.environ,{'APP_PASSWORD':'test-only','AGENT_DATABASE_URL':'fake'}), \
             patch('agent_ui.list_proposals',return_value=[proposal]), \
             patch('agent_ui.review_proposal',return_value=dict(proposal_id=1,status='accepted')) as review, \
             patch('agent_ui.run_workflow') as model_workflow:
            page=self.page()
            page.session_state['chat_auth']=hashlib.sha256(b'test-only').hexdigest()
            page.run()
            self.assertFalse(page.exception)
            next(b for b in page.button if b.label=='Accept').click().run()
            self.assertFalse(page.exception)
            review.assert_called_once_with(1,'accepted','')
            model_workflow.assert_not_called()


if __name__ == '__main__':unittest.main()
