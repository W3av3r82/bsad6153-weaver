"""Signed-in proposal workspace with nearby results and human-only review."""
import hashlib
import os
from datetime import datetime
from zoneinfo import ZoneInfo

import streamlit as st

from agent_workflow import run_workflow, MAX_PREFERENCES
from agent_store import list_proposals, review_proposal
from chat_tools import COMPARISON_WINDOWS

MAX_AGENT_RUNS = 5


def render_agent():
    st.subheader('Agent')
    st.caption('Create a saved hunting-weather comparison, then review and accept or reject the proposal.')
    password = os.environ.get('APP_PASSWORD', '')
    if not password or st.session_state.get('chat_auth') != hashlib.sha256(password.encode()).hexdigest():
        st.info('Sign in on the Chatbot tab to create and review agent proposals.')
        return
    if not os.environ.get('AGENT_DATABASE_URL'):
        st.info('The private proposal connection is not configured yet.')
        return
    count = st.session_state.get('agent_run_count', 0)
    with st.container(border=True):
        st.markdown('### Create an agent proposal')
        with st.form('agent_selection'):
            day = st.date_input('Proposal hunt date', value=datetime.now(ZoneInfo('America/Chicago')).date())
            towns = st.multiselect('Proposal towns', ['Marquette','Elk City'], default=['Marquette','Elk City'])
            window = st.selectbox('Proposal hunt window', COMPARISON_WINDOWS)
            st.caption('Preferences are sent to Groq and saved with your proposal. '
                       'Do not include passwords, API keys, personal information, or private stand/access details.')
            preferences = st.text_area('Optional preferences', max_chars=MAX_PREFERENCES,
                help='For example: I prefer lighter winds. Leave blank for a factual comparison without a personalized winner.')
            submit = st.form_submit_button('Run agent', disabled=count >= MAX_AGENT_RUNS)
        # Browser controls alone do not enforce the server-side session limit.
        count = st.session_state.get('agent_run_count', 0)
        if submit and count >= MAX_AGENT_RUNS:
            st.warning('You reached the five-workflow limit for this browser session.')
            submit = False
        if submit:
            st.session_state['agent_run_count'] = count+1
            with st.status('Agent: preparing your proposal…', expanded=True) as status:
                result = run_workflow(day.isoformat(), window, towns, preferences,
                                      progress=lambda name: st.write(name.replace('_',' ').capitalize()))
                status.update(label=result['message'], state='complete' if result['status']=='success' else 'error')
            st.session_state['agent_last_result'] = result
        count = st.session_state.get('agent_run_count', 0)
        st.caption(f'{max(0,MAX_AGENT_RUNS-count)} agent runs remaining in this session. '
                   'Your result appears below. Acceptance records your review and takes no further action.')
    last = st.session_state.get('agent_last_result')
    if st.button('Refresh proposals', key='refresh_proposals'):
        st.rerun()
    try:
        proposals = list_proposals()
    except Exception:
        st.warning('Proposals are temporarily unavailable. Please try again later.')
        return
    latest_id = last.get('proposal_id') if last else None
    latest = next((p for p in proposals if p['proposal_id']==latest_id), None)
    if latest:
        st.markdown('### Latest agent proposal')
        _proposal(latest, expanded=True)
    elif last:
        st.warning('Agent result: '+last['message'])
    else:
        st.info('Your new agent proposal will appear here after you click Run agent.')
    if last:
        with st.expander('Latest agent run: trace and limits'):
            st.json(last)
    earlier = [p for p in proposals if p['proposal_id'] != latest_id]
    if earlier:
        with st.expander(f'Saved agent proposals ({len(earlier)})'):
            for proposal in earlier:
                _proposal(proposal)
    elif not latest:
        st.caption('No saved agent proposals yet.')


def _proposal(proposal, expanded=False):
    ident = proposal['proposal_id']
    label = f"Agent proposal #{ident} · {proposal['status'].capitalize()} · run {proposal['run_id']}"
    with st.expander(label, expanded=expanded):
        st.caption('Saved proposal: freshness details reflect when it was created.')
        content = proposal['content']
        header, marker, rest = content.partition('Evidence-backed facts:')
        facts, explained, explanation = rest.partition('\n\nExplanation:\n\n')
        if marker and explained:
            st.text(header.strip())
            st.markdown('**Comparison summary**')
            explanation = explanation.removesuffix('\n\nOnly your review can accept or reject this proposal. Acceptance takes no further action.')
            st.text(explanation.strip())
            _weather_table(proposal['evidence'])
            with st.expander('Check full weather facts and astronomy'):
                st.text(facts.strip())
        else:
            st.text(content)
        with st.expander('Agent evidence, sources and stored trace'):
            st.caption(f"Tokens: {proposal['tokens_in']} input / {proposal['tokens_out']} output · recorded free-tier cost ${float(proposal['cost_usd']):.2f}")
            st.json(dict(evidence=proposal['evidence'],steps=proposal['steps']))
        if proposal['status'] == 'pending':
            st.markdown('**Your decision**')
            st.caption('Check the weather facts before accepting. Accepting or rejecting only records your review.')
            with st.form(f'review_proposal_{ident}'):
                note = st.text_area('Reviewer note', max_chars=1000, key=f'review_note_{ident}')
                accept = st.form_submit_button('Accept')
                reject = st.form_submit_button('Reject')
            if accept or reject:
                try:
                    review_proposal(ident, 'accepted' if accept else 'rejected', note)
                    st.rerun()
                except ValueError:
                    st.warning('This proposal was already reviewed or the review is invalid. Refresh the list.')
                except Exception:
                    st.warning('The review could not be saved. Please try again later.')
        else:
            st.caption(f"Reviewed at: {proposal['reviewed_at']} · Note: {proposal['reviewer_note'] or '(none)'}")


def _weather_table(evidence):
    summaries = []
    for call in evidence.get('tool_calls', []):
        if call.get('tool') == 'get_town_comparison':
            summaries = call['result'].get('summaries', [])
        elif call.get('tool') == 'get_hourly_weather' and not summaries:
            result = call['result']
            summaries = [dict(result, town=result.get('town', 'Selected town'))]
    rows = []
    for summary in summaries:
        def band(field):
            values = summary.get(field)
            return 'Unknown' if not values else f'{values[0]:g}–{values[1]:g}'
        rain = summary.get('available_rain_sum_in')
        rows.append({'Town':summary['town'].split(',')[0],
                     'Temperature °F':band('temperature_range_f'),
                     'Wind mph':band('wind_speed_range_mph'),
                     'Rain inches':('Unknown' if rain is None else f'{rain:.3f}')+
                         ('' if summary.get('rain_complete') else ' (partial/unknown)'),
                     'Hourly coverage':f"{summary.get('available_hours',0)}/{summary.get('expected_hours',0)}"})
    if rows:
        st.caption('Saved weather snapshot; forecasts remain predictions. Boundary-bin rainfall is not prorated.')
        st.table(rows)
