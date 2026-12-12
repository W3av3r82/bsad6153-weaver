"""Event-wind facts must use the requested date and matching event sample."""
import unittest
from unittest.mock import MagicMock, patch
import chatbot as c


def fixture():
    return dict(row_count=2,summaries=[dict(town='Marquette, KS, United States',
        event_times=dict(sunrise_at='2026-12-14T13:41:00+00:00',sunset_at='2026-12-14T23:11:00+00:00'),
        requested_reading_times=dict(sunrise_at='2026-12-14T13:00:00+00:00',sunset_at='2026-12-14T23:00:00+00:00'))],
        records=[dict(town='Marquette, KS, United States',weather_id=1,valid_at='2026-12-14T13:00:00+00:00',source='fcst',wind_speed_mph=4.3,wind_direction_deg=310),
                 dict(town='Marquette, KS, United States',weather_id=2,valid_at='2026-12-14T23:00:00+00:00',source='fcst',wind_speed_mph=3.2,wind_direction_deg=9)])


class EventWindTests(unittest.TestCase):
    def test_reported_question_is_answered_without_model_generated_year_or_values(self):
        client=MagicMock()
        fresh=dict(stale=False,freshness_unknown=False,row_count=1,records=[])
        with patch.object(c,'run_tool',side_effect=[fresh,fixture()]) as tool:
            r=c.ask('What is the wind speed and direction for Dec 14, 2026 in Marquette at sunset',client=client)
        client.chat.completions.create.assert_not_called()
        self.assertEqual(r['answer_basis'],'code_event_wind')
        self.assertEqual(r['model'],'No LLM used')
        self.assertIn('No LLM request',r['cost_basis'])
        self.assertIn('2026-12-14',r['answer'])
        self.assertNotIn('2024',r['answer'])
        self.assertIn('sunset is 05:11:00 PM CST',r['answer'])
        self.assertIn('Forecast at 05:00 PM CST: wind 3.2 mph FROM N (9°)',r['answer'])
        self.assertIn('not an exact-event measurement',r['answer'])
        self.assertNotIn('4.3 mph',r['answer'])
        tool.assert_any_call('get_town_comparison',dict(hunt_date='2026-12-14',window='Near sunrise and sunset'))

    def test_sunrise_and_missing_endpoint_do_not_substitute_sunset_or_other_town(self):
        r=c.render_event_wind(('2026-12-14','Marquette','sunrise'),fixture())
        self.assertIn('sunrise is 07:41:00 AM CST',r)
        self.assertIn('07:00 AM CST: wind 4.3 mph',r)
        missing=fixture();missing['records']=missing['records'][:1]
        r=c.render_event_wind(('2026-12-14','Marquette','sunset'),missing)
        self.assertIn('missing or incomplete',r)
        self.assertNotIn('4.3 mph',r)
        wrong=fixture()
        wrong['summaries'][0]['requested_reading_times']['sunset_at']='2026-12-14T13:00:00+00:00'
        self.assertIn("can't verify",c.render_event_wind(('2026-12-14','Marquette','sunset'),wrong))

    def test_unsupported_or_mixed_questions_are_not_silently_reduced_to_wind(self):
        self.assertIsNone(c.event_wind_request('Which hunt is better for deer at sunset in Marquette on Dec 14, 2026?'))
        self.assertIsNone(c.event_wind_request('Wind and temperature at sunset in Marquette on Dec 14, 2026?'))
        self.assertIsNone(c.event_wind_request('Wind at sunset in Marquette on Dec 14?'))
        self.assertEqual(c.event_wind_request('Wind at sunrise in Marquette on 2026-12-14'),('2026-12-14','Marquette','sunrise'))
