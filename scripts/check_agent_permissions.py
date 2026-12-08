"""Preview by default. --run tests actual limited logins, rolls back ALL test rows.

No owner URL, API calls, model requests, passwords or raw connection errors printed.
Identity sequences can advance even when test rows roll back; gaps are normal.
"""
import argparse
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DENIALS = {
    'agent_writer': (
        ('delete_weather', 'DELETE FROM public.hourly_weather WHERE FALSE'),
        ('approve_proposal', "UPDATE public.agent_proposals SET status='accepted', reviewed_at=now() WHERE FALSE"),
        ('insert_accepted', "INSERT INTO public.agent_proposals(run_id,content,evidence,status) SELECT 0,'test','{}'::jsonb,'accepted' WHERE FALSE"),
    ),
    'app_reader': (
        ('change_content', "UPDATE public.agent_proposals SET content='changed' WHERE FALSE"),
    ),
}


def check_role(conn, expected):
    role = conn.execute('SELECT current_user, session_user').fetchone()
    if role != (expected, expected):
        raise ValueError('Unexpected connection role; stop before tests.')


def check_connection(url, expected):
    import psycopg
    good = True
    with psycopg.connect(url, connect_timeout=10, autocommit=True,
                        options='-c statement_timeout=10000 -c lock_timeout=3000') as conn:
        check_role(conn, expected)
        print(f'ROLE: {expected} (current_user and session_user confirmed)')
        with conn.transaction(force_rollback=True):
            conn.execute('SELECT run_id FROM public.agent_runs LIMIT 1')
            conn.execute('SELECT proposal_id FROM public.agent_proposals LIMIT 1')
            for label, sql in DENIALS[expected]:
                print('SQL:', sql)
                try:
                    with conn.transaction():  # savepoint after expected denial
                        conn.execute(sql)
                except psycopg.errors.InsufficientPrivilege:
                    print(f'PASS {label}: permission denied, SQLSTATE 42501')
                except psycopg.Error as error:
                    print(f'FAIL {label}: unexpected SQLSTATE {error.sqlstate}')
                    good = False
                else:
                    print(f'FAIL {label}: unexpectedly allowed; zero rows targeted; rolling back')
                    good = False
            if expected == 'agent_writer':
                row = conn.execute("INSERT INTO public.agent_runs(goal) VALUES (%s) RETURNING run_id", ('Rollback-only permission check',)).fetchone()
                proposal = conn.execute('''INSERT INTO public.agent_proposals(run_id,content,evidence)
                    VALUES (%s,%s,%s::jsonb) RETURNING status,reviewed_at,reviewer_note''',
                    (row[0], 'Rollback-only test proposal', '{}')).fetchone()
                if proposal != ('pending', None, None):
                    print('FAIL: pending defaults not confirmed');good = False
                else:
                    print('PASS: allowed proposal insertion defaults to pending, with no review')
            else:
                conn.execute("UPDATE public.agent_proposals SET status='rejected', reviewed_at=now(), reviewer_note='rollback-only' WHERE FALSE")
                print('PASS: review-column UPDATE permitted (zero rows; not a real human review)')
        print('ROLLBACK: test rows not retained; identity sequences may have advanced.')
    return good


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', action='store_true')
    args = parser.parse_args()
    for role, tests in DENIALS.items():
        for label, sql in tests:
            print(f'{role} / {label}: {sql}')
    if not args.run:
        print('PREVIEW ONLY: no credentials read or database connections made.')
        return 0
    from dotenv import dotenv_values
    config = {**dotenv_values(ROOT/'.env'), **os.environ}
    urls = [(config.get('AGENT_DATABASE_URL'), 'agent_writer'),
            (config.get('APP_DATABASE_URL'), 'app_reader')]
    if any(not url for url, _ in urls):
        print('FAIL: limited connection configuration missing. No owner fallback.')
        return 1
    try:
        results = [check_connection(url, role) for url, role in urls]
    except Exception:
        print('FAIL: connection/check incomplete; inspect setup privately. Details withheld.')
        return 1
    print('PASS all four denials and allowed-operation checks.' if all(results) else 'FAIL: grants do not match design.')
    return 0 if all(results) else 1


if __name__ == '__main__':
    raise SystemExit(main())
