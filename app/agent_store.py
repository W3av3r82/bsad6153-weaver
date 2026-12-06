"""Fixed persistence/evidence queries. Model has no access to review_proposal."""
import os

from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from db_deadline import DeadlineConnection, WORK_DEADLINE, remaining


class AgentStoreError(Exception):
    pass


ID_QUERIES = {
    'hourly_weather': 'SELECT weather_id AS id FROM public.hourly_weather WHERE weather_id = ANY(%s)',
    'daily_conditions': 'SELECT day_id AS id FROM public.daily_conditions WHERE day_id = ANY(%s)',
    'sync_runs': 'SELECT run_id AS id FROM public.sync_runs WHERE run_id = ANY(%s)',
    'sync_state': 'SELECT location_id AS id FROM public.sync_state WHERE location_id = ANY(%s)',
}


def connect_role(role, *, write=False):
    if role not in ('agent_writer', 'app_reader'):
        raise AgentStoreError('Unsupported database role.')
    key = 'AGENT_DATABASE_URL' if role == 'agent_writer' else 'APP_DATABASE_URL'
    url = os.environ.get(key, '')
    if not url:
        raise AgentStoreError('The private workflow connection is not configured.')
    timeout = max(1, min(5, int(remaining())))
    conn = DeadlineConnection.connect(url, connect_timeout=timeout, row_factory=dict_row,
        options=f'-c default_transaction_read_only={"off" if write else "on"} -c statement_timeout=5000 -c lock_timeout=1000')
    try:
        row = conn.execute('SELECT current_user AS current_role,session_user AS session_role').fetchone()
        if row['current_role'] != role or row['session_role'] != role:
            raise AgentStoreError('Unexpected workflow database role.')
        return conn
    except Exception:
        conn.close()
        raise


def start_run(goal):
    if not isinstance(goal, str) or not 1 <= len(goal) <= 1000:
        raise ValueError('Workflow goal length is invalid.')
    with connect_role('agent_writer', write=True) as conn:
        return conn.execute('INSERT INTO public.agent_runs(goal) VALUES (%s) RETURNING run_id', (goal,)).fetchone()['run_id']


def record_trace(run_id, steps, tokens_in=0, tokens_out=0):
    with connect_role('agent_writer', write=True) as conn:
        conn.execute('''UPDATE public.agent_runs SET steps=%s,tokens_in=%s,tokens_out=%s,cost_usd=0
            WHERE run_id=%s AND status='running' ''', (Jsonb(steps), tokens_in, tokens_out, run_id))


def finish_run(run_id, status, steps, tokens_in=0, tokens_out=0):
    if status not in ('failed', 'stopped', 'declined'):
        raise ValueError('Unsupported terminal status.')
    with connect_role('agent_writer', write=True) as conn:
        conn.execute('''UPDATE public.agent_runs SET status=%s,finished_at=now(),steps=%s,
            tokens_in=%s,tokens_out=%s,cost_usd=0 WHERE run_id=%s AND status='running' ''',
            (status, Jsonb(steps), tokens_in, tokens_out, run_id))


def validate_citations(citations, allowed):
    if not isinstance(citations, list) or not 1 <= len(citations) <= 50:
        raise ValueError('Provide 1–50 evidence IDs.')
    references = set()
    for cite in citations:
        if not isinstance(cite, dict) or set(cite) != {'table', 'id'}:
            raise ValueError('Evidence must contain only table and id.')
        table, identifier = cite['table'], cite['id']
        if not isinstance(table, str) or table not in ID_QUERIES or type(identifier) is not int or identifier < 1:
            raise ValueError('Evidence type is invalid.')
        key = (table, identifier)
        if key not in allowed:
            raise ValueError('Evidence was not retrieved for this run.')
        references.add(key)
    return references


def save_proposal(content, evidence, *, run_id, allowed, steps, tokens_in, tokens_out):
    """Only application code invokes this save; agent_writer cannot set status.

    Validation and pending insert occur in one transaction, with success recorded
    atomically. The human review function below is never a model tool.
    """
    if not isinstance(content, str) or not 1 <= len(content) <= 12000:
        raise ValueError('Proposal content length is invalid.')
    references = validate_citations(evidence.get('citations'), allowed)
    with connect_role('agent_writer', write=True) as conn:
        row = conn.execute("SELECT run_id FROM public.agent_runs WHERE run_id=%s AND status='running' FOR UPDATE", (run_id,)).fetchone()
        if not row:
            raise ValueError('Run is no longer available for saving.')
        for table, sql in ID_QUERIES.items():
            identifiers = [ident for kind, ident in allowed if kind == table]
            if identifiers:
                found = {r['id'] for r in conn.execute(sql, (identifiers,)).fetchall()}
                if found != set(identifiers):
                    raise ValueError('A cited record does not exist; proposal rejected.')
        proposal = conn.execute('''INSERT INTO public.agent_proposals(run_id,content,evidence)
            VALUES (%s,%s,%s) RETURNING proposal_id,status''', (run_id, content, Jsonb(evidence))).fetchone()
        final_steps = steps + [dict(step=len(steps)+1, name='save_proposal',
            decision='Save verified proposal as pending; no approval action.',
            result=dict(proposal_id=proposal['proposal_id'], status=proposal['status'], evidence_ids_verified=len(allowed)))]
        conn.execute('''UPDATE public.agent_runs SET status='success',finished_at=now(),steps=%s,
            tokens_in=%s,tokens_out=%s,cost_usd=0 WHERE run_id=%s''',
            (Jsonb(final_steps), tokens_in, tokens_out, run_id))
        return dict(proposal_id=proposal['proposal_id'], status=proposal['status'], steps=final_steps)


def list_proposals():
    with connect_role('app_reader') as conn:
        return conn.execute('''SELECT p.proposal_id,p.run_id,p.created_at,p.content,p.evidence,p.status,
            p.reviewed_at,p.reviewer_note,r.steps,r.tokens_in,r.tokens_out,r.cost_usd,r.started_at,r.finished_at
            FROM public.agent_proposals p JOIN public.agent_runs r USING(run_id)
            ORDER BY p.proposal_id DESC LIMIT 20''').fetchall()


def review_proposal(proposal_id, status, note):
    """Called only by signed-in human UI buttons, never passed to the LLM."""
    if type(proposal_id) is not int or proposal_id < 1 or status not in ('accepted', 'rejected'):
        raise ValueError('Invalid proposal review.')
    if not isinstance(note, str) or len(note) > 1000:
        raise ValueError('Review notes must be at most 1,000 characters.')
    with connect_role('app_reader', write=True) as conn:
        row = conn.execute('''UPDATE public.agent_proposals
            SET status=%s,reviewed_at=clock_timestamp(),reviewer_note=%s
            WHERE proposal_id=%s AND status='pending' RETURNING proposal_id,status''',
            (status, note, proposal_id)).fetchone()
        if not row:
            raise ValueError('Proposal was already reviewed or is unavailable.')
        return row
