"""Offline boundary checks: no keys, database or provider requests."""
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch, MagicMock

import chat_tools as t


class ChatToolTests(unittest.TestCase):
    def test_sunrise_comparison_does_not_use_website_buffer(self):
        from datetime import date
        sunrise = datetime(2026, 12, 6, 13, 23, 46, tzinfo=timezone.utc)
        astronomy = dict(sunrise_at=sunrise, timezone='America/Chicago')
        first, end = t._comparison_bounds(date(2026, 12, 6), 'Sunrise to noon', astronomy)
        self.assertEqual(first.hour, 14)  # 08:00 local, after actual sunrise
        self.assertEqual(end.hour, 18)  # noon local
        website_start, _ = t._comparison_bounds(date(2026, 12, 6), 'Morning', astronomy)
        self.assertEqual(website_start, sunrise-timedelta(minutes=30))

    def test_rotation_across_north_and_missing_hour(self):
        start = datetime(2026, 12, 6, tzinfo=timezone.utc)
        rows = [dict(valid_at=start+timedelta(hours=i), wind_direction_deg=d)
                for i, d in enumerate((87, 7, 341))]
        rotations = t._wind_rotations(rows)
        self.assertEqual([r['direction'] for r in rotations], ['counterclockwise']*2)
        self.assertEqual(rotations[1]['shortest_change_deg'], -26)
        rows[1]['valid_at'] += timedelta(hours=3)
        self.assertEqual(t._wind_rotations(rows), [])

    def test_invalid_model_arguments_never_open_database(self):
        with patch.object(t, '_reader') as reader:
            for name, args in [
                ('get_sun_and_moon', dict(town='Wichita', hunt_date='2026-12-01')),
                ('get_sun_and_moon', dict(town='Marquette', hunt_date='2026-02-30')),
                ('get_hourly_weather', dict(town='Marquette', start='2026-12-01T00:00', end='2026-12-01T01:00')),
                ('get_hourly_weather', dict(town='Marquette', start='2026-12-01T00:00Z', end='2026-12-03T00:00Z')),
                ('get_town_comparison', dict(hunt_date='2026-12-01', window='DROP TABLE')),
                ('get_data_freshness', dict(sql='DELETE FROM sync_runs')),
                ('delete_records', {}),
            ]:
                self.assertIn('error', t.run_tool(name, args))
            reader.assert_not_called()

    def test_partial_rain_is_unknown_and_keeps_prediction_source(self):
        start = datetime(2026, 12, 1, 12, tzinfo=timezone.utc)
        row = dict(weather_id=7, location_id=1, valid_at=start, source='fcst',
                   temperature_f=30, wind_speed_mph=5, wind_direction_deg=90,
                   precipitation_in=None, precipitation_probability_pct=None)
        result = t._hours_result([row], start, start+timedelta(hours=2))
        self.assertIsNone(result['available_rain_sum_in'])
        self.assertFalse(result['rain_complete'])
        self.assertEqual(result['missing_hours'], 1)
        self.assertEqual(result['source_counts'], dict(obs=0, fcst=1))
        self.assertEqual(row['wind_from'], 'E')
        self.assertEqual(row['weather_id'], 7)

    def test_fresh_run_with_stale_town_warns(self):
        now = datetime(2026, 12, 1, 12, tzinfo=timezone.utc)
        conn = MagicMock()
        conn.execute.return_value.fetchone.return_value = dict(checked_at=now)
        conn.execute.return_value.fetchall.side_effect = [
            [dict(run_id=10, finished_at=now)],
            [dict(location_id=1, run_id=10, last_successful_refresh_at=now),
             dict(location_id=2, run_id=9, last_successful_refresh_at=now-timedelta(hours=13))]]
        with patch.object(t, '_reader', return_value=conn):
            conn.__enter__.return_value = conn
            result = t.get_data_freshness()
        self.assertTrue(result['stale'])
        self.assertFalse(result['freshness_unknown'])
        self.assertEqual(result['row_count'], 3)
        self.assertEqual(result['records'][2]['age_hours'], 13.0)

    def test_wrong_session_role_closes_connection(self):
        conn = MagicMock()
        conn.execute.return_value.fetchone.return_value = dict(current_role='app_reader', session_role='postgres')
        with patch.object(t, 'connect_reader', return_value=conn):
            with self.assertRaises(t.DataUnavailable):
                t._reader()
        conn.close.assert_called_once()

    def test_database_errors_are_not_exposed(self):
        with patch.object(t, '_reader', side_effect=RuntimeError('private connection secret')):
            result = t.run_tool('get_data_freshness', {})
        self.assertNotIn('secret', str(result))
        self.assertEqual(result['row_count'], 0)

    def test_row_limit_fails_without_partial_answer(self):
        with self.assertRaises(ValueError):
            t._result([{}]*51)


if __name__ == '__main__':
    unittest.main()
