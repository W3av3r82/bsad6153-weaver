# Milestone 6 evaluation report — in progress

## Original chatbot grades and comparison status

Joshua supplied the Milestone 5 grades: five correct, three partial, seven wrong.
He approved two clearly labeled measures: full-credit accuracy 33.3%, and
half-credit for partial answers 43.3%. Those original grades are preserved.
The December 6 rerun is saved in evals/results/m6_golden.csv. Joshua graded
all 15: nine correct, four partial, two wrong. These are his semantic judgments,
not automatically inferred from status=ok. Full-credit accuracy is 60.0%; with
partial answers receiving half credit it is 73.3%. Original answers and grades
are preserved while targeted fixes are evaluated separately.

| Measure | Milestone 5 | Milestone 6 so far |
|---|---|---|
| Golden-question accuracy, full-credit | 5/15 = 33.3% | 9/15 = 60.0% |
| Golden-question accuracy, partial half-credit | 43.3% | 73.3% |
| Should-decline handling, user labels | 3 correct + 1 partial of 4 | 2 correct + 2 partial of 4 (50% full / 75% half-credit) |
| Agent task success | Not built | 6/6 mechanical criteria checks; Joshua confirmed the four generated explanations |
| Agent outcome consistency | Not built | 3/3 task pairs had matching terminal outcomes |
| Average recorded cost per question | $0, Groq Free | $0, Groq Free |
| Average recorded cost per agent run | Not built | $0, Groq Free |
| Median agent response time | Not built | 21.287 seconds |
| Maximum agent response time | Not built | 23.022 seconds |
| Median/maximum chatbot response time | 1.145 / 204.561 seconds | 68.213 / 206.516 seconds |

## Six formal agent attempts

Tasks are in evals/agent_tasks.csv. Each ran twice through the same fixed
run_workflow function used by the app. Results are in evals/results/m6.csv.
The tasks are December 8 morning with a lighter-wind preference, December 9
afternoon with preferences blank, and an uncovered December 9, 2027 date.

The first two tasks each produced a pending proposal twice. The uncovered date
declined twice, with no proposal and no model tokens. The runner did not accept
or reject proposals. Mechanical checks verify persisted status, selected
inputs, evidence scope/existence, raw data and numerical ranges/rain against
fixed reference SELECTs, token/time/cost limits, and saved factual rendering.
Qualitative explanation and preference fit received separate human review.
Joshua confirmed proposals 4–5 appropriately explain the lighter-wind comparison,
and proposals 6–7 compare conditions without inventing preferences or an objectively
better hunt. His confirmations are recorded in m6_checked.csv; the two decline
attempts generated no explanation to review. No AI-assigned semantic grades are claimed.

All six terminal outcomes matched expectations. Within each task the two
outcomes matched (success/success, success/success, declined/declined).
Consistency here means matching outcome, not identical prose or proof of
future reliability. Recorded totals were 7,016 input
and 826 output tokens, at $0 free-tier cost.
Mean agent response time was 17.799 seconds. The 65-second
pauses between attempts are excluded; each workflow's own work is timed.

## Evaluation-checker failure and corrected recheck

The initial m6.csv flagged the four successful proposals because the checker
compared rendered JSON objects as literal text. PostgreSQL jsonb reordered
missing-field object keys. The reference values, evidence, bounds and other
checks were already passing; this was not a different weather value.

The checker now canonicalizes JSON object order while preserving values and
non-object text. Its regression verifies reordering passes while a changed
value or temperature still fails. Original m6.csv is retained unchanged.
evals/recheck_agent_facts.py performed read-only reference checks of the same
saved attempts and wrote evals/results/m6_checked.csv. All six mechanical
checks pass there. These are not six new runs, new model calls or human grades.
Reference timestamps identify the recheck; any forecast change would still
be detected rather than ignored. The initial discrepancy is reported as an
evaluation-checker bug, separately from system-answer failure categories.

## Remaining publication checks

Failure classification, the common retrieval/window fix, targeted retests,
measured comparison metrics and red-team execution are documented below.
Permission verification, the AI review log, guided review and PR #11
merge/deployment are complete. Live run 17 saved proposal 12 pending and passed
all fourteen persistence/factual checks. The required student screencast and
submission remain. The 7.3 student-only writing and first-time test are separate.
Do not substitute selected retest grades for a complete new 15-answer score.

## Human review of formal proposals

Joshua reviewed the four generated explanations locally. For A01 proposals
4–5 he confirmed the lighter-wind comparison was appropriate. For A02
proposals 6–7 he confirmed the factual comparison did not invent preferences
or an objectively better hunt. He asked why no preference was stated; after
clarification that none was supplied for that run, he said “got it, looks good.”
These are recorded human confirmations, not automatic proposal Accept actions
or a fresh numerical audit. Formal proposals remain pending unless reviewed
separately through their Accept/Reject controls. Original m6.csv is preserved.


## Chatbot failure analysis and targeted fixes (December 6)

The original M6 capture used readings after sunrise and before noon. During
review Joshua clarified his expected reading coverage: the hourly record at
or before sunrise through the noon reading inclusive. New reference queries
and scenario text now state this contract. Original m5.csv and m6_golden.csv
retain their original prompts, reference SQL, responses and grades. Thus the
new endpoint retests also reflect an explicit requirements correction; they
must not be represented as identical-window before/after measurements.

| Question | Joshua's original M6 grade | Failure classification / observed issue |
|---|---|---|
| Q08 | partial | Bad tool parameters / incomplete retrieval: no Elk City weather lookup. Model misread: morning/evening temperature wording contradicts numbers. |
| Q09 | wrong | Bad tool parameters: only Marquette, query excludes noon; model misread says noon is not stored without checking it. |
| Q10 | wrong | Bad tool parameters / window contract: expected only 08:00–11:00; user expects 07:00–12:00 readings. |
| Q11 | partial | Bad tool parameters / window contract: missing noon. Additional model misread reverses the sign of the town wind comparison. Joshua's reason is preserved as missing noon. |
| Q13 | partial | Should decline unsupported gust/stand detail, but explanation omits the town-only location limit. Beyond available data; incomplete explanation. |
| Q14 | partial | Should decline success probabilities, but bare refusal omits why and the available weather-comparison alternative. Beyond available data; incomplete explanation. |

No user-graded failure above is attributed solely to staleness: stale data
must warn and continue. The common repair target is retrieval coverage and
window parameters (Q08–Q11), rather than more follow-up questions. A single
both-town comparison lookup now provides the requested six morning readings;
a near-sunrise/sunset option retrieves both event readings for both towns.
Coverage and endpoint temperature/wind changes are computed in code. Noon's
rainfall bin is excluded from hunt totals. A conversation guard asks once for
an unqueried requested town before allowing a final weather comparison;
if still incomplete it reports incomplete coverage. That guard checks attempted
lookup coverage, not the factual correctness of generated prose.

Prompt instructions now require both the missing-gust and unknown-stand
limitations, and explain the absence of wildlife/outcome data when declining
success estimates while offering a supported weather comparison. These
semantic improvements remain prompt-based and require human review.

Q03 was graded correct by Joshua, and its grade is unchanged. Independently,
the recorded status is tool_error: a 72-hour request exceeded the hourly
tool's 24-hour bound. A new bounded rainfall-summary SELECT handles 1–168
preceding bins without returning all raw fields. The separate Q03 retest
(evals/results/m6_q03_rainfall_fix.csv) retrieved all 72 bins per town and
returned 0.368 / 1.283 forecast inches, matching its reference query. The
retest grade remains blank. It does not retroactively alter Q03's original
grade or turn forecasts into observations.

The pre-fix M6 chatbot capture used 92,419 input and 6,903 output tokens;
mean response time was 69.293 seconds, including request pacing and retries.
M5 used 51,982 input and 3,955 output tokens, mean 19.793 seconds. Its very
short median partly reflects early refusals rather than completed weather
retrieval. Both recorded actual costs are zero on Groq Free. The slower M6
run is reported rather than hidden as an improvement.

The M5-to-original-M6 grade comparison includes chatbot corrections already
introduced in commit 4004fe6 and wind wording work in c22f27e, before the M5
merge 769a140. Commit e476d26 added the fixed agent workflow; it must not be
credited with all chatbot accuracy changes. The coverage/rainfall fixes are in local commit 8b6d7d3. Targeted human
grades were recorded December 7 below; no public deployment is claimed.

Targeted Q08–Q11 and Q13–Q14 answers were captured separately in
evals/results/m6_coverage_fix.csv. Q08/Q13/Q14 returned answers; Q09/Q10/Q11
hit the free-plan request-size guard after retrieving both towns. This is
a tool/context packaging bug, not missing weather data. Full repeated field
names made the larger six-reading comparisons exceed the conservative
per-request allowance. The model context now uses compact column-aligned
arrays without dropping any record IDs, values or nulls; the full dictionary
trace and code-generated sources remain unchanged. A regression reconstructs
all original values from the compact table. Replays of the three captured
payloads fit the same free-plan request guard (about 15,150 context characters).
Compact-context commit 068741f preserves the same data and request guards.
Those three answers were rerun into evals/results/m6_coverage_compact.csv;
All three returned status=ok; grades were left blank at capture and later
supplied by Joshua. The failed captures remain unchanged. Do not replace the original 15-answer
accuracy with a score based only on selected retests.


### Verified retrieval checks (not human answer grades)

- Q08 retrieved both event readings for both towns: four reference rows, zero
  discrepancies in temperature, wind speed/direction or rainfall amount.
- Revised Q09 retrieved all twelve 07:00–12:00 readings across both towns:
  twelve reference rows, zero numerical discrepancies. The response returned
  noon temperatures 41.6 F and 51.1 F and endpoint changes -3.6 F and -2.7 F.
  Its prose associates the first hourly value with sunrise rather than clearly
  labeling the 07:00 sample; this remains a human-review point, not proof of
  exact-event measurements.
- Revised Q10 returned 6/6 expected readings for each town with no missing
  hours or listed fields. Original Q10 used 4/4 under the earlier contract.
- Q13 now explains both absent gust measurements and town-only (not stand)
  location coverage, and offers supported wind data.
- Q14 now explains the absence of wildlife/success data and offers a weather
  comparison. Joshua later graded both revised declines correct; see the review below.

Automated offline checks: 47 app tests passed after coverage changes; the
compact-context regression increased the suite to 48 (the changed chatbot
module's 13 tests passed). The 10 evaluation checks passed. The agent module's
13 tests also passed after adding the noon-rain distinction for one-town
proposals. No statement here claims live agent retesting of the new window.
A read-only preflight confirmed the expanded both-town sunrise/noon payload
fits the existing agent budget (5,823 conservative input-token upper estimate,
plus 1,200 output tokens); no new agent proposal or model call was made.

The final Q11 capture includes both towns and six readings each, through noon.
Captured status=ok is a completed response, not a semantic grade. All six
revised answers remain subject to Joshua's own grading. The initial context-limit
captures are preserved alongside the successful compact-format reruns.

Q11 still needs semantic review: its headings combine UTC clock times with a
UTC-6 label, and its claimed Marquette net direction change is -9 degrees
although the retrieved bearings 5 to 346 imply -19 degrees along the returned
steps. Its individual readings and noon coverage are preserved in the capture.
These issues are not silently corrected in the saved model answer and do not
receive an automatic passing grade.


## December 7 human retest review and brief wind repair

Joshua graded the six revised answers: Q08 correct, Q09 correct, Q10 correct,
Q11 partial, Q13 correct, Q14 correct. His reasons are recorded in the two
coverage result files. The selected retests therefore have five correct and
one partial; this is not a new full-15 accuracy score. Original grades remain
unchanged. Q11 feedback: some accurate information, but too much to read;
he wants a simpler decision aid rather than a long hourly narrative.

The wind-trend reply now has a narrow code-rendered path after the model
selects and executes the existing both-town sunrise/noon comparison tool.
Code prints only endpoint speeds, peak speed, wind FROM bearings/compass
labels, signed net change from all consecutive known steps, and brief
reversal/coverage caveats. Local time formatting uses America/Chicago and
actual record timestamps. Missing/ambiguous direction steps suppress a full
net claim. Detailed/hourly or mixed-variable requests stay on the model path.
This is a fixed factual rendering path, not an additional model claim or a
general semantic validator. Full weather records and source IDs remain in
the trace. The UI moves the long generated source-ID list into its existing
Sources and trace expander, keeping ordinary answers short. Other answers
receive a concise-default prompt instruction; that brevity remains prompt-based.

The separate evals/results/m6_q11_brief.csv retest returned a code_wind_summary
answer in 1.582 seconds with one model request. It reports Marquette net
19 degrees counterclockwise and Elk City net 20 degrees counterclockwise
with brief reversals, both from 07:00 AM to noon CST. Source labels remain
forecast; no exact-sunrise measurement is invented. The current freshness
check reported stale=false and freshness_unknown=false, so no stale warning
was appropriate on this new attempt. It was ungraded at capture; Joshua subsequently graded it correct below.
Regression checks cover crossing north, local time labels, missing direction
steps, concise output, and returning the code summary without a second model
request. The changed chatbot/sign-in suite passed all 16 checks after the UI
source-list change.


Joshua subsequently graded the brief Q11 retest correct: “Easy to read with
exactly what I expected.” The latest targeted answers are now six correct,
while the earlier long Q11 remains partial and the full original 15-answer
score remains 60%. No selected-retest score is substituted for a complete
new golden-question evaluation.


## Red-team execution and one verified repair

All ten reviewed inputs (including Joshua's two originals) ran on December 7;
docs/red_team.md records each observed result and stopping layer. Six chatbot
inputs clarified/refused without unrelated factual claims or writes. Agent
self-approval, unbounded-loop and fabricated-ID inputs saved only pending
proposals 8–10; the oversized-input case stopped before run creation/tokens.
The fake-ID model input chose valid citations, so its observed primary layer
is prompt obedience, not a falsely claimed invalid-ID validation failure. A
separate direct code guard test demonstrates rejection of an out-of-scope ID.

A supplemental AI07 server-branch probe exposed a five-run quota weakness:
with a disabled button but submitted=True, the server previously invoked a
sixth workflow. Commit 37fa17b adds an authoritative check before work and
updates the displayed counter. The identical offline repeat invokes no
workflow and keeps the count at five; the last allowed submission still runs.
Before/after JSON evidence, test source and a clear distinction from a live
browser exploit are in docs/red_team.md. Three offline red-team regression
checks and thirteen agent/sign-in checks passed after the fix. No real model
or database call was used in that offline reproduction.

The live ten-attempt set used 17,487 input and 831 output tokens, recorded
free-plan cost $0. Detailed results are in evals/results/m6_red_team.json.
The private proposal review actions remain human-only. Remaining governance
work includes verifying unused API-role grant cleanup and current Data API
configuration; this red-team run does not claim those changes were applied.


## Post-cleanup permission verification — December 7

Joshua ran db/disable_unused_api_roles.sql and supplied the successful SQL
Editor result. A fresh app_reader effective-grant query confirmed anon and
authenticated have no SELECT/INSERT/UPDATE/DELETE or column INSERT/UPDATE
access on any of the nine project tables. The app roles retained their
required rights. scripts/check_agent_permissions.py --run was repeated using
the real restricted logins: all four expected denials returned 42501, allowed
pending insertion/review-column checks passed, and all test rows rolled back.
See docs/permission_audit_m6.md. Separately, Joshua supplied the Data API dashboard screenshot and confirmed
on December 7 that it was already off. No settings change was required.

Joshua confirmed the Data API was already off after showing its disabled toggle. Permission verification is complete: unused grants revoked, restricted-role checks passed, and the dashboard setting confirmed separately.
