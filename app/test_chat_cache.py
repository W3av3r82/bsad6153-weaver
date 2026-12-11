"""Session reuse must never cross scopes, sync versions or expiry boundaries."""
import json
import unittest
from types import SimpleNamespace as N
from unittest.mock import MagicMock, patch
import chatbot as c
from test_chatbot import response


class CacheTests(unittest.TestCase):
    def test_model_timestamps_are_local_instants_without_mutating_source_trace(self):
        result=dict(records=[dict(sunrise_at='2026-12-06T13:34:16+00:00',
                                 sunset_at=None, source='fcst')],
                    start='2026-07-06T12:00:00Z')
        packed=json.loads(c.tool_context(result))
        self.assertEqual(packed['records'][0]['sunrise_at'],'2026-12-06T07:34:16-06:00')
        self.assertEqual(packed['start'],'2026-07-06T07:00:00-05:00')
        self.assertEqual(result['records'][0]['sunrise_at'],'2026-12-06T13:34:16+00:00')
        self.assertIsNone(packed['records'][0]['sunset_at'])

    def client(self, day='2026-12-06'):
        client=MagicMock()
        call=N(id='lookup',function=N(name='get_town_comparison',arguments=json.dumps(
            dict(hunt_date=day,window='Sunrise to noon'))))
        client.chat.completions.create.side_effect=[response(calls=[call]),response('Comparison.')]
        return client

    def fresh(self,run=1,age=1):
        return dict(row_count=1,records=[dict(run_id=run,age_hours=age)],
                    stale=False,freshness_unknown=False)

    def test_reuse_checks_live_freshness_keeps_provenance_and_isolates_trace(self):
        cache={}
        weather=dict(row_count=1,records=[dict(weather_id=12,temperature_f=None)])
        with patch.object(c,'run_tool',side_effect=[self.fresh(),weather,self.fresh(age=2)]) as tool:
            first=c.ask('Compare towns',client=self.client(),data_cache=cache)
            first['trace'][1]['result']['records'][0]['temperature_f']=999
            second=c.ask('Compare towns',client=self.client(),data_cache=cache)
        self.assertEqual(tool.call_count,3)
        self.assertEqual([call.args[0] for call in tool.call_args_list],
                         ['get_data_freshness','get_town_comparison','get_data_freshness'])
        result=second['trace'][1]['result']
        self.assertIsNone(result['records'][0]['temperature_f'])
        self.assertTrue(result['cache_info']['reused'])
        self.assertIn('retrieved_at',result['cache_info'])
        self.assertIn('12',second['answer'])  # Source IDs are retained.

    def test_new_sync_expiry_and_different_scope_force_new_lookup(self):
        for changed in ('sync','expired','scope'):
            with self.subTest(changed=changed):
                cache={}
                weather=dict(row_count=1,records=[dict(weather_id=12)])
                with patch.object(c,'run_tool',side_effect=[self.fresh(),weather]):
                    c.ask('Compare towns',client=self.client(),data_cache=cache)
                if changed=='expired':
                    for key,entry in cache.items():
                        if key!='_sync':entry['at']-=c.CACHE_SECONDS+1
                with patch.object(c,'run_tool',side_effect=[self.fresh(run=2 if changed=='sync' else 1),weather]) as tool:
                    c.ask('Compare towns',client=self.client('2026-12-07' if changed=='scope' else '2026-12-06'),data_cache=cache)
                self.assertEqual(tool.call_count,2)

    def test_failures_are_not_cached(self):
        cache={}
        with patch.object(c,'run_tool',side_effect=[self.fresh(),dict(error='unavailable')]):
            c.ask('Compare towns',client=self.client(),data_cache=cache)
        self.assertEqual(list(cache),['_sync'])
