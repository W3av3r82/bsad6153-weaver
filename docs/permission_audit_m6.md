# Milestone 6 effective-permission audit

A read-only app_reader query checked effective grants using
has_table_privilege and has_column_privilege for the named roles/tables.
No owner connection, raw credentials or reviewer notes were read or displayed.

| Role (before cleanup) | SELECT weather / sync_runs | DELETE weather | INSERT proposal content | INSERT proposal status | UPDATE review status | UPDATE proposal content |
|---|---|---|---|---|---|---|
| agent_writer | yes / yes | no | yes | no | no | no |
| app_reader | yes / yes | no | no | no | yes | no |
| anon | yes / yes | yes | yes | yes | yes | yes |
| authenticated | yes / yes | yes | yes | yes | yes | yes |

The actual limited-role denial tests are separately recorded in agent_design.md.
These effective-grant checks reveal unused Supabase API roles still have default
access. This does not establish that the API is currently enabled or that a
signed-out website visitor can connect directly as those roles. The project
previously had Data API disabled, and the app uses direct restricted connections.
Joshua confirmed December 7 that the Data API was already off; see the post-cleanup verification below.

Prepared correction: db/disable_unused_api_roles.sql revokes the unused API
roles' privileges on the nine project tables without changing rows or the
app_reader/agent_writer grants. The role setup scripts also remove these
roles' grants on newly created agent tables. Do not rerun CREATE ROLE scripts
on existing roles; use the separate cleanup query instead.

**Status: applied by Joshua in the Supabase SQL Editor December 7, 2026.**
His screenshot shows Success. No rows returned. A fresh read-only effective-grant
query then checked all nine tables for anon, authenticated, app_reader and
agent_writer. For both unused roles every SELECT, INSERT, UPDATE, DELETE and
column-level INSERT/UPDATE check was false on all nine tables. The app roles
retained their required SELECT and narrowly granted column-write privileges.

The actual limited-login script was repeated:

```text
.venv/bin/python -B scripts/check_agent_permissions.py --run
agent_writer delete_weather: denied, SQLSTATE 42501
agent_writer approve_proposal: denied, SQLSTATE 42501
agent_writer insert_accepted: denied, SQLSTATE 42501
agent_writer allowed proposal insertion: pending, no review
app_reader change_content: denied, SQLSTATE 42501
app_reader review-column UPDATE: permitted, zero rows
PASS all four denials and allowed-operation checks.
```

Both current_user and session_user matched the expected restricted role.
All permission-check insertions were rolled back; identity sequences may have
advanced, which does not imply retained test records. No real proposal was
accepted/rejected. The owner connection was not used by these checks.

Joshua supplied a December 7 dashboard screenshot showing Enable Data API
off, then confirmed “it was already off.” No settings change or Save action
was required. This is user-confirmed dashboard evidence; it is separate from
the database grant checks and does not claim a REST endpoint probe. These observations
are technical permission evidence, not the student's no-AI usage log or
first-time classmate-test notes.
