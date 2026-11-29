"""Kansas hunt weather. Local: streamlit run app/streamlit_app.py"""
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import streamlit as st
from read_model import DataUnavailable, load_board, load_catalog
from weather_model import FIELDS, PERIODS, TOWNS, compass, hunt_window, local_at, summarize

UTC = timezone.utc
STALE_HOURS = 12
st.set_page_config(page_title='Kansas Hunt Weather', page_icon='🌤', layout='wide')


def stamp(value, zone='America/Chicago'):
    return value.astimezone(ZoneInfo(zone)).strftime('%b %d, %Y %I:%M %p %Z') if value else 'Unavailable'


def banner(finished):
    if finished is None:
        st.warning('No successful live refresh is available. Freshness is unknown.')
        return
    age = (datetime.now(UTC)-finished).total_seconds()/3600
    text = f'Last successful live refresh: {stamp(finished)} · {age:.1f} hours old.'
    if age < 0:
        st.warning('Refresh timestamp is ahead of the current clock; freshness cannot be confirmed.')
    elif age > STALE_HOURS:
        st.warning('Forecast data may be stale. ' + text)
    else:
        st.success(text)


def range_text(value, unit):
    return f'{value[0]:.1f}–{value[1]:.1f} {unit}' if value else 'Unavailable'


def summary_card(label, hours, start, end, zone, rain_only=False):
    summary = summarize(hours, start, end)
    st.markdown(f'**{label}**')
    st.caption(f'{stamp(start, zone)} → {stamp(end, zone)}')
    st.caption(f"Hourly coverage: {summary['available']}/{summary['expected']} bins · "
               f"{summary['sources']['obs']} observations / {summary['sources']['fcst']} forecasts")
    if summary['missing_hours']:
        st.warning(f"{summary['missing_hours']} hourly bins unavailable. Summaries are partial.")
    fields = ('precipitation_in', 'precipitation_probability_pct') if rain_only else FIELDS
    absent = [f.replace('_', ' ') for f in fields if summary['missing'][f]]
    if absent:
        st.warning('Some measurements are missing: ' + ', '.join(absent) + '.')
    if summary['available'] == 0:
        st.info('No stored weather is available for this window.')
        return
    if not rain_only:
        st.write('Temperature low/high: ' + range_text(summary['temperature_f'], '°F'))
        st.write('Wind speed low/high: ' + range_text(summary['wind_speed_mph'], 'mph'))
    rain = summary['rain']
    rain_label = 'Rainfall total' if summary['rain_complete'] else 'Rainfall sum — available bins only'
    st.write(f'{rain_label}: ' + (f'{rain:.3f} in' if rain is not None else 'Unavailable'))
    prob = summary['probability']
    if label != 'Previous 72 hours':
        st.write('Maximum hourly rain chance (available values): ' +
                 (f'{prob:.0f}%' if prob is not None else 'Unavailable'))
    if summary['sources']['fcst']:
        st.caption('Forecast values are predictions. Saved forecasts for elapsed hours are not verified observations.')


def astronomy(day, zone):
    st.markdown('**Sun and Moon · hunt date**')
    for field, label in (('sunrise_at', 'Sunrise'), ('sunset_at', 'Sunset'),
                         ('moonrise_at', 'Moonrise'), ('moonset_at', 'Moonset')):
        st.write(f'{label}: {stamp(day.get(field), zone)}')
    phase = day.get('moon_phase')
    st.write('Moon phase (cycle fraction): ' + (f'{float(phase):.2f}' if phase is not None else 'Unavailable'))
    st.caption('Cycle: 0 new, 0.25 first quarter, 0.5 full, 0.75 last quarter; not illumination. '
               'An unavailable moon time can mean no event on that local day; it is not midnight. '
               'Lunar information does not establish deer movement or success odds.')


def town_context(place, board, hunt_date, period):
    ident = place['location_id']
    day = next((d for d in board['days'] if d['location_id'] == ident), {})
    hours = [r for r in board['hours'] if r['location_id'] == ident]
    zone = place['timezone']
    refreshed = place['last_successful_refresh_at']
    st.caption('Town refresh: ' + stamp(refreshed, zone))
    if not refreshed or (datetime.now(UTC)-refreshed).total_seconds() > STALE_HOURS*3600:
        st.warning('This town’s forecast freshness is unknown or older than 12 hours.')
    window = hunt_window(hunt_date, period, day, zone)
    if window is None:
        st.warning('The astronomy needed to calculate this hunt window is unavailable.')
    return day, hours, zone, window


def hourly_table(hours, window, zone):
    summary = summarize(hours, *window)
    if not summary['rows']:
        st.info('No hourly weather is available for the chosen town and window.')
        return
    st.caption(f"Coverage: {summary['available']}/{summary['expected']} hourly bins. "
               'Full bins may extend beyond the exact selected boundaries.')
    rows = []
    for row in summary['rows']:
        direction = row['wind_direction_deg']
        rows.append({
            'Hour starting (local)': stamp(row['valid_at'], zone),
            'Source': 'Observation' if row['source'] == 'obs' else 'Forecast',
            'Temperature °F': float(row['temperature_f']) if row['temperature_f'] is not None else None,
            'Wind mph': float(row['wind_speed_mph']) if row['wind_speed_mph'] is not None else None,
            'Wind FROM': compass(direction),
            'Wind FROM degrees': float(direction) if direction is not None else None,
            'Rain in': float(row['precipitation_in']) if row['precipitation_in'] is not None else None,
            'Rain chance %': float(row['precipitation_probability_pct']) if row['precipitation_probability_pct'] is not None else None,
        })
    st.dataframe(rows, hide_index=True, width='stretch')


def main():
    st.title('Kansas Hunt Weather')
    st.caption('Marquette & Elk City · Compare the conditions. Make your own hunting decision.')
    try:
        catalog = load_catalog()
    except DataUnavailable as error:
        st.warning(str(error))
        return
    freshness_slot = st.empty()
    with freshness_slot.container():
        banner(catalog['finished_at'])
    if not catalog['first_day'] or not catalog['last_day']:
        st.info('No dated weather records are available yet.')
        return
    today = datetime.now(ZoneInfo('America/Chicago')).date()
    initial = min(max(today, catalog['first_day']), catalog['last_day'])
    controls = st.columns(3)
    with controls[0]:
        hunt_date = st.date_input('Hunt date', value=initial,
                                  min_value=catalog['first_day'], max_value=catalog['last_day'])
    with controls[1]:
        period = st.selectbox('Hunt window', PERIODS)
    with controls[2]:
        view = st.selectbox('View', ('Town comparison', 'Hourly detail'))
    st.caption('Morning: sunrise −30 min to noon · Afternoon: 1 p.m. to sunset +30 min · '
               'All day: sunrise −30 min to sunset +30 min. These are planning windows, not legal hunting hours.')
    names = TOWNS
    if view == 'Hourly detail':
        names = (st.selectbox('Town', TOWNS, format_func=lambda x: x.split(',')[0]),)
    try:
        board = load_board(hunt_date, names)
    except DataUnavailable as error:
        st.warning(str(error))
        return
    # Weather and this timestamp were read in one repeatable-read transaction.
    if board['finished_at'] != catalog['finished_at']:
        with freshness_slot.container():
            banner(board['finished_at'])
    if not board['places']:
        st.info('No matching towns are available.')
        return
    missing_towns = set(names)-{p['name'] for p in board['places']}
    if missing_towns:
        st.warning('Some selected towns are unavailable: ' + ', '.join(sorted(missing_towns)))
    if view == 'Town comparison':
        columns = st.columns(len(board['places']))
        for column, place in zip(columns, board['places']):
            with column:
                st.subheader(place['name'].split(',')[0])
                day, hours, zone, window = town_context(place, board, hunt_date, period)
                if window:
                    start, end = window
                    summary_card('Hunt window', hours, start, end, zone)
                    summary_card('One-hour buffer on both sides', hours,
                                 start-timedelta(hours=1), end+timedelta(hours=1), zone,
                                 rain_only=period != 'All day')
                    summary_card('Previous 72 hours', hours, start-timedelta(hours=72), start, zone)
                tomorrow = hunt_date+timedelta(days=1)
                summary_card('Day after hunt', hours, local_at(tomorrow, 0, zone),
                             local_at(tomorrow+timedelta(days=1), 0, zone), zone)
                astronomy(day, zone)
    else:
        place = board['places'][0]
        day, hours, zone, window = town_context(place, board, hunt_date, period)
        if window:
            extended = (window[0]-timedelta(hours=1), window[1]+timedelta(hours=1))
            st.caption('Hourly detail includes the full hunt plus the one-hour buffer on both sides.')
            hourly_table(hours, extended, zone)
        astronomy(day, zone)
    st.info('Hourly resolution: summaries include whole hourly bins overlapping the selected interval '
            '[start, end). Boundary bins can include time outside the exact window; rain is not prorated. '
            'Adjacent summaries can share a boundary bin and must not be added together. '
            'Low/high values use available measurements; check coverage before comparing towns. '
            'Maximum hourly rain chance is not a whole-window probability. Gusts, detailed sky conditions, '
            'and exact-stand effects are not stored.')


main()
with st.expander('About this student project', expanded=False):
    st.write('A Newman University BSAD 6153 project using town-level weather and astronomy. '
             'Forecast refreshes are scheduled approximately every 12 hours; delays and failures can '
             'leave older data indefinitely. A 12-hour warning is a target, not a freshness guarantee. '
             'Read results are cached for five minutes. Reload the page to recalculate age; an idle page '
             'does not refresh itself. Forecasts do not guarantee safety or hunting success.')
    st.markdown('[Weather Data Provided by Visual Crossing](https://www.visualcrossing.com/)')
    st.caption('On Render’s free tier the site sleeps when idle; the first visit can take about a minute to wake up.')
