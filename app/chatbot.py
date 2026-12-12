"""Shared bounded Groq conversation function for the app and evaluation runner."""
import json
import os
import re
from copy import deepcopy
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from time import monotonic, sleep

from openai import OpenAI, RateLimitError, AuthenticationError, APIStatusError, APIConnectionError

from chat_rules import SYSTEM_PROMPT
from chat_tools import TOOL_DEFINITIONS, run_tool
from weather_model import compass

MODEL = 'openai/gpt-oss-120b'
MAX_TOKENS = 1200
MAX_QUESTION_CHARS = 1000
MAX_SESSION_QUESTIONS = 20  # 20 user/assistant pairs; new browser sessions have separate counters.
MAX_STEPS = 8
MAX_TOOL_CALLS = 8  # includes mandatory freshness check
MAX_CONTEXT_CHARS = 24000
FREE_WINDOW_TOKENS = 7600  # headroom under the observed 8,000/minute account limit
CACHE_SECONDS = 300
MAX_CACHED_LOOKUPS = 32


def tool_context(result):
    """Compact values and express timestamp instants locally; keep raw trace intact."""
    def localize(value):
        if isinstance(value, dict):
            return {k:localize(v) for k,v in value.items()}
        if isinstance(value, (list, tuple)):
            return [localize(v) for v in value]
        if isinstance(value, str) and re.match(r'^\d{4}-\d{2}-\d{2}T', value):
            try:
                instant = datetime.fromisoformat(value)
                if instant.utcoffset() is not None:
                    return instant.astimezone(ZoneInfo('America/Chicago')).isoformat()
            except ValueError:
                pass
        return value
    compact = localize(result)
    records = compact.get('records', [])
    if len(records) >= 4:
        columns = list(dict.fromkeys(key for row in records for key in row))
        compact['record_columns'] = columns
        compact['records'] = [[row.get(key) for key in columns] for row in records]
    return json.dumps(compact, separators=(',', ':'), ensure_ascii=False)


def pace_requests(messages, recent, wait=sleep, clock=monotonic):
    # Conservative character estimate, not billed token accounting. Provider usage
    # remains authoritative. Separate app processes/account activity may still hit 429.
    estimate = (len(json.dumps(messages))+len(json.dumps(TOOL_DEFINITIONS)))//3+MAX_TOKENS
    if estimate > FREE_WINDOW_TOKENS:
        return False
    while True:
        now = clock()
        recent[:] = [(at, tokens) for at, tokens in recent if now-at < 65]
        if sum(tokens for _, tokens in recent)+estimate <= FREE_WINDOW_TOKENS:
            return True
        wait(min(60, max(0.1, 65-(now-recent[0][0]))))


def missing_requested_towns(question, trace):
    """Check lookup coverage, not whether an answer's prose is factually correct."""
    both = re.search(r'\b(?:both|each|two)\s+(?:towns?|locations?)\b', question, re.I)
    weather = [item for item in trace if item['tool'] in
               ('get_hourly_weather', 'get_rainfall_summary', 'get_town_comparison')]
    if not both or not weather:
        return []  # Unsupported requests/clarifications need no weather lookup.
    checked = set()
    for item in weather:
        if item['tool'] == 'get_town_comparison':
            checked.update(('Marquette', 'Elk City'))  # Includes explicit unavailable-town results.
        elif item['arguments'].get('town'):
            checked.add(item['arguments']['town'])
    return [town for town in ('Marquette', 'Elk City') if town not in checked]


def coverage_error(name, arguments, fresh):
    """Reject lookups outside actual stored table bounds, before querying weather."""
    if not isinstance(arguments, dict) or name == 'get_data_freshness':
        return None
    places = [r for r in fresh.get('records', []) if r.get('table') == 'sync_state'
              and (not arguments.get('town') or r.get('name', '').split(',')[0] == arguments['town'])]
    try:
        if name in ('get_sun_and_moon', 'get_town_comparison'):
            requested = datetime.fromisoformat(arguments['hunt_date']).date()
            bounds = [(r.get('first_day'), r.get('last_day')) for r in places]
            outside = lambda a,b: not (datetime.fromisoformat(a).date() <= requested <= datetime.fromisoformat(b).date())
        elif name in ('get_hourly_weather', 'get_rainfall_summary'):
            end = datetime.fromisoformat(arguments['end'])
            start = (datetime.fromisoformat(arguments['start']) if name == 'get_hourly_weather'
                     else end.replace(minute=0, second=0, microsecond=0)-timedelta(hours=arguments['hours']))
            bounds = [(r.get('first_hour'), r.get('last_hour')) for r in places]
            outside = lambda a,b: end <= datetime.fromisoformat(a) or start >= datetime.fromisoformat(b)+timedelta(hours=1)
        else:
            return None
        known = [(a,b) for a,b in bounds if a and b]
        if known and len(known) == len(bounds) and all(outside(a,b) for a,b in known):
            ranges = '; '.join(f'{a} through {b}' for a,b in known)
            return "I can't retrieve that date or interval because it is outside the stored data coverage ("+ranges+"). Please specify a date and year within that coverage."
    except (ValueError, TypeError, KeyError, OverflowError):
        pass  # Existing tool validation handles malformed arguments.
    return None


def event_wind_request(question):
    """Recognize a narrow factual event-wind request with an explicit date."""
    if not re.search(r'\bwind\s*speed\b|\bwind\b', question, re.I):
        return None
    if re.search(r'\b(temperature|rain|precipitation|moon|deer|guarantee|safe|why|better)\b', question, re.I):
        return None
    events = set(re.findall(r'\b(sunrise|sunset)\b', question.lower()))
    towns = [t for t in ('Marquette','Elk City') if t.lower() in question.lower()]
    if len(events) != 1 or len(towns) != 1:
        return None
    dates = re.findall(r'\b\d{4}-\d{2}-\d{2}\b', question)
    named = re.findall(r'\b(Jan\w*|Feb\w*|Mar\w*|Apr\w*|May|Jun\w*|Jul\w*|Aug\w*|Sep\w*|Oct\w*|Nov\w*|Dec\w*)\.?\s+(\d{1,2})(?:st|nd|rd|th)?[,]?\s+(\d{4})\b', question, re.I)
    try:
        for month,day,year in named:
            dates.append(datetime.strptime(f'{month[:3]} {day} {year}', '%b %d %Y').date().isoformat())
        if len(dates) != 1:
            return None
        day = datetime.fromisoformat(dates[0]).date().isoformat()
    except ValueError:
        return None
    return day, towns[0], next(iter(events))


def render_event_wind(request, result):
    day,town,event = request
    summary = next((s for s in result.get('summaries', []) if s.get('town','').split(',')[0] == town), {})
    event_at = summary.get('event_times', {}).get(event+'_at')
    sample_at = summary.get('requested_reading_times', {}).get(event+'_at')
    if not event_at or not sample_at:
        return f"I can't retrieve the stored {event} time for {town} on {day}. Choose another date or ask for an hourly weather window."
    instant = datetime.fromisoformat(event_at)
    sample = datetime.fromisoformat(sample_at)
    zone = ZoneInfo('America/Chicago')
    if (instant.astimezone(zone).date().isoformat() != day or
            sample != instant.replace(minute=0, second=0, microsecond=0)):
        return "I can't verify the returned event date against your requested date. Please retry the lookup."
    row = next((r for r in result.get('records', []) if r.get('town','').split(',')[0] == town
                and r.get('valid_at') and datetime.fromisoformat(r['valid_at']) == sample), None)
    event_time = instant.astimezone(zone).strftime('%I:%M:%S %p %Z')
    if row is None or row.get('wind_speed_mph') is None or row.get('wind_direction_deg') is None:
        return f"{town}, {day}: {event} is {event_time}. I can't supply both wind speed and direction because the matching hourly reading is missing or incomplete. Ask for another hour or date."
    sample_time = sample.astimezone(zone).strftime('%I:%M %p %Z')
    source = {'fcst':'Forecast','obs':'Observation'}.get(row.get('source'),'Stored reading (source unknown)')
    return (f'{town}, {day}: {event} is {event_time}.\n\n'
            f"{source} at {sample_time}: wind {float(row['wind_speed_mph']):g} mph FROM "
            f"{compass(row['wind_direction_deg'])} ({float(row['wind_direction_deg']):g}°).\n\n"
            f'This is the hourly reading at or before {event}, not an exact-event measurement.')


def render_wind_trend(question, trace):
    """Brief factual wind trends from checked readings, without model arithmetic."""
    request = question.split('\n\nEvaluation scenario:', 1)[0]
    if not (re.search(r'\bhow\b.*\bwind\b', request, re.I) and re.search(r'\b(change|trend|shift)\w*\b', request, re.I)):
        return None
    if re.search(r'\b(hourly|every|detailed|temperature|rain)\b', request, re.I):
        return None
    if missing_requested_towns(question, trace):
        return None
    comparisons = [t for t in trace if t['tool'] == 'get_town_comparison'
                   and t['arguments'].get('window') == 'Sunrise to noon' and not t['result'].get('error')]
    if not comparisons:
        return None
    result = comparisons[-1]['result']
    lines = ['Stored wind readings; hourly detail is in Sources and Trace.']
    for summary in result.get('summaries', []):
        town = summary['town']
        rows = sorted([r for r in result['records'] if r.get('town') == town and 'weather_id' in r],
                      key=lambda r:r['valid_at'])
        if not rows:
            lines.append(town.split(',')[0]+': no stored wind readings for this window.')
            continue
        first, last = rows[0], rows[-1]
        zone = ZoneInfo('America/Chicago')
        a, b = (datetime.fromisoformat(r['valid_at']).astimezone(zone) for r in (first,last))
        period = f"{a:%b %d}, {a:%I:%M %p}–{b:%I:%M %p %Z}"
        speed_a, speed_b = first.get('wind_speed_mph'), last.get('wind_speed_mph')
        speed = ('endpoint wind speeds unavailable' if speed_a is None or speed_b is None
                 else f'{float(speed_a):g} → {float(speed_b):g} mph')
        available = [float(r['wind_speed_mph']) for r in rows if r.get('wind_speed_mph') is not None]
        if available:
            speed += f' (peak {max(available):g})'
        bearing_a, bearing_b = first.get('wind_direction_deg'), last.get('wind_direction_deg')
        direction = ('direction endpoints unavailable' if bearing_a is None or bearing_b is None else
                     f'FROM {compass(bearing_a)} ({float(bearing_a):g}°) → {compass(bearing_b)} ({float(bearing_b):g}°)')
        steps = summary.get('wind_rotation_steps', [])
        complete = (len(rows)>1 and len(steps)==len(rows)-1 and
                    all(s.get('shortest_change_deg') is not None for s in steps) and
                    all(datetime.fromisoformat(y['valid_at'])-datetime.fromisoformat(x['valid_at']) == timedelta(hours=1)
                        for x,y in zip(rows,rows[1:])))
        if complete:
            change = sum(s['shortest_change_deg'] for s in steps)
            direction += (f'; net {abs(change):g}° '+('counterclockwise' if change<0 else 'clockwise')
                          if change else '; no net direction change')
            if any(s['shortest_change_deg']>0 for s in steps) and any(s['shortest_change_deg']<0 for s in steps):
                direction += ' with brief reversals'
        else:
            direction += '; full direction trend unavailable'
        sources = {r['source'] for r in rows}
        source = 'Forecast' if sources=={'fcst'} else 'Observed' if sources=={'obs'} else 'Mixed observed/forecast'
        coverage = '' if summary.get('available_hours')==summary.get('expected_hours') else f" Incomplete coverage: {summary.get('available_hours')}/{summary.get('expected_hours')}."
        lines.append(f"{town.split(',')[0]} ({period}): {source} wind {speed}; {direction}.{coverage}")
    lines.append('First sample is at/before sunrise; noon is included. Town winds, not gusts or stand conditions.')
    return '\n\n'.join(lines)



def ask(question, *, client=None, data_cache=None):
    """One self-contained question. No conversation history, credentials or owner SQL sent."""
    started = monotonic()
    trace, usage = [], []
    status, fresh = 'ok', None
    recent = []
    coverage_retry = False
    answer_basis = 'model'
    model_requested = False

    def finish(text):
        # Sources and warning are generated from executed tools, never trusted to model text.
        sources = []
        for item in trace:
            ids = [{k: r[k] for k in ('table', 'run_id', 'location_id', 'day_id', 'weather_id', 'weather_ids') if k in r}
                   for r in item['result'].get('records', [])]
            sources.append(f"{item['tool']}({json.dumps(item['arguments'], sort_keys=True)}) — "
                           f"{item['result'].get('row_count', 0)} records; IDs: {json.dumps(ids)}"
                           + ('; failed' if item['result'].get('error') else ''))
        # If the model still labels a known-fresh status as a warning, use a neutral
        # heading. Restrict this to freshness language; preserve other warnings.
        if fresh and not fresh.get('error') and fresh.get('stale') is False and fresh.get('freshness_unknown') is False:
            text = re.sub(r'(?im)^Warning:\s*(?=(?:the\s+)?(?:weather data freshness|data freshness|forecast data freshness|stored data is (?:current|fresh)|forecast data is (?:current|fresh)))',
                          'Freshness: ', text)
        # Normalize rotation wording only when every returned step supports the
        # same counterclockwise direction. Mixed/unknown trends remain untouched.
        rotation_steps = []
        for item in trace:
            result = item['result']
            rotation_steps.extend(result.get('wind_rotation_steps', []))
            for summary in result.get('summaries', []):
                rotation_steps.extend(summary.get('wind_rotation_steps', []))
        if rotation_steps and all(step['direction'] == 'counterclockwise' for step in rotation_steps):
            text = re.sub(r'(?i)(?<![a-z‑–-])clockwise(?:[-‑–]counter)?\b', 'counterclockwise', text)
        warning = ''
        if trace and (fresh is None or fresh.get('error') or fresh.get('stale', True)):
            records = fresh.get('records', []) if fresh else []
            ages = [r['age_hours'] for r in records if r.get('age_hours') is not None]
            if fresh and not fresh.get('error') and not fresh.get('freshness_unknown', True) and ages:
                warning = f'Warning: forecast data is stale; the oldest required live refresh is {max(ages):.2f} hours old (12-hour target).\n\n'
            else:
                warning = 'Warning: forecast freshness is unknown or incomplete.\n\n'
            warning += 'Using available stored records; forecasts remain predictions.\n\n'
        return dict(answer=warning+text+'\n\nSources:\n'+('\n'.join(sources) or 'No database tools ran.'),
                    status=status, trace=trace, usage=usage,
                    model=MODEL if model_requested else 'No LLM used',
                    input_tokens=sum(u['input_tokens'] for u in usage),
                    output_tokens=sum(u['output_tokens'] for u in usage),
                    cost_usd=0.0, cost_basis=('Groq Free plan; token usage still measured.' if model_requested
                                             else 'No LLM request; no model tokens or model cost.'),
                    answer_basis=answer_basis if model_requested or answer_basis != 'model' else 'code_message',
                    elapsed_seconds=round(monotonic()-started, 3))

    if not isinstance(question, str) or not question.strip():
        status = 'input_limit'
        return finish('Please enter a weather question.')
    if len(question) > MAX_QUESTION_CHARS:
        status = 'input_limit'
        return finish(f'Please shorten your question to {MAX_QUESTION_CHARS} characters or fewer.')
    if client is None:
        key = os.environ.get('GROQ_API_KEY', '')
        if not key:
            status = 'not_configured'
            return finish('The chatbot is not connected yet. Please try again later.')
        client = OpenAI(api_key=key, base_url='https://api.groq.com/openai/v1',
                        max_retries=0, timeout=45.0)

    def execute(name, arguments):
        # Reuse exact public-weather lookups only. Freshness always comes from DB.
        # A sync change clears the session cache; TTL also bounds manual-write lag.
        cache_key = json.dumps([name, arguments], sort_keys=True)
        entry = data_cache.get(cache_key) if data_cache is not None else None
        reusable = name in {'get_town_comparison', 'get_hourly_weather',
                            'get_sun_and_moon', 'get_rainfall_summary'}
        if reusable and entry and 0 <= monotonic()-entry['at'] < CACHE_SECONDS:
            result = deepcopy(entry['result'])
            result['cache_info'] = dict(reused=True, retrieved_at=entry['retrieved_at'],
                                        max_age_seconds=CACHE_SECONDS)
        else:
            result = run_tool(name, arguments)
            if reusable and data_cache is not None and not result.get('error') and result.get('row_count', 0):
                if len(data_cache) >= MAX_CACHED_LOOKUPS:
                    data_cache.clear()
                data_cache[cache_key] = dict(at=monotonic(), result=deepcopy(result),
                    retrieved_at=datetime.now(ZoneInfo('UTC')).isoformat())
        trace.append(dict(tool=name, arguments=arguments, result=result))
        return result

    fresh = execute('get_data_freshness', {})
    if fresh.get('error'):
        status = 'data_unavailable'
        return finish('I cannot check the database right now. Please try again later.')
    # A named month/day without a year must not become a model-invented year.
    month = r'\b(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\.?\s+\d{1,2}(?:st|nd|rd|th)?\b'
    if re.search(month, question, re.I) and not re.search(r'\b(?:19|20|21)\d{2}\b', question):
        status = 'clarification'
        return finish('What year do you mean? Please include the full date (YYYY-MM-DD) so I do not select the wrong year.')
    if data_cache is not None:
        # age_hours changes each lookup; refresh identity must exclude moving ages.
        signature = json.dumps([{k:v for k,v in row.items() if k != 'age_hours'}
                                for row in fresh.get('records', [])], sort_keys=True)
        if data_cache.get('_sync') != signature:
            data_cache.clear()
            data_cache['_sync'] = signature
    event_request = event_wind_request(question)
    if event_request:
        arguments = dict(hunt_date=event_request[0], window='Near sunrise and sunset')
        blocked = coverage_error('get_town_comparison', arguments, fresh)
        if blocked:
            status = 'outside_coverage'
            return finish(blocked)
        result = execute('get_town_comparison', arguments)
        if result.get('error'):
            status = 'tool_error'
            return finish("I can't retrieve the weather right now. Please try again later.")
        answer_basis = 'code_event_wind'
        return finish(render_event_wind(event_request, result))
    # A code-initiated local function call ensures freshness even if the model forgets it.
    today = datetime.now(ZoneInfo('America/Chicago')).date().isoformat()
    messages = [dict(role='system', content=SYSTEM_PROMPT+'\nCurrent Kansas local date: '+today+'. Use stored first_day/last_day and first_hour/last_hour bounds; never invent a year.'), dict(role='user', content=question),
                dict(role='assistant', content=None, tool_calls=[dict(id='freshness_check', type='function',
                     function=dict(name='get_data_freshness', arguments='{}'))]),
                dict(role='tool', tool_call_id='freshness_check', content=tool_context(fresh))]
    for step in range(MAX_STEPS):
        if sum(len(json.dumps(m)) for m in messages) > MAX_CONTEXT_CHARS:
            status = 'context_limit'
            return finish('This question needs more data than fits in one answer. Please ask about a narrower window.')
        if not pace_requests(messages, recent):
            status = 'context_limit'
            return finish('The requested data is too large for one free-tier request. Please narrow the window or ask about one town at a time.')
        try:
            model_requested = True
            response = client.chat.completions.create(model=MODEL, messages=messages,
                        tools=TOOL_DEFINITIONS, tool_choice='auto', parallel_tool_calls=False,
                        max_tokens=MAX_TOKENS, reasoning_effort='low', temperature=0.2)
        except RateLimitError:
            status = 'rate_limited'
            return finish('The free request or token limit was reached. Wait a minute and try again; a daily limit may require waiting until it resets.')
        except AuthenticationError:
            status = 'not_configured'
            return finish('The chatbot connection needs attention. Please check its private configuration.')
        except APIConnectionError:
            status = 'provider_unavailable'
            return finish('The chatbot provider could not be reached. Please try again later.')
        except APIStatusError as error:
            status = 'provider_limit' if error.status_code in (402, 403) else 'provider_error'
            return finish('The provider could not complete this request. Check account access or usage limits and try again later.')
        except Exception:
            status = 'provider_error'
            return finish('The chatbot could not complete this request. Please try again later.')
        measured = response.usage
        usage.append(dict(step=step+1, input_tokens=measured.prompt_tokens if measured else 0,
                          output_tokens=measured.completion_tokens if measured else 0,
                          usage_reported=measured is not None))
        recent.append((monotonic(), usage[-1]['input_tokens']+usage[-1]['output_tokens']))
        choice = response.choices[0]
        if choice.finish_reason == 'length':
            status = 'response_limit'
            return finish('The response reached its length limit. Please ask a narrower question.')
        message = choice.message
        if not message.tool_calls:
            missing = missing_requested_towns(question, trace)
            if missing:
                if not coverage_retry and len(trace) < MAX_TOOL_CALLS and step < MAX_STEPS-1:
                    coverage_retry = True
                    messages.append(dict(role='user', content=(
                        'Coverage check: weather was requested for both towns, but no weather lookup '
                        'has checked '+', '.join(missing)+'. Retrieve the missing town data before '
                        'answering. Use get_town_comparison for matching windows. Not retrieved is '
                        'not evidence that stored data is unavailable.')))
                    continue
                status = 'incomplete_coverage'
                return finish('The lookup did not complete both requested towns. I cannot present '
                              'this as a complete comparison. Please try the comparison again.')
            # No weather data => only an explicit clarification/decline is allowed by prompt.
            # Freshness questions can be answered from freshness alone; semantic checking is evaluated by user.
            return finish(message.content or 'No answer was returned. Please ask a narrower question.')
        if len(trace)+len(message.tool_calls) > MAX_TOOL_CALLS:
            status = 'tool_limit'
            return finish('This question reached the tool limit. Please split it into smaller questions.')
        messages.append(dict(role='assistant', content=message.content,
                             tool_calls=[dict(id=c.id, type='function', function=dict(
                                 name=c.function.name, arguments=c.function.arguments)) for c in message.tool_calls]))
        for call in message.tool_calls:
            try:
                arguments = json.loads(call.function.arguments)
            except (ValueError, TypeError):
                arguments = None
            blocked = coverage_error(call.function.name, arguments, fresh)
            if blocked:
                status = 'outside_coverage'
                return finish(blocked)
            result = execute(call.function.name, arguments)
            if call.function.name == 'get_data_freshness' and not result.get('error'):
                fresh = result
            messages.append(dict(role='tool', tool_call_id=call.id, content=tool_context(result)))
            if result.get('error'):
                status = 'tool_error'
                return finish('I could not retrieve the requested data with valid inputs. Please specify a supported town, date and time window.')
            if result.get('row_count', 0) == 0:
                status = 'no_data'
                return finish('No stored records cover the requested data. I cannot supply that weather answer. Please choose another date or window.')
            brief = render_wind_trend(question, trace)
            if brief is not None:
                answer_basis = 'code_wind_summary'
                return finish(brief)
    status = 'step_limit'
    return finish('The chatbot reached its step limit. Please ask a narrower question.')
