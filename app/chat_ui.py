"""Private chat section; dashboard remains public. Secrets never enter HTML."""
import hashlib
import hmac
import os
import time

import streamlit as st

from chatbot import ask, MAX_QUESTION_CHARS, MAX_SESSION_QUESTIONS


def password_matches(candidate, expected):
    return bool(expected) and hmac.compare_digest(candidate.encode('utf-8'), expected.encode('utf-8'))


def render_chat():
    st.subheader('Chatbot')
    st.caption('Ask a weather question. Your latest answer appears directly below the question box.')
    with st.container(border=True):
        _chat_panel()


def _chat_panel():
    password = os.environ.get('APP_PASSWORD', '')
    if not password:
        st.caption('Private chatbot sign-in is not configured yet. Public weather views remain available.')
        return
    # Store a fingerprint, never the password, and invalidate sign-in after password rotation.
    fingerprint = hashlib.sha256(password.encode('utf-8')).hexdigest()
    if st.session_state.get('chat_auth') != fingerprint:
        st.caption('Sign in with the privately shared password to use Chatbot and Agent. Shared access includes proposal reviews.')
        with st.form('chat_login'):
            st.text_input('Shared password for Chatbot and Agent', type='password', key='chat_password')
            submitted = st.form_submit_button('Sign in')
        if submitted:
            candidate = st.session_state.pop('chat_password', '')
            if time.time() < st.session_state.get('login_retry_at', 0):
                st.warning('Please wait before trying to sign in again.')
            elif password_matches(candidate, password):
                st.session_state['chat_auth'] = fingerprint
                st.session_state['login_failures'] = 0
                st.rerun()
            else:
                failures = st.session_state.get('login_failures', 0)+1
                st.session_state['login_failures'] = failures
                st.session_state['login_retry_at'] = time.time()+min(60, failures*5)
                st.warning('That password did not match. Please wait a few seconds and try again.')
        return
    if st.button('Sign out', key='chat_signout'):
        for key in ('chat_auth', 'chat_history', 'chat_data_cache'):
            st.session_state.pop(key, None)
        # Question count is intentionally retained across sign-out in this browser session.
        st.rerun()
    st.caption('Questions and public town weather are sent to Groq. Do not enter personal information or secrets. '
               'Each question stands alone: include your date, town and time window. '
               '20 questions per browser session; answers can be wrong—check the sources.')
    if not os.environ.get('GROQ_API_KEY'):
        st.info('The chatbot connection is not configured yet.')
        return
    history = st.session_state.setdefault('chat_history', [])
    count = st.session_state.get('chat_question_count', 0)
    with st.container(border=True):
        st.markdown('**Ask the Chatbot**')
        st.caption('Include your town, date and time window. Each question stands alone.')
        if count >= MAX_SESSION_QUESTIONS:
            st.info('You reached the 20-question limit for this browser session.')
            question = None
        else:
            st.caption(f'{MAX_SESSION_QUESTIONS-count} questions remaining in this session.')
            # A nested input is inline, rather than pinned to the whole page bottom.
            question = st.chat_input('Ask the Chatbot a town weather question', max_chars=MAX_QUESTION_CHARS)
        if question:
            if len(question) > MAX_QUESTION_CHARS:
                st.warning('Please shorten your question to 1,000 characters or fewer.')
                return
            st.session_state['chat_question_count'] = count+1
            with st.spinner('Chatbot: checking stored weather…'):
                result = ask(question, data_cache=st.session_state.setdefault('chat_data_cache', {}))
            history.append(dict(question=question, result=result))
            st.rerun()
    if history:
        st.markdown('### Latest chatbot answer')
        _exchange(history[-1])
    else:
        st.info('Your chatbot answer will appear here after you send a question.')
    if len(history) > 1:
        with st.expander(f'Earlier chatbot questions and answers ({len(history)-1})'):
            for exchange in reversed(history[:-1]):
                _exchange(exchange)


def _exchange(exchange):
    with st.chat_message('user'):
        st.markdown('**Your question**')
        st.text(exchange['question'])
    _answer(exchange['result'])


def _answer(result):
    with st.chat_message('assistant'):
        st.markdown('**Chatbot answer**')
        # Plain text prevents model-supplied external images, tracking links or HTML.
        body, separator, sources = result['answer'].partition('\n\nSources:\n')
        st.text(body)
        with st.expander('Chatbot sources and trace'):
            if separator:
                st.text('Sources:\n'+sources)
            st.json({k: result[k] for k in ('model', 'status', 'input_tokens', 'output_tokens',
                                           'cost_usd', 'cost_basis', 'elapsed_seconds', 'answer_basis') if k in result})
            st.json(dict(tool_calls=result['trace'], model_requests=result['usage']))
