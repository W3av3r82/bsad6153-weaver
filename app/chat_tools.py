"""Four bounded, read-only tools. No model-written SQL or provider calls."""
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from zoneinfo import ZoneInfo

import psycopg

from read_model import connect_reader, DataUnavailable
from weather_model import TOWNS, PERIODS, FIELDS, hunt_window, hour_bins, summarize, compass, local_at

MAX_ROWS = 50
STALE_HOURS = 12
COMPARISON_WINDOWS = PERIODS + ('Sunrise to noon',)


def _date(value):
    if not isinstance(value, str):
        raise ValueError('Use a date in YYYY-MM-DD format.')
    parsed = date.fromisoformat(value)
    if parsed.isoformat() != value:
        raise ValueError('Use a date in YYYY-MM-DD format.')
    return parsed


def _town(value):
    if value not in ('Marquette', 'Elk City'):
        raise ValueError('Choose Marquette or Elk City.')
    return TOWNS[0] if value == 'Marquette' else TOWNS[1]


def _instant(value):
    if not isinstance(value, str):
        raise ValueError('Use an ISO timestamp with a timezone offset.')
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError('Include a timezone offset in each timestamp.')
    return parsed.astimezone(timezone.utc)


def _reader():
    conn = connect_reader()
    try:
        conn.isolation_level = psycopg.IsolationLevel.REPEATABLE_READ
        role = conn.execute('SELECT current_user AS current_role, session_user AS session_role').fetchone()
        if role['current_role'] != 'app_reader' or role['session_role'] != 'app_reader':
            raise DataUnavailable('Weather data is temporarily unavailable.')
        return conn
    except Exception:
        conn.close()
        raise


def _safe(value):
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, dict):
        return {k: _safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_safe(v) for v in value]
    return value


def _result(records, **metadata):
    if len(records) > MAX_ROWS:
        raise ValueError('Result exceeds the row limit. Narrow the time window.')
    return _safe(dict(records=records, row_count=len(records), **metadata))


def _hour_records(conn, name, start, end):
    # Whole hourly bins overlapping [start,end), matching the website.
    first = start.replace(minute=0, second=0, microsecond=0)
    return conn.execute('''
        SELECT w.weather_id,w.location_id,w.valid_at,w.source,w.temperature_f,
               w.wind_speed_mph,w.wind_direction_deg,w.precipitation_in,
               w.precipitation_probability_pct
        FROM public.hourly_weather w JOIN public.locations l USING(location_id)
        WHERE l.name = %s AND w.valid_at >= %s AND w.valid_at < %s
        ORDER BY w.valid_at LIMIT %s
    ''', (name, first, end, MAX_ROWS)).fetchall()


def _comparison_bounds(day, window, astronomy):
    if window != 'Sunrise to noon':
        return hunt_window(day, window, astronomy, astronomy['timezone'])
    sunrise = astronomy.get('sunrise_at')
    if sunrise is None:
        return None
    # This explicit option compares readings at/after sunrise, matching reference
    # SQL. Do not include the partly pre-sunrise hourly bin from website Morning.
    start = sunrise.astimezone(timezone.utc)
    rounded = start.replace(minute=0, second=0, microsecond=0)
    first = rounded if rounded == start else rounded+timedelta(hours=1)
    end = local_at(day, 12, astronomy['timezone'])
    return (first, end) if end > first else None


def _wind_rotations(rows):
    changes = []
    for previous, current in zip(rows, rows[1:]):
        a, b = previous.get('wind_direction_deg'), current.get('wind_direction_deg')
        if a is None or b is None or current['valid_at']-previous['valid_at'] != timedelta(hours=1):
            continue
        delta = (float(b)-float(a)+180) % 360-180
        direction = ('ambiguous' if abs(delta) == 180 else
                     'clockwise' if delta > 0 else 'counterclockwise' if delta < 0 else 'unchanged')
        changes.append(dict(from_at=previous['valid_at'], to_at=current['valid_at'],
                            from_deg=float(a), to_deg=float(b), direction=direction,
                            shortest_change_deg=None if abs(delta) == 180 else delta))
    return changes


def _hours_result(rows, start, end):
    summary = summarize(rows, start, end)
    for row in rows:
        row['wind_from'] = compass(row['wind_direction_deg'])
        row['local_time'] = row['valid_at'].astimezone(ZoneInfo('America/Chicago'))
    return dict(start=start, end=end, wind_rotation_steps=_wind_rotations(rows), expected_hours=summary['expected'],
                available_hours=summary['available'], missing_hours=summary['missing_hours'],
                missing_fields=summary['missing'], source_counts=summary['sources'],
                temperature_range_f=summary['temperature_f'], wind_speed_range_mph=summary['wind_speed_mph'],
                available_rain_sum_in=summary['rain'], rain_complete=summary['rain_complete'],
                max_available_hourly_rain_probability_pct=summary['probability'])


def get_data_freshness():
    with _reader() as conn:
        now = conn.execute('SELECT now() AS checked_at').fetchone()['checked_at']
        runs = conn.execute('''
            SELECT run_id,started_at,finished_at,status FROM public.sync_runs
            WHERE status = %s AND finished_at IS NOT NULL AND details->>'mode' = %s
            ORDER BY finished_at DESC,run_id DESC LIMIT %s
        ''', ('success', 'live', 1)).fetchall()
        towns = conn.execute('''
            SELECT l.location_id,l.name,s.run_id,s.last_successful_refresh_at,s.forecast_through
            FROM public.locations l LEFT JOIN public.sync_state s USING(location_id)
            WHERE l.name = ANY(%s) ORDER BY l.name LIMIT %s
        ''', (list(TOWNS), 2)).fetchall()
    timestamps = [r['finished_at'] for r in runs] + [r['last_successful_refresh_at'] for r in towns]
    unknown = len(runs) != 1 or len(towns) != 2 or any(t is None or t > now for t in timestamps)
    stale = unknown or any(now-t > timedelta(hours=STALE_HOURS) for t in timestamps if t is not None)
    for r in runs:
        t = r['finished_at']
        r['age_hours'] = round((now-t).total_seconds()/3600, 2) if t is not None and t <= now else None
    for r in towns:
        t = r['last_successful_refresh_at']
        r['age_hours'] = round((now-t).total_seconds()/3600, 2) if t is not None and t <= now else None
    records = [dict(table='sync_runs', **r) for r in runs] + [dict(table='sync_state', **r) for r in towns]
    return _result(records, checked_at=now, stale=stale, freshness_unknown=unknown,
                   stale_threshold_hours=STALE_HOURS,
                   meaning='Live retrieval time, not accuracy or age of selected historical records.')


def get_hourly_weather(town, start, end):
    name, first, last = _town(town), _instant(start), _instant(end)
    if not timedelta(0) < last-first <= timedelta(hours=24):
        raise ValueError('Choose a positive window no longer than 24 hours; split longer periods.')
    with _reader() as conn:
        rows = _hour_records(conn, name, first, last)
    return _result(rows, town=town, **_hours_result(rows, first, last),
                   semantics='Whole overlapping hourly bins; rainfall is not prorated. fcst remains prediction even after its date. Wind is FROM; speed is not gusts.')


def get_sun_and_moon(town, hunt_date):
    name, day = _town(town), _date(hunt_date)
    with _reader() as conn:
        rows = conn.execute('''
            SELECT d.day_id,d.location_id,d.local_date,d.sunrise_at,d.sunset_at,
                   d.moonrise_at,d.moonset_at,d.moon_phase,l.timezone
            FROM public.daily_conditions d JOIN public.locations l USING(location_id)
            WHERE l.name = %s AND d.local_date = %s LIMIT %s
        ''', (name, day, 1)).fetchall()
    for row in rows:
        for field in ('sunrise_at', 'sunset_at', 'moonrise_at', 'moonset_at'):
            if row[field] is not None:
                row[field] = row[field].astimezone(ZoneInfo(row['timezone']))
    return _result(rows, town=town, hunt_date=day,
                   semantics='Missing event times are unknown, not midnight. Phase is stored for the selected date; no deer-movement inference.')


def get_town_comparison(hunt_date, window):
    day = _date(hunt_date)
    if window not in COMPARISON_WINDOWS:
        raise ValueError('Choose a declared comparison window.')
    records, summaries = [], []
    with _reader() as conn:
        for name in TOWNS:
            days = conn.execute('''
                SELECT d.day_id,d.location_id,d.sunrise_at,d.sunset_at,l.timezone
                FROM public.daily_conditions d JOIN public.locations l USING(location_id)
                WHERE l.name = %s AND d.local_date = %s LIMIT %s
            ''', (name, day, 1)).fetchall()
            if not days:
                summaries.append(dict(town=name, unavailable='No astronomy record for this date.'))
                continue
            astronomy = days[0]
            records.append(dict(table='daily_conditions', **astronomy))
            bounds = _comparison_bounds(day, window, astronomy)
            if bounds is None or len(hour_bins(*bounds)) > 24:
                summaries.append(dict(town=name, unavailable='Hunt boundaries are unavailable.'))
                continue
            rows = _hour_records(conn, name, *bounds)
            summaries.append(dict(town=name, **_hours_result(rows, *bounds)))
            records.extend(dict(table='hourly_weather', town=name, **r) for r in rows)
    return _result(records, summaries=summaries, hunt_date=day, window=window,
                   semantics='Sunrise to noon compares readings at/after sunrise and before noon (first reading rounded up); Morning sunrise minus 30 min to noon; Afternoon 13:00 to sunset plus 30 min; All day sunrise minus 30 min to sunset plus 30 min. Planning windows, not legal hours. Whole overlapping hourly bins; partial rainfall sums are not complete totals. No objective best hunt without user preferences.')


def _schema(properties):
    return dict(type='object', properties=properties, required=list(properties), additionalProperties=False)


TOWN = dict(type='string', enum=['Marquette', 'Elk City'])
DAY = dict(type='string', description='Explicit local hunt date YYYY-MM-DD; ask if not supplied.')
TOOL_DEFINITIONS = [
    dict(type='function', function=dict(name=name, description=description, parameters=_schema(properties)))
    for name, description, properties in [
        ('get_data_freshness', 'Read latest successful live sync_runs and both towns sync_state. Always call before a weather answer; warn first if stale or unknown. Does not refresh data.', {}),
        ('get_town_comparison', 'Compare matching hunt windows for both Kansas towns, with hourly record IDs, coverage, null counts and source labels. Use Sunrise to noon when explicitly requested: readings at/after sunrise, before noon. Morning means the website sunrise-minus-30-minute window; do not substitute it. Cannot establish hunting success.', dict(hunt_date=DAY, window=dict(type='string', enum=list(COMPARISON_WINDOWS)))),
        ('get_hourly_weather', 'One town, explicit timezone-aware start/end, at most 24 hours per call. Use for hourly trends, custom windows and context; split longer periods. Returns all sources labeled obs/fcst, coverage and record IDs. No gusts or exact-stand data.', dict(town=TOWN, start=dict(type='string', description='ISO timestamp with UTC offset'), end=dict(type='string', description='Exclusive ISO timestamp with UTC offset'))),
        ('get_sun_and_moon', 'Stored sunrise/sunset, moonrise/moonset and phase for one town and explicit date, with day_id. Null events are unavailable. No inference about deer activity.', dict(town=TOWN, hunt_date=DAY)),
    ]
]
TOOL_FUNCTIONS = {function.__name__: function for function in
                  (get_data_freshness, get_town_comparison, get_hourly_weather, get_sun_and_moon)}


def run_tool(name, arguments):
    if name not in TOOL_FUNCTIONS or not isinstance(arguments, dict):
        return dict(error='Unsupported tool or invalid arguments.', row_count=0, records=[])
    try:
        return TOOL_FUNCTIONS[name](**arguments)
    except (ValueError, TypeError):
        return dict(error='Invalid arguments. Use the declared towns, dates, windows and timezone-aware intervals.', row_count=0, records=[])
    except Exception:
        return dict(error='Weather data is temporarily unavailable. Please try again later.', row_count=0, records=[])
