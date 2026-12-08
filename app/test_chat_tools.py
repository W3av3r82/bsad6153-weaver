"""Offline boundary checks: no keys, database or provider requests."""
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch, MagicMock

import chat_tools as t


class ChatToolTests(unittest.TestCase):
    def test_multi_day_rainfall_bounds_and_missingness(self):
        conn = MagicMock()
        conn.__enter__.return_value = conn
        conn.execute.return_value.fetchall.return_value = [dict(
            location_id=1, expected_hours=72, available_hours=71,
            missing_hours=1, missing_amounts=1, observed_hours=1,
            forecast_hours=70, observed_inches=None, predicted_inches=0.25,
            weather_ids=[7, 8])]
        with patch.object(t, '_reader', return_value=conn):
            result = t.get_rainfall_summary('Marquette', '2026-12-06T07:34:55-06:00', 72)
        self.assertEqual(result['bin_start'], '2026-12-03T13:00:00+00:00')
        self.assertEqual(result['bin_end_exclusive'], '2026-12-06T13:00:00+00:00')
        row = result['records'][0]
        self.assertFalse(row['rain_complete'])
        self.assertIsNone(row['observed_inches'])
        self.assertEqual(row['predicted_inches'], 0.25)
        self.assertEqual(row['weather_ids'], [7, 8])
        self.assertEqual(conn.execute.call_args.args[1][2], t.TOWNS[0])

    def test_rainfall_summary_invalid_bounds_never_query(self):
        with patch.object(t, '_reader') as reader:
            for hours in (0, 169, True, 72.5, '72'):
                self.assertIn('error', t.run_tool('get_rainfall_summary', dict(
                    town='Marquette', end='2026-12-06T07:34:55-06:00', hours=hours)))
            self.assertIn('error', t.run_tool('get_rainfall_summary', dict(
                town='Marquette', end='2026-12-06T07:34:55', hours=72)))
            reader.assert_not_called()

    def test_sunrise_comparison_does_not_use_website_buffer(self):
        from datetime import date
        sunrise = datetime(2026, 12, 6, 13, 23, 46, tzinfo=timezone.utc)
        astronomy = dict(sunrise_at=sunrise, timezone='America/Chicago')
        first, end = t._comparison_bounds(date(2026, 12, 6), 'Sunrise to noon', astronomy)
        self.assertEqual(first.hour, 13)  # 07:00 local, at/before actual sunrise
        self.assertEqual(end.hour, 19)  # exclusive 13:00 includes noon reading
        website_start, _ = t._comparison_bounds(date(2026, 12, 6), 'Morning', astronomy)
        self.assertEqual(website_start, sunrise-timedelta(minutes=30))

    def test_both_town_comparison_includes_noon_but_excludes_its_rain(self):
        conn = MagicMock()
        conn.__enter__.return_value = conn
        sunrise = datetime(2026, 12, 6, 13, 34, tzinfo=timezone.utc)
        astronomy = dict(day_id=2, location_id=1, sunrise_at=sunrise,
                         sunset_at=sunrise+timedelta(hours=10), timezone='America/Chicago')
        conn.execute.return_value.fetchall.return_value = [astronomy]
        def hours(*args):
            return [dict(weather_id=i,location_id=1,valid_at=sunrise.replace(minute=0)+timedelta(hours=i),
                source='fcst',temperature_f=50-i,wind_speed_mph=10+i,wind_direction_deg=0,
                precipitation_in=10 if i==5 else 1,precipitation_probability_pct=50) for i in range(6)]
        with patch.object(t, '_reader', return_value=conn), patch.object(t, '_hour_records', side_effect=hours):
            result = t.get_town_comparison('2026-12-06','Sunrise to noon')
        for s in result['summaries']:
            self.assertEqual(s['expected_hours'],6)
            self.assertEqual(s['available_hours'],6)
            self.assertTrue(s['endpoint_available'])
            self.assertEqual(s['available_rain_sum_in'],5)
            self.assertEqual(s['reading_changes']['temperature_f']['change'],-5)
        self.assertEqual(sum(r.get('noon_endpoint',False) for r in result['records']),2)

    def test_event_comparison_checks_both_towns_and_keeps_missing_endpoint_unknown(self):
        conn = MagicMock()
        conn.__enter__.return_value = conn
        start=datetime(2026,12,6,13,tzinfo=timezone.utc)
        astronomy=dict(day_id=2,location_id=1,sunrise_at=start+timedelta(minutes=34),
                       sunset_at=start+timedelta(hours=10,minutes=10),timezone='America/Chicago')
        conn.execute.return_value.fetchall.return_value=[astronomy]
        row=dict(weather_id=1,location_id=1,valid_at=start,source='fcst',temperature_f=50,
                 wind_speed_mph=10,wind_direction_deg=0,precipitation_in=None,precipitation_probability_pct=50)
        with patch.object(t,'_reader',return_value=conn), patch.object(t,'_hour_records',return_value=[row]) as lookup:
            result=t.get_town_comparison('2026-12-06','Near sunrise and sunset')
        self.assertEqual(lookup.call_count,2)
        for s in result['summaries']:
            self.assertEqual(s['missing_hours'],1)
            self.assertEqual(s['reading_changes'],{})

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
