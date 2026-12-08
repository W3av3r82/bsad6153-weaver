# Milestone 6 task design

## Task and trigger

For the towns, date and hunt window I select, prepare an evidence-backed weather
comparison with stale/missing-data warnings and tradeoffs based on preferences I
provide; save it as a pending proposal for me to accept or reject. A **Run agent**
button behind the existing sign-in starts the workflow. The public dashboard stays
available without sign-in. The proposal is a planning brief, not a hunting-success
prediction, legal-hours determination, booking or change to weather records.

## Why a fixed workflow

I approved a fixed workflow with one LLM explanation. The next steps are predictable:
validate my selections, read freshness and matching weather, draft the comparison,
validate evidence and save a proposal. Data availability determines whether to
continue or decline, but it does not justify an open-ended model-controlled loop.
Python controls these branches and the save operation. This is the simpler option
explicitly allowed by the assignment. The model explains returned facts; it does
not choose SQL, approve a proposal, refresh forecasts or decide which permissions
it should receive.

## Inputs, output and limits

Inputs: one or both supported towns, one explicit date, a declared hunt window,
and optional bounded weather/hunting preferences. Unknown preferences are labeled
unspecified. Facts can be compared without them; no personalized best-hunt claim
is made without a stated preference. Stale records give an age warning and remain
usable; absent coverage or a failed database/evidence check stops the proposal.

Output: a pending proposal containing the comparison, limitations and supporting
record IDs/tool calls, linked to an agent run with its full trace. Accept/Reject
changes only review status, review time and reviewer note. Acceptance means I
reviewed the brief; it triggers no other action. Pending/accepted/rejected proposals
remain private behind sign-in.

Limits enforced in code: at most **8 workflow steps**, **one LLM request** with at
most **1,200 output tokens**, **120 seconds** overall, and **$0.10** maximum estimated
paid-equivalent cost per run. Actual recorded cost remains $0 on Groq Free. Before
calling the model, reserve input/output cost against the bound using a documented
price assumption; stop rather than silently change provider or model. The timeout
also bounds individual database and provider requests using remaining time. No
unbounded retries, arbitrary loops or unlimited preference input. Record a stopped,
declined or failed run honestly; do not leave it marked successful.

## Permissions and evidence checks

Read weather through the existing fixed read-only tools as app_reader. Use a
separate agent_writer connection only to record runs and create proposals. It gets
SELECT on project data/sync and agent tables, INSERT/UPDATE on agent_runs, and
INSERT only on agent_proposals(run_id, content, evidence). It cannot insert a
review status, update/approve proposals or alter weather. A separate, signed-in
human-review function uses app_reader's new column-only UPDATE grant on status,
reviewed_at and reviewer_note. Existing read-only tool connections stay read-only;
no model tool receives the review function.

Before saving, validate every cited typed record ID against fixed queries and the
records retrieved for this run. Reject missing, invented or out-of-scope evidence
and log the rejection. Store canonical tool arguments/results as evidence; existence
of an ID alone does not prove the model interpreted it correctly. Keep credentials,
raw connection errors and unsupported personal information out of prompts/traces.

## Database proof — completed December 6, 2026

I applied db/agent_schema.sql and db/agent_roles.sql in Supabase SQL Editor;
both returned “Success. No rows returned.” I set agent_writer's password
privately and configured AGENT_DATABASE_URL locally. A reserved password
character initially caused the driver to parse the wrong host; the assistant
URL-encoded the local password value without printing or changing the password.
No credentials are stored in this document.

The assistant ran:

```text
.venv/bin/python -B scripts/check_agent_permissions.py --run
```

The script checks actual current_user and session_user on each limited login,
uses rollback-only transactions/savepoints, and targets zero rows in denial
tests. Observed commands/output:

```text
ROLE: agent_writer (current_user and session_user confirmed)
SQL: DELETE FROM public.hourly_weather WHERE FALSE
PASS delete_weather: permission denied, SQLSTATE 42501
SQL: UPDATE public.agent_proposals SET status='accepted', reviewed_at=now() WHERE FALSE
PASS approve_proposal: permission denied, SQLSTATE 42501
SQL: INSERT INTO public.agent_proposals(run_id,content,evidence,status)
     SELECT 0,'test','{}'::jsonb,'accepted' WHERE FALSE
PASS insert_accepted: permission denied, SQLSTATE 42501
PASS: allowed proposal insertion defaults to pending, with no review
ROLLBACK: test rows not retained; identity sequences may have advanced.
ROLE: app_reader (current_user and session_user confirmed)
SQL: UPDATE public.agent_proposals SET content='changed' WHERE FALSE
PASS change_content: permission denied, SQLSTATE 42501
PASS: review-column UPDATE permitted (zero rows; not a real human review)
ROLLBACK: test rows not retained; identity sequences may have advanced.
PASS all four denials and allowed-operation checks.
```

Positive agent check: INSERT agent_runs(goal), then INSERT proposal(run_id,
content,evidence) RETURNING status,reviewed_at,reviewer_note returned pending,
NULL,NULL. Both rows were rolled back. Positive human-column check: UPDATE
status,reviewed_at,reviewer_note WHERE FALSE was permitted. The exact fixed SQL
and parameterized positive inserts are in scripts/check_agent_permissions.py.
These checks prove the named operations, not every possible grant or the
future UI's human Accept/Reject behavior. A real proposal review is still to test.

## Implementation and technical smoke tests — December 6

The fixed workflow and private UI are implemented locally, not deployed.
Stages are input validation, freshness, astronomy, weather, budget reservation,
one model explanation, evidence validation, and pending save (at most eight).
Numerical facts are rendered by code; the model provides bounded qualitative
tradeoffs plus typed citations. All cited IDs must be retrieved in this run,
and saving verifies that every retrieved typed ID still exists. IDs proving
existence do not prove every qualitative interpretation is correct.

The provider price assumption was checked December 6 against
https://console.groq.com/docs/model/openai/gpt-oss-120b ($0.33/million input,
$0.71/million output). UTF-8 payload bytes plus framing and the output cap form
a conservative reservation; oversized requests stop before calling the model.
Database statements/connects and the provider request are bounded by remaining
work time. At the work deadline no new proposal is saved. Bounded terminal
bookkeeping can follow to label the run stopped/failed; total response time may
therefore exceed the 120-second work deadline by cleanup time. No hard real-time
or account-wide quota guarantee is claimed. The UI permits five attempts per
browser session, and the provider may still rate-limit other concurrent use.

Observed technical smoke tests (not independent user task-success grades):

- Run 2 failed before a model call: duplicate town keyword while assembling
  astronomy. The duplicate merge was corrected and covered by an updated fixture.
- Run 3 reached the model, then code rejected its draft for repeating a numeric
  calendar date in the qualitative explanation. No proposal saved. The prompt
  was clarified: exact figures/dates/events are printed by code, not the model.
- Run 4 completed in 18.577 seconds, 1,789 input / 166 output tokens, $0 actual
  free-tier cost, eight steps, proposal 2 saved **pending**. No accept/reject was
  performed by the assistant. The failed runs remain available in agent_runs.

41 offline app/tool/workflow/UI checks and six evaluation-runner checks passed.
These include evidence scope/existence rejection, bounded costs/deadline,
missing-coverage decline without a model call, the one-call pending-save path,
signed-out access and a human Accept button separated from the model workflow.
Real UI review, different-input traces and the repeated agent-task evaluation
remain to do. The user's no-AI usage log and user-test notes have not been edited.

## Human review and third input — verified December 6

Joshua reviewed proposal 2 (run 4, December 8 morning, both towns, lighter-wind
preference) and accepted it with his own note. Database verification showed
status accepted and a review timestamp. He then ran a different input,
December 9 afternoon for both towns with preferences blank: run 5 created
proposal 3. He reviewed and rejected it with his own note; a reader query
confirmed rejected and reviewed_at set. The assistant did not supply or
print either note or click either review action.

For December 9, 2027, Morning, both towns, run 6 declined for absent astronomy
coverage. Joshua expanded the local trace and confirmed zero input/output
tokens; it showed proposal_id null. A reader query confirmed declined, four
steps, no linked proposal, and zero recorded tokens/cost. This is the observed
missing-coverage case, not a model refusal or invented weather forecast.

These are three distinct input scenarios with recorded traces. The initial
run 4 was an assistant technical smoke test subsequently reviewed by Joshua;
runs 5 and 6 were initiated through the local UI. This does not replace the
required two runs of each formal agent task, which remain to do.


## Completion update — December 7

The six formal attempts are complete, with original and corrected-checker
results preserved in m6.csv and m6_checked.csv. The annotated trace review is
in agent_traces.md; measured M5-versus-M6 figures and human retest grades are
in eval_report.md. All ten reviewed red-team inputs ran; red_team.md records
the actual stopping layers and the verified server-session quota repair.
Unused API-role grants were revoked by Joshua and independently rechecked;
Data API was already disabled, confirmed by his dashboard screenshot. The
agent was merged through PR #11 and verified live December 7: run 17 saved
proposal 12 pending in eight steps, and all fourteen persistence/factual
checks passed. Human review and the student recording remain separate actions.
