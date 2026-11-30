"""Offline tests: synthetic records only; no API or database connections."""
import sys
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch, MagicMock
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))
import read_model
from weather_model import TOWNS, hour_bins, hunt_window, local_at, summarize, compass

UTC = timezone.utc
ZONE = 'America/Chicago'
DAY = date(2026, 11, 26)


def fixture():
    refreshed = datetime.now(UTC)-timedelta(hours=1)
    places, days, hours = [], [], []
    for ident, name in enumerate(TOWNS, 1):
        places.append(dict(location_id=ident, name=name, timezone=ZONE,
                           last_successful_refresh_at=refreshed,
                           forecast_through=local_at(DAY+timedelta(days=2), 0, ZONE)))
        days.append(dict(location_id=ident, sunrise_at=local_at(DAY, 7, ZONE)+timedelta(minutes=15),
                         sunset_at=local_at(DAY, 17, ZONE)+timedelta(minutes=10),
                         moonrise_at=None, moonset_at=None, moon_phase=0.57))
        for instant in hour_bins(local_at(DAY-timedelta(days=4), 0, ZONE),
                                 local_at(DAY+timedelta(days=2), 0, ZONE)):
            hours.append(dict(location_id=ident, valid_at=instant, source='fcst',
                              temperature_f=40, wind_speed_mph=8, wind_direction_deg=350,
                              precipitation_in=0.1, precipitation_probability_pct=25))
    return dict(places=places, days=days, hours=hours, finished_at=refreshed)


class WindowTests(unittest.TestCase):
    def test_exact_hunt_windows(self):
        day = fixture()['days'][0]
        expected = {'Morning': ((6, 45), (12, 0)),
                    'Afternoon': ((13, 0), (17, 40)),
                    'All day': ((6, 45), (17, 40))}
        for period, ends in expected.items():
            start, end = hunt_window(DAY, period, day, ZONE)
            self.assertEqual(tuple((t.astimezone(ZoneInfo(ZONE)).hour,
                                    t.astimezone(ZoneInfo(ZONE)).minute) for t in (start, end)), ends)
        self.assertIsNone(hunt_window(DAY, 'Morning', {}, ZONE))
        self.assertIsNone(hunt_window(DAY, 'All day', {'sunrise_at': day['sunrise_at']}, ZONE))

    def test_dst_and_half_hour_bins(self):
        for day, expected in ((date(2026, 11, 1), 25), (date(2026, 3, 8), 23)):
            self.assertEqual(len(hour_bins(local_at(day, 0, ZONE),
                                           local_at(day+timedelta(days=1), 0, ZONE))), expected)
        start = local_at(DAY, 6, ZONE)+timedelta(minutes=45)
        self.assertEqual(len(hour_bins(start-timedelta(hours=72), start)), 73)

    def test_missing_rain_is_not_zero_and_partial_is_flagged(self):
        start = local_at(DAY, 8, ZONE)
        empty = summarize([], start, start+timedelta(hours=2))
        self.assertIsNone(empty['rain'])
        self.assertFalse(empty['rain_complete'])
        row = dict(valid_at=start, source='obs', precipitation_in=None)
        partial = summarize([row], start, start+timedelta(hours=2))
        self.assertEqual(partial['missing_hours'], 1)
        self.assertEqual(partial['missing']['precipitation_in'], 1)
        self.assertIsNone(partial['rain'])
        row['precipitation_in'] = 0
        partial = summarize([row], start, start+timedelta(hours=2))
        self.assertEqual(partial['rain'], 0)
        self.assertFalse(partial['rain_complete'])

    def test_source_mix_and_wind_wrap(self):
        start = local_at(DAY, 8, ZONE)
        rows = [dict(valid_at=start, source='obs', precipitation_in=0.1),
                dict(valid_at=start+timedelta(hours=1), source='fcst', precipitation_in=0.2)]
        result = summarize(rows, start, start+timedelta(hours=2))
        self.assertEqual(result['sources'], {'obs': 1, 'fcst': 1})
        self.assertAlmostEqual(result['rain'], 0.3)
        self.assertEqual(compass(359), 'N')
        self.assertEqual(compass(1), 'N')
        self.assertEqual(compass(180), 'S')


class AccessTests(unittest.TestCase):
    def test_connection_error_does_not_expose_details(self):
        with patch.object(read_model, 'connect_reader', side_effect=RuntimeError('SECRET_SERVER_DETAILS')):
            with self.assertRaises(read_model.DataUnavailable) as caught:
                read_model.load_catalog.__wrapped__()
        self.assertNotIn('SECRET', str(caught.exception))

    def test_non_reader_role_rejected(self):
        conn = MagicMock()
        conn.execute.return_value.fetchone.return_value = {'role': 'postgres'}
        with self.assertRaises(read_model.DataUnavailable):
            read_model.check_role(conn)

    def test_date_and_town_values_bound_not_pasted(self):
        conn = MagicMock()
        conn.execute.return_value.fetchone.side_effect = [{'role': 'app_reader'}, {'finished_at': None}]
        conn.execute.return_value.fetchall.return_value = []
        with patch.object(read_model, 'connect_reader') as connect:
            connect.return_value.__enter__.return_value = conn
            read_model.load_board.__wrapped__(DAY, (TOWNS[0],))
        calls = conn.execute.call_args_list
        self.assertEqual(len(calls), 5)
        for call in calls[1:]:
            sql, params = call.args
            self.assertNotIn(TOWNS[0], sql)
            self.assertNotIn(str(DAY), sql)
            self.assertTrue(params)
        self.assertEqual(calls[2].args[1], ([TOWNS[0]], DAY))
        self.assertIn("details->>'mode' = %s", calls[-1].args[0])


class PageTests(unittest.TestCase):
    def page(self):
        from streamlit.testing.v1 import AppTest
        return AppTest.from_file(str(Path(__file__).with_name('streamlit_app.py')), default_timeout=20)

    def test_views_periods_and_date_interactions(self):
        board = fixture()
        catalog = dict(first_day=DAY-timedelta(days=5), last_day=DAY+timedelta(days=5),
                       finished_at=board['finished_at'])
        with patch.object(read_model, 'load_catalog', return_value=catalog), \
             patch.object(read_model, 'load_board', return_value=board) as load:
            page = self.page().run()
            self.assertFalse(page.exception)
            for period in ('Afternoon', 'All day', 'Morning'):
                page.selectbox[0].select(period).run()
                self.assertFalse(page.exception)
            page.date_input[0].set_value(DAY).run()
            self.assertEqual(load.call_args.args[0], DAY)
            page.selectbox[1].select('Hourly detail').run()
            self.assertFalse(page.exception)
            self.assertTrue(any('Wind arrows point' in item.value for item in page.caption))
            self.assertTrue(any(item.value == 'Marquette · Hourly weather' for item in page.subheader))
            page.selectbox[2].select(TOWNS[1]).run()
            self.assertEqual(load.call_args.args[1], (TOWNS[1],))

    def test_safe_error_and_empty_results(self):
        with patch.object(read_model, 'load_catalog', side_effect=read_model.DataUnavailable('Please try again later.')):
            page = self.page().run()
            self.assertFalse(page.exception)
            self.assertIn('Please try again later.', page.warning[0].value)
        with patch.object(read_model, 'load_catalog', return_value=dict(first_day=None, last_day=None, finished_at=None)):
            page = self.page().run()
            self.assertFalse(page.exception)
            self.assertTrue(page.info)

    def test_stale_warning(self):
        board = fixture()
        old = datetime.now(UTC)-timedelta(hours=13)
        board['finished_at'] = old
        catalog = dict(first_day=DAY, last_day=DAY, finished_at=old)
        with patch.object(read_model, 'load_catalog', return_value=catalog), \
             patch.object(read_model, 'load_board', return_value=board):
            page = self.page().run()
            self.assertFalse(page.exception)
            self.assertTrue(any('stale' in w.value for w in page.warning))


if __name__ == '__main__':
    unittest.main()
