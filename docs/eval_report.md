# Milestone 6 evaluation report — in progress

## Original chatbot grades and comparison status

Joshua supplied the Milestone 5 grades: five correct, three partial, seven wrong.
He approved two clearly labeled measures: full-credit accuracy 33.3%, and
half-credit for partial answers 43.3%. Those original grades are preserved.
The Milestone 6 golden-question rerun and Joshua's new grades are pending.
No current chatbot accuracy or improvement is invented here.

| Measure | Milestone 5 | Milestone 6 so far |
|---|---|---|
| Golden-question accuracy, full-credit | 5/15 = 33.3% | Pending rerun/user grades |
| Golden-question accuracy, partial half-credit | 43.3% | Pending rerun/user grades |
| Should-decline handling, user labels | 3 correct + 1 partial of 4 | Pending rerun/user grades |
| Agent task success | Not built | 6/6 mechanical criteria checks; Joshua confirmed the four generated explanations |
| Agent outcome consistency | Not built | 3/3 task pairs had matching terminal outcomes |
| Average recorded cost per question | $0, Groq Free | Pending chatbot rerun |
| Average recorded cost per agent run | Not built | $0, Groq Free |
| Median agent response time | Not built | 21.287 seconds |
| Maximum agent response time | Not built | 23.022 seconds |
| Median/maximum chatbot response time | See original m5.csv | Pending rerun |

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

## Still required

- Golden-question rerun and Joshua's own grades/reasons.
- Classify actual system failures, fix the most common cause and rerun affected
  questions, preserving before/after evidence and commit references.
- Fill remaining comparison metrics from measured data and identify commits
  causing notable changes. Do not attribute an accuracy improvement to the
  mechanical-check correction or invent a Milestone 5 agent baseline.

## Human review of formal proposals

Joshua reviewed the four generated explanations locally. For A01 proposals
4–5 he confirmed the lighter-wind comparison was appropriate. For A02
proposals 6–7 he confirmed the factual comparison did not invent preferences
or an objectively better hunt. He asked why no preference was stated; after
clarification that none was supplied for that run, he said “got it, looks good.”
These are recorded human confirmations, not automatic proposal Accept actions
or a fresh numerical audit. Formal proposals remain pending unless reviewed
separately through their Accept/Reject controls. Original m6.csv is preserved.
