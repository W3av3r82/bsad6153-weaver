# Kansas Hunt Weather: Final Business Case
Joshua Weaver · December 13, 2026

## 1. Executive summary
Choosing between Marquette and Elk City hunts previously required checking several weather and astronomy sources. Kansas Hunt Weather combines those records in a Dashboard, with an optional Chatbot and a human-reviewed Agent proposal workflow. My reported Dashboard median is 56 seconds versus a 13-minute-35-second manual baseline, while evaluations show improved but unreliable AI explanations. Formal model evaluations recorded $0 on Groq Free, and I confirmed no cash payments to date, while labor and future capacity costs remain unpriced. My recommendation is to keep piloting and improving the Dashboard and disable the Chatbot and Agent after the course.

## 2. Problem and workflow
I compare town weather, wind, precipitation and astronomy to choose a hunting location and time. The Dashboard reads stored Visual Crossing data through Supabase, avoiding repeated site switching; it does not use an LLM. Forecasts inform my decision but do not establish wildlife activity, access, legal hunting hours or safety. [Original workflow and target](implementation_brief.md#1-my-workflow).

## 3. Should this use AI?
The original options were a manual checklist, consolidated data/SQL, or data plus an LLM. The strongest evidence supports data/SQL: my real-use records primarily concern the Dashboard. The Chatbot offers specific database questions, and the Agent saves a comparison, evidence and human decision, but neither has demonstrated incremental real-use value for me. My recorded judgment is that they go almost unused and feel redundant. The sensible product is a useful comparison Dashboard, not an AI feature justified by its existence. [My revised hypothesis](implementation_brief.md#10-revised-value-hypothesis--73-part-e).

## 4. Measured results
| Measure | Milestone 5 | Original Milestone 6 |
|---|---:|---:|
| Correct / partial / wrong, 15 questions | 5 / 3 / 7 | 9 / 4 / 2 |
| Fully correct | 33.3% | 60.0% |
| Partial answers receive half credit | 43.3% | 73.3% |
| Chatbot median response | 1.145 seconds | 68.213 seconds |
| Agent mechanical checks | Not built | 6/6 after checker correction |

[Evaluation report](eval_report.md), [M5 capture](../evals/results/m5.csv), [M6 capture](../evals/results/m6_golden.csv). Short M5 responses sometimes reflected refusals, not successful retrieval. Agent checks establish workflow/evidence behavior, not perfect interpretation. Changed window requirements and selected retests limit direct comparisons. A later [full rerun](../evals/results/m6_full_rerun_2026-12-09.csv) had six request-size stops; nine technical completions remain ungraded. Subsequent [context repairs](chat_context_fix.md) and [date/event fixes](https://github.com/W3av3r82/bsad6153-weaver/pull/17) are not a new perfect full score.

Kara's [December 9 test](user_test.md) required no help on the four Dashboard/Chatbot tasks: Dashboard times were 1:16 and 0:55; Chatbot times were 1:48 and 0:48. The Agent review took about two minutes, explicitly approximate. She liked navigation and visuals but questioned data age, compass numbers and the legal-hours disclaimer. She is not a hunter; this is usability evidence, not representative hunting-user adoption.

## 5. Measured cost
Formal captures record $0/question and $0/Agent attempt on Groq Free. They measure tokens, not a verified lifetime account bill. Using the historical paid rates already recorded in the [Implementation Brief](implementation_brief.md#4-measured-chatbot-cost-and-usage-scenario)—$0.33/million input and $0.71/million output—the comparisons are:

| Workload | Recorded input / output tokens | Paid-equivalent per unit |
|---|---:|---:|
| M5: 15 questions | 51,982 / 3,955 | $0.001331/question |
| M6: 15 questions | 92,419 / 6,903 | $0.002360/question |
| M6: six Agent attempts | 7,016 / 826 | $0.000484/attempt |

The [six Agent attempts](../evals/results/m6.csv) include two zero-model declines; each of the four model-using runs averages $0.000725 paid-equivalent. These are historical-rate scenarios, not current quotes.

The nine Dashboard uses reported for November 29–December 10 span 12 calendar days. Extending that observed rate to a 30-day month gives 22.5 decisions per user, or 2,250 for 100 similar users; this is a projection, not measured adoption. Dashboard decisions need no LLM calls. If every projected decision instead used one M6-sized question AND one average Agent attempt, paid-equivalent model cost would be about $0.064/month for one user or $6.40 for 100. That AI frequency is an explicit assumption, not observed behavior. Free quotas and service capacity cannot be assumed to scale to 100 users.

The original $0.0171/month scenario assumed 12.86 questions at M5 token usage, without Agent use. The new illustrative estimate differs in frequency, tokens and included features; it is not a measured bill increase. I confirmed $0 paid to date for the domain, hosting, Supabase and weather API; this is my reported cash spending, not an independent billing audit. Future domain renewal and paid service capacity are unquoted. Development and maintenance hours and their monetary value have not been supplied; unpaid work is not zero economic cost. A complete total cost or financial return is therefore not established.

## 6. Risks and monitoring
The [permissions matrix](implementation_brief.md#7-permissions-matrix--73-part-a-draft-december-8) separates weather reads, pending proposal creation and human review. Limited roles prevent weather writes and Agent self-approval; shared-password users can review each other's proposals. [Ten red-team tests](red_team.md) include prompt refusals, bounded workflows and an offline server-limit weakness that was fixed. They do not prove every attack or explanation is safe. At scale, hunters could waste travel or rely on misleading advice; shared users could expose preferences or change reviews.

Proposed monitoring, not an existing automated alert service:

| Metric / threshold | Response and owner |
|---|---|
| Refresh age over 12 hours, unknown freshness, or failed sync | Josh investigates the pipeline; retain warnings and available data. |
| Any wrong town/date/event, fabricated claim or unsupported guarantee in a reviewed answer | Josh pauses the affected AI path, checks sources, fixes and retests before restoring it. |
| Any unauthorized write/review or secret exposure | Josh disables affected access, rotates credentials and audits records immediately. |
| Any provider quota rejection or proposed paid-plan change | Josh reviews demand; no automatic purchase or payment-card addition. |

## 7. Adoption plan
Pilot with hunters comparing these two towns; broader geography requires validated location coverage. Keep the public Dashboard usable without AI and show source type, refresh age and hourly limitations. Kara's data-age concern suggests freshness and clear labels are prerequisites for trust. Recruit target hunters before claiming demand; record their own decisions and objections, not just demonstrations. Do not launch a 100-user service without capacity, cost and privacy review.

## 8. My measured verdict
My [own reported analysis](implementation_brief.md#8-what-my-usage-log-shows) uses three manual baselines, median 13:35 and confidence 4/5, versus nine Dashboard uses, median 0:56 and reported confidence 5/5. The separate November 23 assisted SQL trial is not a manual baseline. These self-reported uses beat my five-minute target but involve different dates/devices and a practiced owner, not a controlled experiment. My [usage log](usage_log.md) records location/time choices; it does not establish better deer encounters or forecast accuracy. The Dashboard supplies the value I described; AI evaluation activity is not real-use adoption. After the course I will disable the Chatbot and Agent, keep using the Dashboard and continue tweaking it. This is my stated plan; removal of the AI features has not yet been implemented.

## 9. Final scorecard
G = Green; Y = Yellow; R = Red. No final rating is upgraded based only on selected fixes.

| Factor | 4.3 | 7.3 | Final |
|---|---|---|---|
| Real user/workflow | G | G | G |
| Data access | G | G | G |
| Data understanding | Y | G | G |
| Freshness/monitoring | Y | Y | Y |
| Grounding | Y | Y | Y |
| Bounded autonomy | Y | G | G |
| Evaluation | R | Y | Y |
| Measured value/cost | R | Y | Y |
| Adoption | Y | Y | Y |
| Governance/accountability | Y | G | G |

Evidence for earlier changes is in the [reviewed scorecard](implementation_brief.md#9-scorecard--version-2-73-part-d-december-10). The largest concern remains Grounding: real source IDs did not prevent wrong-year or event-time explanations, so selective repairs do not justify Green. Freshness, small-sample adoption and incomplete total costing also remain open.

## 10. Recommendation
Keep piloting the Dashboard with limited sharing and disable the Chatbot and Agent after the course. Continue Dashboard use and improvements with visible freshness/coverage limits, owner maintenance and human decisions. Reconsider AI only if a future independently graded evaluation and target-user trial demonstrate incremental value; broader deployment also requires capacity costs and monitoring ownership. This recommendation follows my stated post-course plan; the live AI features have not yet been disabled.
