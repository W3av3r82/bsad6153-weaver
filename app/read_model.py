"""Parameterized SELECTs through APP_DATABASE_URL only."""
import os
from datetime import timedelta
from pathlib import Path

import psycopg
from psycopg.rows import dict_row
from dotenv import load_dotenv
import streamlit as st

from weather_model import TOWNS
from db_deadline import WORK_DEADLINE, DeadlineConnection, remaining

load_dotenv(Path(__file__).resolve().parents[1]/'.env', override=False)
CACHE_SECONDS = 300


class DataUnavailable(Exception):
    """Safe public error without connection details."""


def connect_reader():
    url = os.environ.get('APP_DATABASE_URL', '')
    if not url:
        raise DataUnavailable('Weather data is not connected yet. Please try again later.')
    # No owner connection or fallback. Every transaction starts read-only.
    connect = DeadlineConnection.connect if WORK_DEADLINE.get() is not None else psycopg.connect
    timeout = max(1, min(5, int(remaining()))) if WORK_DEADLINE.get() is not None else 10
    return connect(url, connect_timeout=timeout, row_factory=dict_row,
                          options='-c default_transaction_read_only=on -c statement_timeout=15000')


def check_role(conn):
    row = conn.execute('SELECT current_user AS role').fetchone()
    if row['role'] != 'app_reader':
        raise DataUnavailable('Weather data is temporarily unavailable. Please try again later.')


def freshness(conn):
    return conn.execute("""
        SELECT max(finished_at) AS finished_at FROM public.sync_runs
        WHERE status = %s AND finished_at IS NOT NULL AND details->>'mode' = %s
    """, ('success', 'live')).fetchone()['finished_at']


@st.cache_data(ttl=CACHE_SECONDS, max_entries=4, show_spinner=False)
def load_catalog():
    try:
        with connect_reader() as conn:
            conn.isolation_level = psycopg.IsolationLevel.REPEATABLE_READ
            check_role(conn)
            rows = conn.execute("""
                SELECT min(d.local_date) AS first_day, max(d.local_date) AS last_day
                FROM public.daily_conditions d JOIN public.locations l USING(location_id)
                WHERE l.name = ANY(%s)
            """, (list(TOWNS),)).fetchone()
            return {**rows, 'finished_at': freshness(conn)}
    except DataUnavailable:
        raise
    except Exception:
        raise DataUnavailable('Weather data is unavailable right now. Please try again in a minute.') from None


@st.cache_data(ttl=CACHE_SECONDS, max_entries=64, show_spinner=False)
def load_board(hunt_date, town_names):
    """Date and town controls are bound parameters, never pasted into SQL."""
    if not town_names or any(t not in TOWNS for t in town_names):
        raise DataUnavailable('Please select a supported town.')
    try:
        with connect_reader() as conn:
            conn.isolation_level = psycopg.IsolationLevel.REPEATABLE_READ
            check_role(conn)
            places = conn.execute("""
                SELECT l.location_id,l.name,l.timezone,s.last_successful_refresh_at,s.forecast_through
                FROM public.locations l LEFT JOIN public.sync_state s USING(location_id)
                WHERE l.name = ANY(%s) ORDER BY l.name
            """, (list(town_names),)).fetchall()
            days = conn.execute("""
                SELECT d.* FROM public.daily_conditions d JOIN public.locations l USING(location_id)
                WHERE l.name = ANY(%s) AND d.local_date = %s
            """, (list(town_names), hunt_date)).fetchall()
            hours = conn.execute("""
                SELECT w.location_id,w.valid_at,w.source,w.temperature_f,w.wind_speed_mph,
                       w.wind_direction_deg,w.precipitation_in,w.precipitation_probability_pct
                FROM public.hourly_weather w JOIN public.locations l USING(location_id)
                WHERE l.name = ANY(%s) AND w.local_date >= %s AND w.local_date < %s
                ORDER BY w.location_id,w.valid_at
            """, (list(town_names), hunt_date-timedelta(days=4),
                  hunt_date+timedelta(days=2))).fetchall()
            return dict(places=places, days=days, hours=hours, finished_at=freshness(conn))
    except DataUnavailable:
        raise
    except Exception:
        # Never return raw exception strings, tracebacks, hostnames or credentials.
        raise DataUnavailable('Weather data is unavailable right now. Please try again in a minute.') from None
