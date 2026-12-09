"""Signed-in fixed workflow and separate human-only review controls."""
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
    password = os.environ.get('APP_PASSWORD', '')
    if not password or st.session_state.get('chat_auth') != hashlib.sha256(password.encode()).hexdigest():
        return
    st.divider()
    st.subheader('Prepare a hunting comparison')
    st.caption('Fixed workflow: read stored weather, generate one explanation, validate evidence, save a pending proposal. '
               'Only you can accept or reject it. Acceptance takes no further action. '
               'Inputs go to Groq; keep personal information and secrets out.')
    if not os.environ.get('AGENT_DATABASE_URL'):
        st.info('The private proposal connection is not configured yet.')
        return
    count = st.session_state.get('agent_run_count', 0)
    with st.form('agent_selection'):
        day = st.date_input('Proposal hunt date', value=datetime.now(ZoneInfo('America/Chicago')).date())
        towns = st.multiselect('Proposal towns', ['Marquette','Elk City'], default=['Marquette','Elk City'])
        window = st.selectbox('Proposal hunt window', COMPARISON_WINDOWS)
        st.caption('Preferences are sent to Groq and saved with your proposal. '
                   'Do not include passwords, API keys, personal information, or private stand/access details.')
        preferences = st.text_area('Optional preferences', max_chars=MAX_PREFERENCES,
            help='For example: I prefer lighter winds. Leave blank for a factual comparison without a personalized winner.')
        submit = st.form_submit_button('Run agent', disabled=count >= MAX_AGENT_RUNS)
    # A disabled browser control is not an authoritative server-side limit.
    count = st.session_state.get('agent_run_count', 0)
    if submit and count >= MAX_AGENT_RUNS:
        st.warning('You reached the five-workflow limit for this browser session.')
        submit = False
    if submit:
        st.session_state['agent_run_count'] = count+1
        with st.status('Preparing your pending proposal…', expanded=True) as status:
            result = run_workflow(day.isoformat(), window, towns, preferences,
                                  progress=lambda name: st.write(name.replace('_',' ').capitalize()))
            status.update(label=result['message'], state='complete' if result['status']=='success' else 'error')
        st.session_state['agent_last_result'] = result
    count = st.session_state.get('agent_run_count', 0)
    st.caption(f'{max(0,MAX_AGENT_RUNS-count)} workflow runs remaining in this browser session. '
               'At most eight steps, one model request and a 120-second work deadline; brief bookkeeping may follow.')
    last = st.session_state.get('agent_last_result')
    if last:
        st.info(last['message'])
        with st.expander('Latest workflow trace'):
            st.json(last)
    if st.button('Refresh proposals', key='refresh_proposals'):
        st.rerun()
    try:
        proposals = list_proposals()
    except Exception:
        st.warning('Proposals are temporarily unavailable. Please try again later.')
        return
    if not proposals:
        st.caption('No saved proposals yet.')
    for proposal in proposals:
        ident = proposal['proposal_id']
        with st.expander(f"Proposal {ident} · {proposal['status']} · run {proposal['run_id']}"):
            st.text(proposal['content'])
            st.caption(f"Tokens: {proposal['tokens_in']} input / {proposal['tokens_out']} output · recorded free-tier cost ${float(proposal['cost_usd']):.2f}")
            with st.expander('Evidence and stored run trace'):
                st.json(dict(evidence=proposal['evidence'],steps=proposal['steps']))
            if proposal['status'] == 'pending':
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
