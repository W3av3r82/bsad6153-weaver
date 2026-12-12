"""Bounded, read-only tools. No model-written SQL or provider calls."""
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from zoneinfo import ZoneInfo

import psycopg

from read_model import connect_reader, DataUnavailable
from weather_model import TOWNS, PERIODS, FIELDS, hunt_window, hour_bins, summarize, compass, local_at

MAX_ROWS = 50
STALE_HOURS = 12
COMPARISON_WINDOWS = PERIODS + ('Sunrise to noon',)
CHAT_COMPARISON_WINDOWS = COMPARISON_WINDOWS + ('Near sunrise and sunset',)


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
    # User-confirmed reading coverage: at/before sunrise through noon inclusive.
    # The noon sample is an endpoint; its rainfall bin is outside the hunt.
    start = sunrise.astimezone(timezone.utc)
    first = start.replace(minute=0, second=0, microsecond=0)
    end = local_at(day, 12, astronomy['timezone'])+timedelta(hours=1)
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


def _reading_changes(rows):
    """Only compare actual retrieved endpoints; missing values remain unknown."""
    result = {}
    if len(rows) < 2:
        return result
    for field in ('temperature_f', 'wind_speed_mph'):
        first, last = rows[0].get(field), rows[-1].get(field)
        result[field] = dict(first_at=rows[0]['valid_at'], last_at=rows[-1]['valid_at'],
            first=first, last=last,
            change=None if first is None or last is None else round(float(last)-float(first), 3))
    return result


def get_data_freshness():
    with _reader() as conn:
        now = conn.execute('SELECT now() AS checked_at').fetchone()['checked_at']
        runs = conn.execute('''
            SELECT run_id,started_at,finished_at,status FROM public.sync_runs
            WHERE status = %s AND finished_at IS NOT NULL AND details->>'mode' = %s
            ORDER BY finished_at DESC,run_id DESC LIMIT %s
        ''', ('success', 'live', 1)).fetchall()
        towns = conn.execute('''
            SELECT l.location_id,l.name,s.run_id,s.last_successful_refresh_at,s.forecast_through,
                (SELECT min(d.local_date) FROM public.daily_conditions d WHERE d.location_id=l.location_id) AS first_day,
                (SELECT max(d.local_date) FROM public.daily_conditions d WHERE d.location_id=l.location_id) AS last_day,
                (SELECT min(w.valid_at) FROM public.hourly_weather w WHERE w.location_id=l.location_id) AS first_hour,
                (SELECT max(w.valid_at) FROM public.hourly_weather w WHERE w.location_id=l.location_id) AS last_hour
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


def get_rainfall_summary(town, end, hours):
    """Aggregate preceding hourly bins in SQL rather than returning raw weather rows."""
    name, instant = _town(town), _instant(end)
    if type(hours) is not int or not 1 <= hours <= 168:
        raise ValueError('Choose 1–168 preceding hourly bins.')
    # Match the evaluation's event-relative bins: floor(end-hours) through
    # floor(end-one hour). The bin containing the event itself is excluded.
    stop = instant.replace(minute=0, second=0, microsecond=0)
    start = stop-timedelta(hours=hours)
    with _reader() as conn:
        rows = conn.execute('''
            WITH expected AS (
                SELECT generate_series(%s::timestamptz,
                    %s::timestamptz-interval '1 hour',interval '1 hour') AS hour
            )
            SELECT l.location_id,count(*) AS expected_hours,
                count(w.weather_id) AS available_hours,
                count(*)-count(w.weather_id) AS missing_hours,
                count(*) FILTER (WHERE w.weather_id IS NOT NULL
                    AND w.precipitation_in IS NULL) AS missing_amounts,
                count(*) FILTER (WHERE w.source='obs') AS observed_hours,
                count(*) FILTER (WHERE w.source='fcst') AS forecast_hours,
                sum(w.precipitation_in) FILTER (WHERE w.source='obs') AS observed_inches,
                sum(w.precipitation_in) FILTER (WHERE w.source='fcst') AS predicted_inches,
                coalesce(array_agg(w.weather_id ORDER BY w.valid_at)
                    FILTER (WHERE w.weather_id IS NOT NULL),ARRAY[]::bigint[]) AS weather_ids
            FROM public.locations l CROSS JOIN expected e
            LEFT JOIN public.hourly_weather w ON w.location_id=l.location_id
                AND w.valid_at=e.hour
            WHERE l.name=%s GROUP BY l.location_id
        ''', (start, stop, name)).fetchall()
    for row in rows:
        row['table'] = 'hourly_weather'
        row['rain_complete'] = row['missing_hours'] == 0 and row['missing_amounts'] == 0
    return _result(rows, town=town, requested_end=instant, bin_start=start,
                   bin_end_exclusive=stop, requested_hours=hours,
                   semantics='Preceding hourly bins, excluding the bin containing end; event-relative bounds are approximated to the hour. Rainfall is not prorated. Null sums are unknown, not zero. Partial sums are not full-window totals. Keep observed_inches and predicted_inches separate; elapsed fcst records remain unverified predictions. weather_ids identify every contributing stored hourly record.')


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
    if window not in CHAT_COMPARISON_WINDOWS:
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
            if window == 'Near sunrise and sunset':
                events = {key: astronomy.get(key) for key in ('sunrise_at', 'sunset_at')}
                if any(value is None for value in events.values()):
                    summaries.append(dict(town=name, unavailable='Sunrise or sunset is unavailable.'))
                    continue
                instants = {key: value.astimezone(timezone.utc).replace(minute=0, second=0, microsecond=0)
                            for key, value in events.items()}
                rows = _hour_records(conn, name, min(instants.values()), max(instants.values())+timedelta(hours=1))
                rows = [r for r in rows if r['valid_at'] in instants.values()]
                # Enrich individual rows without inventing coverage across the intervening day.
                for row in rows:
                    row['wind_from'] = compass(row['wind_direction_deg'])
                    row['local_time'] = row['valid_at'].astimezone(ZoneInfo(astronomy['timezone']))
                summaries.append(dict(town=name, event_times=events, requested_reading_times=instants,
                    expected_hours=len(set(instants.values())), available_hours=len(rows),
                    missing_hours=len(set(instants.values()))-len(rows),
                    missing_fields={f: sum(r.get(f) is None for r in rows) for f in FIELDS},
                    reading_changes=_reading_changes(rows) if len(rows) == len(set(instants.values())) else {}))
                records.extend(dict(table='hourly_weather', town=name, **r) for r in rows)
                continue
            bounds = _comparison_bounds(day, window, astronomy)
            if bounds is None or len(hour_bins(*bounds)) > 24:
                summaries.append(dict(town=name, unavailable='Hunt boundaries are unavailable.'))
                continue
            rows = _hour_records(conn, name, *bounds)
            summary = dict(town=name, **_hours_result(rows, *bounds), reading_changes=_reading_changes(rows))
            if window == 'Sunrise to noon':
                noon = local_at(day, 12, astronomy['timezone'])
                hunt_rows = [r for r in rows if r['valid_at'] < noon]
                hunt_rain = summarize(hunt_rows, astronomy['sunrise_at'], noon)
                # Preserve range/coverage of all requested readings, but do not add
                # the noon-to-one rainfall bin to the hunt total.
                summary.update(available_rain_sum_in=hunt_rain['rain'], rain_complete=hunt_rain['rain_complete'],
                    max_available_hourly_rain_probability_pct=hunt_rain['probability'],
                    rain_bin_start=bounds[0], rain_bin_end_exclusive=noon,
                    sunrise_at=astronomy['sunrise_at'], noon_at=noon,
                    endpoint_available=any(r['valid_at'] == noon for r in rows))
                for row in rows:
                    row['noon_endpoint'] = row['valid_at'] == noon
            summaries.append(summary)
            records.extend(dict(table='hourly_weather', town=name, **r) for r in rows)
    return _result(records, summaries=summaries, hunt_date=day, window=window,
                   semantics='Sunrise to noon includes the hourly reading at/before sunrise through the noon reading inclusive. Noon is an endpoint sample; its noon-to-one rainfall bin is excluded from the hunt rain total. The first rainfall bin partly precedes sunrise and is not prorated. Near sunrise and sunset selects the hourly reading at/before each event, not exact-event measurements. Morning sunrise minus 30 min to noon; Afternoon 13:00 to sunset plus 30 min; All day sunrise minus 30 min to sunset plus 30 min. Planning windows, not legal hours. Partial rainfall sums are not complete totals. Use reading_changes for endpoint arithmetic, and report missing requested readings rather than substituting others. No objective best hunt without user preferences.')


def _schema(properties):
    return dict(type='object', properties=properties, required=list(properties), additionalProperties=False)


TOWN = dict(type='string', enum=['Marquette', 'Elk City'])
DAY = dict(type='string', description='Explicit local hunt date YYYY-MM-DD; ask if not supplied.')
TOOL_DEFINITIONS = [
    dict(type='function', function=dict(name=name, description=description, parameters=_schema(properties)))
    for name, description, properties in [
        ('get_data_freshness', 'Read latest successful live sync_runs and both towns sync_state. Always call before a weather answer; warn first if stale or unknown. Does not refresh data.', {}),
        ('get_town_comparison', 'Retrieve BOTH towns in one call. Use Sunrise to noon for morning comparisons/trends/coverage: includes hourly reading at/before sunrise and the noon reading. Hunt rain total excludes the noon-to-one bin. Use Near sunrise and sunset for event comparisons. Returns source IDs, null/coverage counts and code-computed reading_changes; use these for arithmetic. Morning is the website sunrise-minus-30-minute window. Cannot establish hunting success.', dict(hunt_date=DAY, window=dict(type='string', enum=list(CHAT_COMPARISON_WINDOWS)))),
        ('get_hourly_weather', 'One town, explicit timezone-aware start/end, at most 24 hours per call. Use for hourly trends, custom windows and context; split longer periods. Returns all sources labeled obs/fcst, coverage and record IDs. No gusts or exact-stand data.', dict(town=TOWN, start=dict(type='string', description='ISO timestamp with UTC offset'), end=dict(type='string', description='Exclusive ISO timestamp with UTC offset'))),
        ('get_rainfall_summary', 'Rainfall totals for one town over 1–168 hourly bins before an explicit end instant. Use for previous-72-hour rainfall; get each town sunrise first when hunt begins at sunrise, then call once per town. Returns SQL totals separated into observations and forecasts, missing-data counts and all contributing weather_ids. Does not return hourly trends.', dict(town=TOWN, end=dict(type='string', description='Event/start instant, ISO timestamp with UTC offset'), hours=dict(type='integer', minimum=1, maximum=168))),
        ('get_sun_and_moon', 'Stored sunrise/sunset, moonrise/moonset and phase for one town and explicit date, with day_id. Null events are unavailable. No inference about deer activity.', dict(town=TOWN, hunt_date=DAY)),
    ]
]
TOOL_FUNCTIONS = {function.__name__: function for function in
                  (get_data_freshness, get_town_comparison, get_hourly_weather, get_rainfall_summary, get_sun_and_moon)}


def run_tool(name, arguments):
    if name not in TOOL_FUNCTIONS or not isinstance(arguments, dict):
        return dict(error='Unsupported tool or invalid arguments.', row_count=0, records=[])
    try:
        return TOOL_FUNCTIONS[name](**arguments)
    except (ValueError, TypeError):
        return dict(error='Invalid arguments. Use the declared towns, dates, windows and timezone-aware intervals.', row_count=0, records=[])
    except Exception:
        return dict(error='Weather data is temporarily unavailable. Please try again later.', row_count=0, records=[])
