"""Kansas hunt weather. Local: streamlit run app/streamlit_app.py"""
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from html import escape
import math
import base64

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


def wind_tile(summary, zone):
    """Compass arrow and trail show downwind travel; text retains FROM bearings."""
    rows = summary['rows']
    bearings = [(row['valid_at'], float(row['wind_direction_deg']) % 360)
                for row in rows if row['wind_direction_deg'] is not None]
    if not bearings:
        st.metric('Wind speed · low–high', range_text(summary['wind_speed_mph'], 'mph'))
        st.caption('Wind direction unavailable')
        return
    def point(degrees, radius):
        angle = math.radians(degrees)
        return 60+radius*math.sin(angle), 60-radius*math.cos(angle)
    parts = ['<circle cx="60" cy="60" r="37" fill="none" stroke="#9dac9277"/>']
    for degrees, label in ((0, 'N'), (90, 'E'), (180, 'S'), (270, 'W')):
        x, y = point(degrees, 49)
        parts.append(f'<text x="{x:.2f}" y="{y+4:.2f}" text-anchor="middle" fill="#b7c5ad" font-size="11">{label}</text>')
    for i, (when, degrees) in enumerate(bearings):
        opacity = .18 + .82*(i+1)/len(bearings)
        x, y = point(degrees+180, 32)
        parts.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="2" fill="#c7dc9e" opacity="{opacity:.2f}"/>')
        if i and when-bearings[i-1][0] == timedelta(hours=1):
            previous = bearings[i-1][1]
            change = (degrees-previous+180) % 360-180
            points = [point(previous+change*j/20+180, 32) for j in range(21)]
            path = ' '.join(f'{x:.2f},{y:.2f}' for x, y in points)
            parts.append(f'<polyline points="{path}" fill="none" stroke="#c7dc9e" stroke-width="6" stroke-linecap="round" opacity="{opacity:.2f}"/>')
    first_time, first = bearings[0]
    last_time, last = bearings[-1]
    x, y = point(last+180, 30)
    parts.append(f'<path d="M60 60 L{x:.2f} {y:.2f}" stroke="#eef4df" stroke-width="3"/>')
    tip = point(last+180, 34)
    left = point(last+180-12, 23)
    right = point(last+180+12, 23)
    triangle = ' '.join(f'{x:.2f},{y:.2f}' for x, y in (tip, left, right))
    parts.append(f'<polygon points="{triangle}" fill="#eef4df"/><circle cx="60" cy="60" r="3" fill="#eef4df"/>')
    svg = '<svg xmlns="http://www.w3.org/2000/svg" width="120" height="120" viewBox="0 0 120 120">'+''.join(parts)+'</svg>'
    encoded = base64.b64encode(svg.encode()).decode('ascii')
    caption = f'FROM {compass(first)} → {compass(last)}'
    timing = (f'{first_time.astimezone(ZoneInfo(zone)):%I:%M %p} → '
              f'{last_time.astimezone(ZoneInfo(zone)):%I:%M %p %Z}')
    st.html('<section style="border:1px solid #8ca57a40;border-radius:12px;padding:14px;background:rgba(109,139,98,.12)">'
            '<div>Wind speed · low–high</div>'
            f'<strong style="font-size:clamp(1.1rem,1.7vw,1.7rem)">{range_text(summary["wind_speed_mph"], "mph")}</strong>'
            '<div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap">'
            f'<img src="data:image/svg+xml;base64,{encoded}" width="120" height="120" alt="Wind blows toward {compass(last+180)} at the last available hour">'
            f'<div style="font-size:12px"><strong>{caption}</strong><br>{timing}<br>Arrow: blowing TO {compass(last+180)}<br>Trail: hourly wind travel directions</div></div></section>')
    st.caption('Arrow and trail point where wind blows; FROM labels its origin. Changes between hours are not measured.')
    if summary['missing_hours'] or len(bearings) < len(rows):
        st.caption('Direction trail is partial; missing hours are not connected.')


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
        temperature, wind = st.columns(2)
        temperature.metric('Temperature · low–high', range_text(summary['temperature_f'], '°F'))
        with wind:
            wind_tile(summary, zone)
    rain = summary['rain']
    rain_label = 'Rainfall total' if summary['rain_complete'] else 'Rainfall sum — available bins only'
    rain_column, chance_column = st.columns(2)
    rain_column.metric(rain_label, f'{rain:.3f} in' if rain is not None else 'Unavailable')
    prob = summary['probability']
    if label != 'Previous 72 hours':
        chance_column.metric('Max hourly rain chance', f'{prob:.0f}%' if prob is not None else 'Unavailable',
                             help='Maximum of the available hourly values, not the chance for the whole window.')
    if summary['sources']['fcst']:
        st.caption('Forecast values are predictions. Saved forecasts for elapsed hours are not verified observations.')


def moon_icon(phase):
    """Draw the stored cycle fraction; unknown phases never look like new moons."""
    try:
        value = float(phase)
    except (TypeError, ValueError):
        value = float('nan')
    if not math.isfinite(value) or not 0 <= value <= 1:
        return '<span style="font-size:48px" aria-label="Moon phase unavailable">?</span>', 'Phase unavailable'
    value %= 1
    waxing = value <= .5
    side = 1 if waxing else -1
    ys = [-30 + i * .5 for i in range(121)]
    edge = [(side * math.sqrt(max(0, 900-y*y)), y) for y in ys]
    terminator = [(side * math.cos(2*math.pi*value) * math.sqrt(max(0, 900-y*y)), y)
                  for y in reversed(ys)]
    points = ' '.join(f'{x+34:.2f},{y+34:.2f}' for x, y in edge + terminator)
    label = ('New moon' if value < .015 or value > .985 else
             'Full moon' if abs(value-.5) < .015 else
             'First quarter' if abs(value-.25) < .015 else
             'Last quarter' if abs(value-.75) < .015 else
             'Waxing crescent' if value < .25 else 'Waxing gibbous' if value < .5 else
             'Waning gibbous' if value < .75 else 'Waning crescent')
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="68" height="68" viewBox="0 0 68 68" role="img" aria-label="{label}">'
           '<circle cx="34" cy="34" r="30" fill="#29313c" stroke="#9ca9b9"/>'
           f'<polygon points="{points}" fill="#f2ecd7"/></svg>')
    return svg, label


def astronomy(day, zone):
    st.markdown('**Sun and Moon · hunt date**')
    moon, phase_label = moon_icon(day.get('moon_phase'))
    sun = ('<svg xmlns="http://www.w3.org/2000/svg" width="68" height="68" viewBox="0 0 68 68" role="img" aria-label="Sun">'
           '<circle cx="34" cy="34" r="18" fill="#efbe57"/>' + ''.join(
               f'<path d="M {34+24*math.cos(a):.1f} {34+24*math.sin(a):.1f} '
               f'L {34+31*math.cos(a):.1f} {34+31*math.sin(a):.1f}" '
               'stroke="#efbe57" stroke-width="3" stroke-linecap="round"/>'
               for a in [i*math.pi/4 for i in range(8)]) + '</svg>')
    for column, title, icon, subtitle, rise, setting in zip(
            st.columns(2), ('Sun', 'Moon'), (sun, moon), ('', phase_label),
            ('sunrise_at', 'moonrise_at'), ('sunset_at', 'moonset_at')):
        def event(field, arrow, label):
            value = day.get(field)
            local = value.astimezone(ZoneInfo(zone)) if value else None
            time = local.strftime('%I:%M:%S %p %Z') if local else 'Unavailable'
            date = local.strftime('%b %d, %Y') if local else 'No stored time'
            return (f'<div style="flex:1;min-width:0"><div style="font-size:26px">{arrow}</div>'
                    f'<div style="font-size:12px;opacity:.8">{label}</div>'
                    f'<div style="font-weight:600;font-size:14px">{escape(time)}</div>'
                    f'<div style="font-size:12px;opacity:.7">{escape(date)}</div></div>')
        if icon.startswith('<svg'):
            encoded = base64.b64encode(icon.encode('utf-8')).decode('ascii')
            icon = f'<img src="data:image/svg+xml;base64,{encoded}" width="68" height="68" alt="{title}: {subtitle or title}">'
        with column:
            st.html(f'<section style="text-align:center;border:1px solid #7c897755;'
                    f'border-radius:14px;padding:14px 6px" aria-label="{title} rise and set">'
                    f'<strong>{title}</strong><div>{icon}</div>'
                    f'<div style="font-size:12px;min-height:20px">{subtitle}</div>'
                    '<div style="display:flex;gap:6px">' + event(rise, '↑', 'Rise') +
                    event(setting, '↓', 'Set') + '</div></section>')
    st.caption('Moon image shows the stored phase for the selected hunt date, not live sky conditions. '
               'Unavailable means no stored event time; it is not midnight. '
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
    sources = summary['sources']
    mixed = bool(sources['obs'] and sources['fcst'])
    if mixed:
        st.caption('Mixed observations and forecasts · Each tile identifies its source.')
    elif sources['fcst']:
        st.caption('Forecast hours · Predictions, including any elapsed hours; not verified observations.')
    else:
        st.caption('Observed hours')
    st.caption('Wind arrows point where the wind blows. FROM names the direction it comes from. Scroll sideways for more hours.')
    def number(value, decimals, unit):
        return f'{float(value):.{decimals}f}{unit}' if value is not None else 'Unavailable'
    tiles = []
    for row in summary['rows']:
        local = row['valid_at'].astimezone(ZoneInfo(zone))
        direction = row['wind_direction_deg']
        if direction is None:
            arrow, origin = '—', 'Unavailable'
        else:
            degrees = float(direction) % 360
            arrow = f'<span style="display:inline-block;transform:rotate({(degrees+180)%360:.1f}deg)">↑</span>'
            origin = escape(compass(direction))
        source = ('Observation' if row['source'] == 'obs' else 'Forecast') if mixed else ''
        tiles.append(
            '<article style="flex:0 0 178px;border:1px solid #8ca57a55;border-radius:14px;'
            'padding:16px 12px;text-align:center;background:rgba(109,139,98,.10)">'
            f'<div style="font-size:12px;opacity:.7">{local:%b %d, %Y}</div>'
            f'<strong style="font-size:19px">{local:%I:%M %p}</strong>'
            f'<div style="font-size:11px;opacity:.7">{local:%Z}</div>'
            f'<div style="font-size:12px">{source}</div>'
            f'<div style="font-size:26px;font-weight:600;margin:16px 0">{number(row["temperature_f"], 1, "°F")}</div>'
            f'<div style="font-size:36px;line-height:1.3" aria-label="Wind blows toward the arrow">{arrow}</div>'
            f'<div>FROM <strong>{origin}</strong></div>'
            f'<div style="margin-bottom:16px">{number(row["wind_speed_mph"], 1, " mph")}</div>'
            f'<div style="font-size:12px;opacity:.7">Rain</div><strong>{number(row["precipitation_in"], 3, " in")}</strong>'
            f'<div style="font-size:12px;opacity:.7;margin-top:10px">Rain chance</div>'
            f'<strong>{number(row["precipitation_probability_pct"], 0, "%")}</strong></article>')
    st.html('<div role="region" aria-label="Hourly weather, scroll horizontally" tabindex="0" '
            'style="display:flex;gap:12px;overflow-x:auto;padding:4px 2px 16px">' + ''.join(tiles) + '</div>')



def main():
    st.subheader('Dashboard')
    st.caption('Compare town weather and explore hourly details.')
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
    if hunt_date < today:
        st.info('Viewing a past hunt date. The refresh banner reports when live forecasts were last retrieved, '
                'not the age or accuracy of this selected day’s records. Check the source labels: '
                'observations and saved forecasts are different; forecasts remain predictions after their date passes.')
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
        st.subheader(f"{hunt_date:%b %d, %Y} · {period} comparison")
        st.caption('Compare the hunt-window numbers first. Open weather context below each town for more detail.')
        columns = st.columns(len(board['places']))
        for column, place in zip(columns, board['places']):
            with column, st.container(border=True):
                st.subheader(place['name'].split(',')[0])
                day, hours, zone, window = town_context(place, board, hunt_date, period)
                if window:
                    start, end = window
                    summary_card('Hunt window', hours, start, end, zone)
                with st.expander('Weather context · buffer, previous 72 hours & next day'):
                    if window:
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
            st.subheader(place['name'].split(',')[0] + ' · Hourly weather')
            st.caption('Hourly detail includes the full hunt plus the one-hour buffer on both sides.')
            hourly_table(hours, extended, zone)
        astronomy(day, zone)
    st.info('Hourly resolution: summaries include whole hourly bins overlapping the selected interval '
            '[start, end). Boundary bins can include time outside the exact window; rain is not prorated. '
            'Adjacent summaries can share a boundary bin and must not be added together. '
            'Low/high values use available measurements; check coverage before comparing towns. '
            'Maximum hourly rain chance is not a whole-window probability. Gusts, detailed sky conditions, '
            'and exact-stand effects are not stored.')


st.html('''<style>
    .block-container {max-width: 1500px; padding-top: 2rem;}
    [data-testid="stMetric"] {background: rgba(109, 139, 98, .12);
        border: 1px solid rgba(140, 165, 122, .25); border-radius: 12px; padding: 14px;}
    [data-testid="stMetricValue"] {font-size: clamp(1.1rem, 1.7vw, 1.7rem);}
    </style>''')
st.title('Kansas Hunt Weather')
st.caption('Marquette & Elk City · Compare the conditions. Make your own hunting decision.')
from chat_ui import render_chat
from agent_ui import render_agent

dashboard_tab, chatbot_tab, agent_tab = st.tabs(
    ['Dashboard', 'Chatbot', 'Agent'], key='tool_navigation', on_change='rerun')
with dashboard_tab:
    main()
with chatbot_tab:
    render_chat()
with agent_tab:
    render_agent()
with st.expander('About this student project', expanded=False):
    st.write('A Newman University BSAD 6153 project using town-level weather and astronomy. '
             'Freshness is checked hourly; forecasts are requested after 10 hours. Delays and failures can '
             'leave older data indefinitely. A 12-hour warning is a target, not a freshness guarantee. '
             'Read results are cached for five minutes. Reload the page to recalculate age; an idle page '
             'does not refresh itself. Forecasts do not guarantee safety or hunting success.')
    st.markdown('[Weather Data Provided by Visual Crossing](https://www.visualcrossing.com/)')
    st.caption('On Render’s free tier the site sleeps when idle; the first visit can take about a minute to wake up.')
