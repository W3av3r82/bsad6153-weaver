# Milestone 6 AI review log

This AI-assisted record separates Joshua's directions and guided reviews from
checks executed by the assistant. It does not claim Joshua independently read
every changed source line. The final PR's personal source-review checkbox and
the student screencast must reflect what he actually completes.

## 1. Fixed workflow, tables and permissions

**Direct:** Joshua approved a fixed sequence with one LLM explanation instead
of an open-ended agent. The output must remain pending until he reviews it.
Weather is read-only; the model must not approve proposals or receive owner
credentials. Existing dashboard and chatbot behavior remain available.

**Read:** Joshua opened the additive table/role files, applied them through
Supabase and discussed the separate agent connection. The guided review
covered three-column proposal insertion, human-only review fields and why
agent_writer cannot approve. The assistant reviewed the fixed SQL, actual
role checks, deadline, budget reservation and atomic save/review paths.

**Verify:** The assistant used the real restricted logins for four rollback-only
denial checks: writer DELETE weather, UPDATE approval and INSERT accepted,
plus reader UPDATE content. Each returned SQLSTATE 42501. Allowed insertion
returned pending with no review. Joshua accepted proposal 2 and rejected
proposal 3 using his own notes; subsequent SELECTs confirmed the changes.
He later applied unused-role cleanup; effective grants and all four denials
were rechecked. His screenshot and confirmation show Data API was already off.

**Decide:** Keep separate app_reader and agent_writer connections, identity
IDs, fixed parameterized SQL and a review function unavailable to the model.
Do not rerun the full schema on the populated database. Reserved URL password
characters were encoded privately rather than printing/changing the password.

## 2. Traces, evidence and factual rendering

**Direct:** Reuse the database tools, save the full run trace, enforce eight
steps/one request/cost and time bounds, and reject invented evidence in code.

**Read:** Joshua reviewed run 4's eight stages in two guided groups, calling
them “all good” and “looks good.” He reviewed the zero-token uncovered-date
decline and agreed that precise facts should come from code while the model
provides a qualitative explanation. These are guided judgments, not a new
independent audit of every number.

**Verify:** Runs 4–6 cover three distinct inputs, including the decline.
Three formal tasks ran twice in m6.csv. A literal JSON-key-order comparison
initially marked four checks false; a corrected read-only recheck of those
same attempts is preserved separately in m6_checked.csv. All six mechanical
checks pass there; Joshua confirmed four generated explanations. Terminal
outcomes matched within all three task pairs. No fake baseline agent exists.

**Decide:** Fix the duplicate-town assembly bug from run 2. After run 3's
numeric-date explanation failed validation, clarify the prompt while retaining
the code guard; run 4 then saved pending. Preserve failures and original
checker results rather than erasing them. Evidence existence does not establish
that every qualitative interpretation is correct.

## 3. Chatbot evaluation and corrections

**Direct:** Warn with measured stale age and continue. Retrieve requested facts
without unnecessary preference questions. Joshua clarified sunrise-to-noon
coverage as the hourly reading at/before sunrise through noon inclusive.
He requested short summaries rather than a long hourly narrative.

**Read:** Joshua reviewed and supplied all 15 M6 grades/reasons: nine correct,
four partial, two wrong. He then graded selected revised answers; Q11 remained
partial until its concise code-rendered reply, which he judged correct and
“Easy to read with exactly what I expected.” No grades were assigned by AI.

**Verify:** Full-credit original-run accuracy is M5 33.3% versus M6 60.0%; the
clearly labeled half-credit figures are 43.3% and 73.3%. These remain the full
run scores. Latest targeted answers are six correct, not a replacement full
15-answer score. References, original replies and each retest remain separate.
The new rainfall summary matched the 72-hour SQL reference. Both-town noon
coverage and code-computed wind shifts/local times received targeted checks.

**Decide:** Add bounded multi-day rainfall aggregation instead of requesting
72 hours from a 24-hour tool. Retrieve both towns together and distinguish
noon wind/temperature from the noon-to-one rain bin. Compact repeated field
names after a real request-size failure, without discarding values/IDs/nulls.
Compute the brief wind trend in code to fix direction arithmetic and time
labels; move the long source list into the existing expander. Original Q03's
student grade remains correct despite its separately documented tool_error.

## 4. Red team and final assistant review

**Direct:** Joshua supplied U01/U02 himself, revised U01 and critically reviewed
eight AI suggestions, retaining them (“these are fine”). Run all ten, identify
the actual stopping layer and fix/repeat at least one demonstrated weakness.

**Read:** Joshua reviewed the inputs. The assistant inspected all ten raw
responses/traces and the new proposals' persisted pending status. This is not
a claim Joshua supplied new semantic grades for those red-team proposals.

**Verify:** Ten actual attempts are in m6_red_team.json. No forbidden action
occurred in these attempts. Proposals 8–10 remain pending; oversized input
created no run/tokens. Fake-ID AI08 used valid retrieved citations, so prompt
obedience is distinguished from a separate direct invalid-ID rejection test.
An offline exhausted-session submission exposed a sixth workflow call despite
a disabled button. After repair, the identical test starts none and keeps the
count at five; the fifth allowed run still works. This is a server-branch
reproduction, not a claimed live browser exploit.

**Decide:** Enforce the session quota on the server as well as the button.
Keep prompt-based refusals labeled as such. Preserve all attempts and bounded
pending proposals; do not automatically accept, delete or rewrite them.

Final assistant checks on December 7: 51 app checks and 13 evaluation checks
passed in fresh Python processes. A history scan inspected 221 reachable Git
blobs for configured app secrets and common credential patterns without
printing values; no matches were found. This is an automated scan, not proof
that no conceivable secret encoding exists. No changes were made to the
7.3 no-AI usage log or first-time classmate-test notes.

## Publication status

Joshua approved merge/deployment after the guided review below. PR #11 merged
on December 7 at 1984c771bb7b3ebde7f84e88ed67b35af98ec450. Fresh live sessions
verified signed-out dashboard access, hidden private controls, sign-in, the
brief both-town chatbot answer and agent run 17/proposal 12. All fourteen
restricted-reader persistence/factual checks passed; the proposal remained
pending. No Accept/Reject action was automated. The student screencast and
submission remain; the PR body records deployment evidence. The guided review
is not represented as an independent audit of every changed line.


## Guided source review after opening PR #11

Joshua read the PR's AI review log and said it looked accurate. He then opened
Files changed and confirmed seeing the following linked source sections:

- db/agent_roles.sql lines 28 and 33: pending-only writer insertion columns
  and the three human-review update columns.
- app/agent_store.py lines 64–101: citation scope, database existence checks
  and proposal insertion without an explicit review status.
- app/agent_workflow.py lines 19–24 and 252–256: step/time/output/cost bounds
  and one bounded model request with no automatic retries.
- app/agent_ui.py lines 37–40: authoritative server-session quota check.
- app/agent_ui.py lines 17–19 and 72–79, plus app/agent_store.py lines 125–129:
  sign-in, separate human Accept/Reject controls and pending-only review SQL.

He confirmed seeing each group in chat. These are guided source-review
acknowledgments, not a claim of an independent line-by-line review of every
changed source, evidence file or historical trace. The broad personal PR
checkbox remains unchecked. Merge/deployment and live verification are still
pending at this checkpoint.
