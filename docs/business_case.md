# Kansas Hunt Weather: Final Business Case
Joshua Weaver · December 13, 2026

## 1. Executive summary
I built this project because comparing Marquette and Elk City meant switching between weather and astronomy sites. The website puts that information in one Dashboard, with a Chatbot for questions and an Agent that saves comparisons for my review. My reported median decision time fell from 13 minutes, 35 seconds to 56 seconds, but the AI explanations still need a heck of a lot of work and continually find ways to surprise me in unhappy ways. I have paid nothing so far, although my time and future service costs would still need to be accounted for. I recommend keeping and improving the Dashboard and disabling the Chatbot and Agent after the course unless future improvements can create value.

## 2. Problem and workflow
I use wind, temperature, rain and astronomy to decide where and when to hunt. The Dashboard gives me both towns up front with limited input, instead of making me gather the information from several sites. It reads stored Visual Crossing weather from Supabase without using an LLM. The weather helps me plan; it cannot tell me whether I will encounter deer or whether a hunt is legal or safe. [Original workflow and target](implementation_brief.md#1-my-workflow).

## 3. Should this use AI?
I originally considered a manual checklist, a data/SQL Dashboard, and adding an LLM. My actual use makes the choice pretty clear: the Dashboard is really all I need. The Chatbot can answer specific questions, and the Agent can save a comparison and my review, but both go almost unused due to their spotty performance. Their explanations sometimes add another thing for me to check. I would not keep those features just because I spent time building them. [My revised hypothesis](implementation_brief.md#10-revised-value-hypothesis--73-part-e).

## 4. Measured results
| Measure | Milestone 5 | Original Milestone 6 |
|---|---:|---:|
| Correct / partial / wrong, 15 questions | 5 / 3 / 7 | 9 / 4 / 2 |
| Fully correct | 33.3% | 60.0% |
| Partial answers receive half credit | 43.3% | 73.3% |
| Chatbot median response | 1.145 seconds | 68.213 seconds |
| Agent mechanical checks | Not built | 6/6 after checker correction |

[Evaluation report](eval_report.md), [M5 capture](../evals/results/m5.csv), [M6 capture](../evals/results/m6_golden.csv). Some fast M5 answers were refusals, so faster did not necessarily mean useful. The Agent checks show that the workflow and evidence checks worked, not that every explanation was right. I also changed some window requirements, so the comparisons have limits. A later [full rerun](../evals/results/m6_full_rerun_2026-12-09.csv) had six request-size stops; nine technical completions remain ungraded. Subsequent [context repairs](chat_context_fix.md) and [date/event fixes](https://github.com/W3av3r82/bsad6153-weaver/pull/17) are not a new perfect full score.

Kara's [December 9 test](user_test.md) required no help on the four Dashboard/Chatbot tasks: Dashboard times were 1:16 and 0:55; Chatbot times were 1:48 and 0:48. The Agent review took about two minutes; I stopped watching the timer, so that is approximate. She liked the navigation and visuals but questioned data age, compass numbers and the legal-hours disclaimer. Kara does not hunt. Her feedback tells me about ease of use, not whether other hunters will adopt it.

## 5. Measured cost
My saved evaluations recorded $0 per question and Agent attempt on Groq Free. Those files record token use and model cost; they are not a complete account billing history. Using the historical paid rates already recorded in the [Implementation Brief](implementation_brief.md#4-measured-chatbot-cost-and-usage-scenario)—$0.33/million input and $0.71/million output—the comparisons are:

| Workload | Recorded input / output tokens | Paid-equivalent per unit |
|---|---:|---:|
| M5: 15 questions | 51,982 / 3,955 | $0.001331/question |
| M6: 15 questions | 92,419 / 6,903 | $0.002360/question |
| M6: six Agent attempts | 7,016 / 826 | $0.000484/attempt |

The [six Agent attempts](../evals/results/m6.csv) include two zero-model declines; each of the four model-using runs averages $0.000725 paid-equivalent. These are historical-rate scenarios, not current quotes.

The nine Dashboard uses reported for November 29–December 10 span 12 calendar days. Extending that observed rate to a 30-day month gives 22.5 decisions per user, or 2,250 for 100 similar users; this is a projection, not measured adoption. Dashboard decisions need no LLM calls. If every projected decision instead used one M6-sized question AND one average Agent attempt, paid-equivalent model cost would be about $0.064/month for one user or $6.40 for 100. That AI frequency is an explicit assumption, not observed behavior. Free quotas and service capacity cannot be assumed to scale to 100 users.

The original $0.0171/month scenario assumed 12.86 questions at M5 token usage, without Agent use. The new illustrative estimate differs in frequency, tokens and included features; it is not a measured bill increase. I have paid $0 so far for the domain, hosting, Supabase and weather API. That is what I have reported, not an independent billing audit. I do not have quotes for future renewal or paid capacity. My development and maintenance hours have not been supplied or priced, so I cannot honestly claim a complete project cost or financial return.

## 6. Risks and monitoring
The [permissions matrix](implementation_brief.md#7-permissions-matrix--73-part-a-draft-december-8) separates weather reads, pending proposal creation and human review. Limited roles prevent weather writes and Agent self-approval, unlike PocketOS; shared-password users can review each other's proposals. [Ten red-team tests](red_team.md) include prompt refusals, bounded workflows and an offline server-limit weakness that was fixed. I do not take those tests as proof that every attack is blocked. Bad advice could waste a hunter's trip or mislead them about conditions. Shared access also means users could expose preferences or change proposal reviews.

Proposed monitoring, not an existing automated alert service:

| Metric / threshold | Response and owner |
|---|---|
| Refresh age over 12 hours, unknown freshness, or failed sync | I investigate the pipeline; retain warnings and available data. |
| Any wrong town/date/event, fabricated claim or unsupported guarantee in a reviewed answer | I pause the affected AI path, checks sources, fixes and retests before restoring it. |
| Any unauthorized write/review or secret exposure | I disable affected access, rotates credentials and audits records immediately. |
| Any provider quota rejection or proposed paid-plan change | I review demand; no automatic purchase or payment-card addition. |

## 7. Adoption plan
I would start with a small group of hunters comparing these two towns. I would keep the Dashboard public and make the forecast labels, refresh age and limits clear. Kara's concern about old weather is a good reason to improve freshness before inviting more users. I would watch target hunters use it for their own decisions before claiming demand. Adding locations or reaching 100 users would require checks on coverage, capacity, cost and privacy. I would also design an after-action report to compare with actual hunts for verification and feedback.

## 8. My measured verdict
My [own reported analysis](implementation_brief.md#8-what-my-usage-log-shows) uses three manual baselines, median 13:35 and confidence 4/5, versus nine Dashboard uses, median 0:56 and reported confidence 5/5. The separate November 23 assisted SQL trial is not a manual baseline. That beat my five-minute target. Still, I built the website and know how to use it; these were different decisions on different dates and devices, not a controlled experiment. My [usage log](usage_log.md) records location/time choices; it does not establish better deer encounters or forecast accuracy. The Dashboard gives me the value I wanted. Running AI tests does not mean I found the AI useful for real decisions. After the course I will disable the Chatbot and Agent, keep using the Dashboard and continue tweaking it. This is my stated plan; removal of the AI features has not yet been implemented.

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

Evidence for earlier changes is in the [reviewed scorecard](implementation_brief.md#9-scorecard--version-2-73-part-d-december-10). Grounding still worries me most because the explanations are sometimes funky. The AI could cite real records and still get a year or event time wrong. Fixing individual examples does not justify Green. Freshness, limited adoption evidence and incomplete costing also remain concerns.

## 10. Recommendation
I will keep using and tweaking the Dashboard and disable the Chatbot and Agent after the course. For anyone deciding whether to fund this, I recommend a limited Dashboard pilot, not a wider AI rollout. I would reconsider AI only if it demonstrates extra value for real users and passes a current, independently graded evaluation. Any larger rollout also needs operating-cost estimates and someone responsible for monitoring. Disabling the AI features is my plan; it has not been done yet.
