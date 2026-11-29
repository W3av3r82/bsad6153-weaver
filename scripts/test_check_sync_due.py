"""Offline checks for freshness gating and stale/missing town state."""
from datetime import datetime, timedelta, timezone
import unittest

from check_sync_due import refresh_due


class FreshnessTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 11, 29, 17, tzinfo=timezone.utc)

    def test_fresh_towns_skip(self):
        fresh = self.now - timedelta(hours=9, minutes=59)
        self.assertFalse(refresh_due(self.now, fresh, [fresh, fresh]))

    def test_ten_hour_boundary_refreshes(self):
        old = self.now - timedelta(hours=10)
        self.assertTrue(refresh_due(self.now, old, [old, old]))

    def test_global_success_cannot_hide_stale_town(self):
        self.assertTrue(refresh_due(self.now, self.now,
                                    [self.now, self.now-timedelta(hours=13)]))

    def test_missing_history_or_town_refreshes(self):
        for latest, towns in [(None, [self.now, self.now]),
                              (self.now, [self.now, None]), (self.now, [self.now])]:
            with self.subTest(latest=latest, towns=towns):
                self.assertTrue(refresh_due(self.now, latest, towns))

    def test_invalid_clock_stops_instead_of_fetching(self):
        for invalid in (self.now+timedelta(minutes=1), self.now.replace(tzinfo=None)):
            with self.assertRaises(ValueError):
                refresh_due(self.now, invalid, [self.now, self.now])


if __name__ == '__main__':
    unittest.main()
