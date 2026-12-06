"""Optional work deadline; ordinary dashboard/chat reads keep existing behavior."""
from contextvars import ContextVar
from time import monotonic

import psycopg

WORK_DEADLINE = ContextVar('agent_work_deadline', default=None)


def remaining():
    deadline = WORK_DEADLINE.get()
    if deadline is None:
        return 10.0
    value = deadline-monotonic()
    if value <= 0:
        raise TimeoutError('Workflow work deadline reached.')
    return value


class DeadlineConnection(psycopg.Connection):
    def execute(self, query, params=None, *, prepare=None, binary=False):
        if WORK_DEADLINE.get() is not None:
            millis = max(1, int(remaining()*1000))
            super().execute("SELECT set_config('statement_timeout', %s, true), set_config('lock_timeout', %s, true)",
                            (str(min(millis, 5000)), str(min(millis, 1000))))
            remaining()
        return super().execute(query, params, prepare=prepare, binary=binary)
