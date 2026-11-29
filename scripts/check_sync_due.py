"""Read-only freshness gate; never calls the weather API or records a sync."""
from datetime import timedelta
import os
from pathlib import Path

import psycopg

REFRESH_AFTER = timedelta(hours=10)
TOWNS = ('Marquette, KS, United States', 'Elk City, KS, United States')


def refresh_due(now, latest_live, town_times):
    times = [latest_live, *town_times]
    if any(value is not None and (value.tzinfo is None or value > now) for value in times):
        raise ValueError('Invalid refresh timestamp; investigate before fetching.')
    if len(town_times) != len(TOWNS) or any(value is None for value in times):
        return True
    return now - min(times) >= REFRESH_AFTER


def main():
    with psycopg.connect(os.environ['DATABASE_URL'], connect_timeout=10,
                         options='-c default_transaction_read_only=on -c statement_timeout=10000') as conn:
        conn.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ')
        now, latest = conn.execute("""SELECT now(), max(finished_at)
            FROM public.sync_runs WHERE status=%s AND details->>'mode'=%s""",
            ('success', 'live')).fetchone()
        towns = conn.execute('''SELECT s.last_successful_refresh_at
            FROM public.locations l LEFT JOIN public.sync_state s USING (location_id)
            WHERE l.name = ANY(%s)''', (list(TOWNS),)).fetchall()
        due = refresh_due(now, latest, [row[0] for row in towns])
    output = os.environ.get('GITHUB_OUTPUT')
    if output:
        with Path(output).open('a', encoding='utf-8') as target:
            target.write(f'refresh={str(due).lower()}\n')
    print('Refresh due: missing coverage or at least 10 hours old.' if due else
          'Skip weather API: both towns refreshed less than 10 hours ago.')


if __name__ == '__main__':
    try:
        main()
    except (psycopg.Error, KeyError, ValueError, OSError):
        raise SystemExit('Freshness check failed. No weather request authorized; details withheld.') from None
