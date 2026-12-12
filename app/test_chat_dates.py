"""Prevent invented years and out-of-coverage weather lookups."""
import unittest
from unittest.mock import MagicMock, patch
from types import SimpleNamespace as N
import chatbot as c
from test_chatbot import response


def fresh():
    return dict(stale=False,freshness_unknown=False,row_count=1,records=[dict(
        table='sync_state',name='Marquette, KS, United States',
        first_day='2026-11-01',last_day='2026-12-27',
        first_hour='2026-11-01T06:00:00+00:00',last_hour='2026-12-28T05:00:00+00:00')])


class DateTests(unittest.TestCase):
    def test_missing_year_asks_before_provider_or_weather_lookup(self):
        client=MagicMock()
        with patch.object(c,'run_tool',return_value=fresh()) as tool:
            result=c.ask('Wind in Marquette near sunrise on Dec 14th?',client=client)
        self.assertEqual(result['status'],'clarification')
        self.assertIn('What year',result['answer'])
        client.chat.completions.create.assert_not_called()
        tool.assert_called_once_with('get_data_freshness',{})

    def test_model_invented_outside_year_never_queries_weather(self):
        client=MagicMock()
        call=N(id='wrongyear',function=N(name='get_town_comparison',
            arguments='{"hunt_date":"2024-12-14","window":"Sunrise to noon"}'))
        client.chat.completions.create.return_value=response(calls=[call])
        with patch.object(c,'run_tool',return_value=fresh()) as tool:
            result=c.ask('Wind on December 14, 2026?',client=client,data_cache={})
        self.assertEqual(result['status'],'outside_coverage')
        self.assertIn('2026-12-27',result['answer'])
        tool.assert_called_once_with('get_data_freshness',{})

    def test_stale_in_range_weather_is_still_queried(self):
        client=MagicMock()
        call=N(id='valid',function=N(name='get_sun_and_moon',
            arguments='{"town":"Marquette","hunt_date":"2026-12-14"}'))
        client.chat.completions.create.side_effect=[response(calls=[call]),response('Stored sunrise.')]
        old=fresh();old.update(stale=True)
        with patch.object(c,'run_tool',side_effect=[old,dict(row_count=1,records=[dict(day_id=1)])]) as tool:
            result=c.ask('Sunrise in Marquette on December 14, 2026?',client=client)
        self.assertEqual(result['status'],'ok')
        self.assertEqual(tool.call_count,2)

    def test_timestamp_ranges_block_wholly_outside_but_allow_partial_coverage(self):
        for tool,args in [
            ('get_hourly_weather',dict(town='Marquette',start='2024-12-14T00:00:00-06:00',end='2024-12-14T01:00:00-06:00')),
            ('get_rainfall_summary',dict(town='Marquette',end='2024-12-14T07:00:00-06:00',hours=72))]:
            self.assertIn('outside',c.coverage_error(tool,args,fresh()))
        self.assertIsNone(c.coverage_error('get_hourly_weather',dict(town='Marquette',
            start='2026-10-31T23:00:00-06:00',end='2026-11-01T01:00:00-06:00'),fresh()))
