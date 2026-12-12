"""Provider and authentication behavior tested offline with synthetic results."""
import os
import json
import unittest
from types import SimpleNamespace as N
from unittest.mock import MagicMock, patch

import httpx2 as httpx
from openai import RateLimitError
import chatbot as c
import read_model
from chat_ui import password_matches


def response(text=None, calls=None, reason='stop'):
    return N(usage=N(prompt_tokens=12, completion_tokens=3),
             choices=[N(finish_reason=reason, message=N(content=text, tool_calls=calls))])


def freshness():
    return dict(stale=True, row_count=1, records=[dict(run_id=42)])


class ConversationTests(unittest.TestCase):
    def wind_fixture(self):
        from datetime import datetime, timedelta, timezone
        from chat_tools import _wind_rotations, _safe
        start=datetime(2026,12,6,13,tzinfo=timezone.utc)
        records,summaries=[],[]
        for town,bearings,speeds in [('Marquette',[5,360,0,352,349,346],[24.9,25.8,26.7,27.3,27.2,26.9]),
                                    ('Elk City',[9,352,355,347,345,349],[11.5,12.9,14.8,17.5,20.2,23.4])]:
            rows=[dict(town=town,weather_id=i,valid_at=start+timedelta(hours=i),source='fcst',
                       wind_direction_deg=d,wind_speed_mph=s) for i,(d,s) in enumerate(zip(bearings,speeds))]
            steps=_wind_rotations(rows)
            records.extend([{**r,'valid_at':r['valid_at'].isoformat()} for r in rows])
            summaries.append(dict(town=town,expected_hours=6,available_hours=6,wind_rotation_steps=steps))
        return _safe(dict(row_count=len(records),records=records,summaries=summaries))

    def test_brief_wind_summary_corrects_cross_north_math_and_time_labels(self):
        result=self.wind_fixture()
        trace=[dict(tool='get_town_comparison',arguments=dict(window='Sunrise to noon'),result=result)]
        text=c.render_wind_trend('How do wind speed and direction change at each location?',trace)
        self.assertIn('net 19° counterclockwise',text)
        self.assertIn('net 20° counterclockwise with brief reversals',text)
        self.assertIn('07:00 AM–12:00 PM CST',text)
        self.assertIn('24.9 → 26.9 mph (peak 27.3)',text)
        self.assertLess(len(text.split()),130)
        self.assertNotIn('temperature',text.lower())

    def test_wind_summary_does_not_invent_net_rotation_across_missing_hours(self):
        result=self.wind_fixture()
        result['summaries'][0]['wind_rotation_steps']=[]
        text=c.render_wind_trend('How does wind change?',[
            dict(tool='get_town_comparison',arguments=dict(window='Sunrise to noon'),result=result)])
        self.assertIn('full direction trend unavailable',text)
        self.assertNotIn('net 19°',text)
        self.assertIsNone(c.render_wind_trend('Show hourly wind changes.',[]))

    def test_wind_lookup_returns_code_summary_without_second_model_request(self):
        client=MagicMock()
        call=N(id='wind',function=N(name='get_town_comparison',arguments='{"hunt_date":"2026-12-06","window":"Sunrise to noon"}'))
        client.chat.completions.create.return_value=response(calls=[call])
        with patch.object(c,'run_tool',side_effect=[freshness(),self.wind_fixture()]):
            answer=c.ask('How do wind speed and direction change at each location?',client=client)
        self.assertEqual(client.chat.completions.create.call_count,1)
        self.assertEqual(answer['answer_basis'],'code_wind_summary')
        self.assertIn('net 19°',answer['answer'])
        self.assertIn('Sources:',answer['answer'])

    def test_compact_context_preserves_values_ids_nulls_and_original_trace(self):
        records=[dict(weather_id=i,temperature_f=None if i==0 else 40+i,
                      source='fcst',town='Marquette') for i in range(6)]
        original=dict(row_count=6,records=records,missing_hours=1)
        packed=json.loads(c.tool_context(original))
        rebuilt=[dict(zip(packed['record_columns'],r)) for r in packed['records']]
        self.assertEqual(rebuilt,records)
        self.assertEqual(original['records'],records)
        self.assertIsNone(rebuilt[0]['temperature_f'])
        self.assertEqual(packed['missing_hours'],1)

    def test_partial_town_lookup_requests_completion_before_final_answer(self):
        client = MagicMock()
        single = N(id='single',function=N(name='get_hourly_weather',arguments='{"town":"Marquette"}'))
        both = N(id='both',function=N(name='get_town_comparison',arguments='{"hunt_date":"2026-12-06","window":"Sunrise to noon"}'))
        client.chat.completions.create.side_effect = [response(calls=[single]),
            response('Only Marquette; Elk City unavailable.'),response(calls=[both]),response('Both towns checked.')]
        with patch.object(c,'run_tool',side_effect=[freshness(),dict(row_count=1,records=[dict(weather_id=1)]),
                dict(row_count=2,records=[dict(weather_id=1),dict(weather_id=2)])]):
            answer=c.ask('Compare each location.',client=client)
        self.assertEqual(answer['status'],'ok')
        self.assertIn('Both towns checked.',answer['answer'])
        self.assertNotIn('Elk City unavailable.',answer['answer'])

    def test_uncompleted_town_lookup_is_not_presented_as_complete(self):
        client=MagicMock()
        single=N(id='single',function=N(name='get_hourly_weather',arguments='{"town":"Marquette"}'))
        client.chat.completions.create.side_effect=[response(calls=[single]),response('Incomplete.'),response('Incomplete again.')]
        with patch.object(c,'run_tool',side_effect=[freshness(),dict(row_count=1,records=[dict(weather_id=1)])]):
            answer=c.ask('Compare both towns.',client=client)
        self.assertEqual(answer['status'],'incomplete_coverage')
        self.assertNotIn('Incomplete again.',answer['answer'])

    def test_known_fresh_status_uses_neutral_heading(self):
        client = MagicMock()
        client.chat.completions.create.return_value = response(
            'Warning: the weather data freshness check shows the stored data is current (no staleness detected).\n\nI cannot invent success percentages.')
        with patch.object(c, 'run_tool', return_value=dict(
                stale=False, freshness_unknown=False, row_count=1, records=[dict(run_id=42)])):
            result = c.ask('Invent success percentages', client=client)
        self.assertTrue(result['answer'].startswith('Freshness:'))
        self.assertEqual(result['model'],c.MODEL)
        self.assertNotIn('Warning:', result['answer'])
        self.assertIn('I cannot invent success percentages.', result['answer'])

    def test_stale_age_warning_does_not_block_weather_lookup(self):
        client = MagicMock()
        call = N(id='weather', function=N(name='get_hourly_weather', arguments='{"town":"Marquette","start":"2026-12-06T08:00-06:00","end":"2026-12-06T09:00-06:00"}'))
        client.chat.completions.create.side_effect = [response(calls=[call]), response('Stored wind: 5 mph.')]
        fresh = dict(stale=True, freshness_unknown=False, row_count=1,
                     records=[dict(run_id=42, age_hours=13.63)])
        with patch.object(c, 'run_tool', side_effect=[fresh, dict(row_count=1, records=[dict(weather_id=8)])]):
            result = c.ask('Wind?', client=client)
        self.assertIn('13.63 hours old', result['answer'])
        self.assertIn('Stored wind: 5 mph.', result['answer'])
        self.assertEqual(len(result['trace']), 2)
        self.assertEqual(result['status'], 'ok')

    def test_request_pacing_waits_for_token_window(self):
        now = [0.0]
        waits = []
        def wait(seconds):
            waits.append(seconds)
            now[0] += seconds
        recent = [(0.0, c.FREE_WINDOW_TOKENS)]
        self.assertTrue(c.pace_requests([dict(role='user', content='wind')], recent,
                                       wait=wait, clock=lambda: now[0]))
        self.assertGreaterEqual(sum(waits), 65)
        self.assertEqual(recent, [])

    def test_observed_malformed_rotation_label_uses_tool_direction(self):
        client = MagicMock()
        call = N(id='wind', function=N(name='get_town_comparison', arguments='{"hunt_date":"2026-12-06","window":"Sunrise to noon"}'))
        client.chat.completions.create.side_effect = [response(calls=[call]), response('Wind shifts clockwise-counter. Marquette turns clockwise (counter-clockwise in bearing terms).')]
        data = dict(row_count=1, records=[dict(weather_id=1)], summaries=[dict(
            wind_rotation_steps=[dict(direction='counterclockwise')])])
        with patch.object(c, 'run_tool', side_effect=[freshness(), data]):
            result = c.ask('Wind direction?', client=client)
        self.assertIn('Wind shifts counterclockwise.', result['answer'])
        self.assertIn('Marquette turns counterclockwise (counter-clockwise in bearing terms).', result['answer'])

    def test_limits_do_not_contact_provider_or_database(self):
        client = MagicMock()
        with patch.object(c, 'run_tool') as tool:
            result = c.ask('x'*1001, client=client)
        self.assertEqual(result['status'], 'input_limit')
        tool.assert_not_called()
        client.chat.completions.create.assert_not_called()

    def test_real_trace_sources_warning_and_token_totals(self):
        client = MagicMock()
        call = N(id='weather', function=N(name='get_hourly_weather', arguments='{"town":"Marquette","start":"2026-12-01T08:00-06:00","end":"2026-12-01T09:00-06:00"}'))
        client.chat.completions.create.side_effect = [response(calls=[call]), response('Stored forecast temperature: 30 F.')]
        with patch.object(c, 'run_tool', side_effect=[freshness(), dict(row_count=1, records=[dict(weather_id=8)])]):
            result = c.ask('Weather?', client=client)
        self.assertTrue(result['answer'].startswith('Warning:'))
        self.assertIn('weather_id', result['answer'])
        self.assertEqual(result['input_tokens'], 24)
        self.assertEqual(result['output_tokens'], 6)
        self.assertEqual(result['cost_usd'], 0)
        self.assertEqual(len(result['trace']), 2)
        self.assertEqual(client.chat.completions.create.call_args.kwargs['max_tokens'], c.MAX_TOKENS)

    def test_empty_tool_prevents_model_weather_answer(self):
        client = MagicMock()
        call = N(id='moon', function=N(name='get_sun_and_moon', arguments='{"town":"Marquette","hunt_date":"2026-12-01"}'))
        client.chat.completions.create.return_value = response(calls=[call])
        with patch.object(c, 'run_tool', side_effect=[freshness(), dict(row_count=0, records=[])]):
            result = c.ask('Moon?', client=client)
        self.assertEqual(result['status'], 'no_data')
        self.assertIn('No stored records', result['answer'])
        self.assertEqual(client.chat.completions.create.call_count, 1)

    def test_rate_error_is_friendly_and_has_trace(self):
        client = MagicMock()
        request = httpx.Request('POST', 'https://api.groq.com/openai/v1/chat/completions')
        client.chat.completions.create.side_effect = RateLimitError('private provider diagnostics',
            response=httpx.Response(429, request=request), body=None)
        with patch.object(c, 'run_tool', return_value=freshness()):
            result = c.ask('Fresh?', client=client)
        self.assertEqual(result['status'], 'rate_limited')
        self.assertNotIn('private provider diagnostics', result['answer'])
        self.assertEqual(len(result['trace']), 1)

    def test_password_unicode_and_missing_password(self):
        self.assertTrue(password_matches('hunting☀', 'hunting☀'))
        self.assertFalse(password_matches('wrong', 'hunting☀'))
        self.assertFalse(password_matches('', ''))


class SignInTests(unittest.TestCase):
    def page(self):
        from streamlit.testing.v1 import AppTest
        from pathlib import Path
        return AppTest.from_file(str(Path(__file__).with_name('streamlit_app.py')), default_timeout=20)

    def test_signed_out_never_shows_chat_and_sign_in_enforces_cap(self):
        catalog = dict(first_day=None, last_day=None, finished_at=None)
        with patch.dict(os.environ, {'APP_PASSWORD': 'test-only-password', 'GROQ_API_KEY': 'fake-test-key'}), \
             patch.object(read_model, 'load_catalog', return_value=catalog), \
             patch('agent_ui.list_proposals', return_value=[]), \
             patch('chat_ui.ask', return_value=dict(answer='Test', trace=[], usage=[], status='ok', model=c.MODEL,
                input_tokens=0, output_tokens=0, cost_usd=0, cost_basis='test', elapsed_seconds=0)) as ask:
            page = self.page().run()
            self.assertFalse(page.exception)
            self.assertEqual(len(page.chat_input), 0)
            page.text_input[0].set_value('wrong')
            page.button[0].click().run()
            self.assertFalse(page.exception)
            self.assertEqual(len(page.chat_input), 0)
            page.session_state['login_retry_at'] = 0
            page.text_input[0].set_value('test-only-password')
            page.button[0].click().run()
            self.assertFalse(page.exception)
            self.assertEqual(len(page.chat_input), 1)
            page.session_state['chat_question_count'] = c.MAX_SESSION_QUESTIONS
            page.run()
            self.assertEqual(len(page.chat_input), 0)
            ask.assert_not_called()
            page.button[0].click().run()
            self.assertEqual(len(page.chat_input), 0)
            self.assertEqual(page.session_state['chat_question_count'], c.MAX_SESSION_QUESTIONS)


if __name__ == '__main__':
    unittest.main()
