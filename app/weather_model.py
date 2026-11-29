"""Pure time-window and coverage calculations; no credentials or connections."""
from datetime import datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

UTC = timezone.utc
TOWNS = ('Marquette, KS, United States', 'Elk City, KS, United States')
PERIODS = ('Morning', 'Afternoon', 'All day')
FIELDS = ('temperature_f', 'wind_speed_mph', 'wind_direction_deg',
          'precipitation_in', 'precipitation_probability_pct')


def local_at(day, hour, zone):
    return datetime.combine(day, time(hour), ZoneInfo(zone)).astimezone(UTC)


def hunt_window(day, period, astronomy, zone):
    """Exact boundaries in UTC. Missing astronomy never becomes midnight."""
    sunrise, sunset = astronomy.get('sunrise_at'), astronomy.get('sunset_at')
    if period not in PERIODS:
        raise ValueError('Unknown hunt period')
    if period in ('Morning', 'All day') and sunrise is None:
        return None
    if period in ('Afternoon', 'All day') and sunset is None:
        return None
    start = (sunrise-timedelta(minutes=30) if period != 'Afternoon'
             else local_at(day, 13, zone))
    end = (local_at(day, 12, zone) if period == 'Morning'
           else sunset+timedelta(minutes=30))
    return (start.astimezone(UTC), end.astimezone(UTC)) if end > start else None


def hour_bins(start, end):
    """Whole bins overlapping [start,end); no invented interpolation."""
    cursor = start.astimezone(UTC).replace(minute=0, second=0, microsecond=0)
    end = end.astimezone(UTC)
    result = []
    while cursor < end:
        result.append(cursor)
        cursor += timedelta(hours=1)
    return result


def summarize(hours, start, end):
    expected = hour_bins(start, end)
    indexed = {r['valid_at'].astimezone(UTC): r for r in hours}
    rows = [indexed[t] for t in expected if t in indexed]
    missing = {f: sum(r.get(f) is None for r in rows) for f in FIELDS}
    values = {f: [float(r[f]) for r in rows if r.get(f) is not None] for f in FIELDS}
    result = dict(expected=len(expected), available=len(rows),
                  missing_hours=len(expected)-len(rows), missing=missing, rows=rows)
    for field in ('temperature_f', 'wind_speed_mph'):
        result[field] = ((min(values[field]), max(values[field])) if values[field] else None)
    result['rain'] = sum(values['precipitation_in']) if values['precipitation_in'] else None
    probs = values['precipitation_probability_pct']
    result['probability'] = max(probs) if probs else None
    result['rain_complete'] = not result['missing_hours'] and not missing['precipitation_in']
    result['sources'] = {s: sum(r['source'] == s for r in rows) for s in ('obs', 'fcst')}
    return result


def compass(degrees):
    if degrees is None:
        return 'Unavailable'
    points = ('N', 'NNE', 'NE', 'ENE', 'E', 'ESE', 'SE', 'SSE',
              'S', 'SSW', 'SW', 'WSW', 'W', 'WNW', 'NW', 'NNW')
    return points[int((float(degrees) % 360+11.25)//22.5) % 16]
