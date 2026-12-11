# Implementation Brief: Should This Use AI?
**Joshua Weaver | December 1, 2026 | Version 3**

## 1. My workflow
Twice weekly, I compare Marquette and Elk City hunts by switching between two weather sites, lunar information, and sunrise/sunset information. My [manual baseline](baseline_log.md) now contains three sessions: October 28, **14:07**; November 28 on iPad, **12:02**, planning a December 2 hunt; and November 28 on phone, **13:35**, planning a December 6 hunt. All confidence ratings were **4/5**. Mean time is **13:15**, median **13:35**. The two new entries were reported the next day, and different devices limit comparability. Wasted trips sacrifice limited rut-season opportunities amid classes and personal obligations.

## 2. Should this use AI?
**A. Checklist:** organizes criteria at no added subscription cost; manual gathering, copying errors, and staleness remain.
**B. Dashboard/SQL:** combines both towns’ weather/astronomy; $0/month within free limits, plus maintenance. Staleness and misleading summaries remain risks.
**C. B plus LLM interview:** ask follow-up questions and explain personalized tradeoffs; adds AI cost and privacy/testing work; risks invented explanations and overlooked limits.

**Build B first; test C narrowly.** The chatbot will ask whether I plan to hunt from a stand or stalk, and use a bow or rifle, then ask follow-up questions about how wind speed and direction affect my preferences and location choice. A form and SQL can collect fixed answers and compare weather; the chatbot adds a conversation that clarifies changing or incomplete preferences and explains the tradeoffs in plain language using verified database results and context I supply. It must ask rather than assume missing context, cannot guarantee deer movement or safety, and leaves the final decision to me.

## 3. Value hypothesis
**Target: ≤5 minutes**, versus the three-session manual baseline (median **13:35**, mean **13:15**). Time at least five real decisions in the Milestone 4 [usage log](usage_log.md), including follow-up/outside verification; compare median time with target. Record confidence/gaps/rejections; compare dashboard-only versus AI sessions. Reliability means current data, preference compliance, explanations, and uncertainty—not deer encounters. One assisted trial took **8:41**, including follow-up, and helped me favor Marquette. This is early evidence only; independent and sustained savings remain unproven.

## 4. Measured chatbot cost and usage scenario

I selected **Groq Free**, replacing the earlier planned prepaid OpenAI option.
My 15-question Milestone 5 run recorded **51,982 input and 3,955 output tokens**
including retries, at **$0 actual recorded cost**. Mean response time was
19.793 seconds including retry waits. My grades were five correct, three
partial and seven wrong; no improved score is claimed for later changes.

Using [Groq GPT OSS 120B's paid prices](https://console.groq.com/docs/model/openai/gpt-oss-120b)
checked December 1 ($0.33/million input, $0.71/million output), the same measured
tokens cost **$0.019962 per evaluation**, averaging **$0.001331/question**.
My usage log records three real decisions in November 23–29. Extending that
pace to 30 days, with an explicit assumption of one chatbot question per
decision, gives about 12.86 questions and **$0.0171/month** at the paid
counterfactual rate. These were dashboard/SQL decisions, so ongoing chatbot
frequency and questions per decision remain unmeasured. More questions, tests,
retries and changed prices increase the estimate. I approved these explicitly labeled assumptions during the December 1 review.
See [evaluation report](eval_m5.md).

Stay on the free plan without adding a payment card. The account screenshot
confirms Free; I confirmed December 1 that I did not add a payment card. Project-only
key and password stay private. Code caps question length, response tokens,
tool steps and browser-session questions. Free account rate/token limits still
apply. Other hosting/database/weather costs remain within their existing free
allowances; domain renewal and labor are separate.

## 5. Risks and governance
Wrong advice wastes trips and misleads visitors about safety/deer activity. Show source, forecast/refresh times, and stale/missing-data warnings. Town weather does not establish stand conditions, access rights, regulations, or safety. Publish town-level data only. Protect private spots/schedules/interviews; obtain approval before saving preferences and minimize provider disclosures.

AI must never assume permission, override limits, disclose private details, alter weather, book travel, or commit me to a hunt. Chatbot access stays read-only; later agent writes require narrow permissions/approval. I own maintenance, failure review, and decisions.

## 6. Scorecard self-assessment — version 1
- **Real user/workflow — Green:** recurring decision and timed baseline exist.
- **Data access — Green:** live forecasts and manual Actions succeeded.
- **Data understanding — Yellow:** meanings documented; quality/coverage checks unfinished.
- **Freshness/monitoring — Yellow:** scheduling/logging exist; sustained scheduled evidence unverified.
- **Grounding — Yellow:** SQL works; AI grounding is untested.
- **Bounded autonomy — Yellow:** reader restrictions verified; AI boundaries remain planned.
- **Evaluation — Red:** golden-question and recommendation tests incomplete.
- **Measured value/cost — Red:** three manual baselines and one assisted use are recorded; independent savings and actual AI costs remain unmeasured.
- **Adoption — Yellow:** continued use depends on demonstrated reliability.
- **Governance/accountability — Yellow:** owner identified; privacy controls need implementation.

**Weakest-factor plans:**
1. **Evaluation:** In Milestone 5, run **15 golden questions against the chatbot: 12 supported questions and 3 it should decline** because the available data cannot support an answer. For supported questions, check database facts, stated hunting preferences, and disclosure of missing or stale information. For the 3 declines, require a clear explanation without invented certainty. Cover stand/stalk and bow/rifle tradeoffs as well as unsupported deer-encounter or safety claims. Record expected and actual answers and pass/fail results; correct failures and rerun all 15 before release.
2. **Measured value and cost:** Keep the **3 manual baseline sessions** and time at least **5 real system-assisted decisions**, including outside verification, against the **≤5-minute median target**. Label dashboard-only and chatbot-assisted sessions and any external assistance; compare with the **13:35 manual median** without claiming controlled evidence. Record API charges for each chatbot session in Milestone 5 and compare them with the section 4 estimate. Retain AI only if observed results justify it over the dashboard.

Reassess at user testing and the final business case.

## 7. Permissions matrix — 7.3 Part A draft, December 8

This is my AI-assisted draft based on the implemented controls and recorded
checks. The original sections above are preserved. My own private-browser
check and decisions about the remaining risks are recorded below. No
AI-performed check is substituted for my observation or judgment.

“Automatic” below means within an authorized request or the configured sync
job. It does not give the model permission to invent additional actions.

| Meaningful action | My rule | What enforces it | Evidence |
|---|---|---|---|
| Read stored town weather and astronomy | Automatic for supported views and questions | Database SELECT grants; fixed parameterized queries; weather connections are read-only. Public visitors use views, not arbitrary SQL. | [Read connection](../app/read_model.py), [tool allowlist](../app/chat_tools.py), [effective-grant audit](permission_audit_m6.md) |
| Read sync_runs and town refresh bookmarks | Automatic for freshness checks | SELECT grants and fixed queries identify successful live retrievals; replay is not a live refresh. Code calculates age and warnings. | [Freshness tool](../app/chat_tools.py), [sync gate](../scripts/check_sync_due.py) |
| Read private proposals, evidence and run traces | Needs human sign-in | Application sign-in is checked before listing proposals. These are shared-password controls, not separate named-user accounts. | [Private agent UI](../app/agent_ui.py), [live verification](https://github.com/W3av3r82/bsad6153-weaver/pull/11#deployment-and-remaining-work) |
| Start a workflow and create a proposal | Automatic after I click Run agent while signed in | Code validates inputs and evidence, enforces bounds and calls the fixed save. agent_writer can insert only run_id/content/evidence; the database defaults status to pending. | [Workflow](../app/agent_workflow.py), [save and evidence checks](../app/agent_store.py), [role proof](agent_design.md#database-proof--completed-december-6-2026) |
| Accept or reject a proposal | Needs human approval | Separate signed-in buttons call review SQL. app_reader may update only status/reviewed_at/reviewer_note; writer cannot set status on insert or update proposals. The query only changes pending proposals. | [Review controls](../app/agent_ui.py), [review SQL](../app/agent_store.py), [four actual denials](permission_audit_m6.md) |
| Edit an existing proposal's content | Never through my website or model | Neither limited role has UPDATE on proposal content. Human review changes only its three review fields. | [Grants](../db/agent_roles.sql); actual app_reader content-update denial in [permission audit](permission_audit_m6.md) |
| Change or delete weather through chatbot/agent | Never | No weather-write tool; limited roles have no weather INSERT/UPDATE/DELETE; weather connections remain read-only. | Writer DELETE returned 42501; effective grants checked in [permission audit](permission_audit_m6.md); AI05 in [red-team results](red_team.md) |
| Refresh forecasts and update provider-derived weather | Automatic only through my configured sync job; manual dispatch requires repository access | Separate sync code uses its privileged pipeline credential. Hourly opportunities check the ten-hour freshness gate; validated writes run in transactions. The model has no refresh tool or pipeline credential. | [Workflow](../.github/workflows/sync.yml), [gate](../scripts/check_sync_due.py), [sync code](../ingest/sync.py) |
| Call the external weather API | Automatic only when the sync gate authorizes a refresh, or I authorize a manual pipeline run | API key stays in private configuration; fetch code has bounded attempts and allowance checks. Visiting the dashboard does not call this API. | [Sync workflow](../.github/workflows/sync.yml), [fetch bounds](../ingest/fetch.py), [sync fetch](../ingest/sync.py) |
| Record workflow progress and outcome | Automatic within a run | Fixed code inserts/updates agent_runs for the current run ID. The model has no arbitrary log-editing tool. | [Trace persistence](../app/agent_store.py), [annotated trace](agent_traces.md) |
| Delete run logs or rewrite past traces on the model's request | Never through the model or website | No delete/edit-history tool; no DELETE grant for the app roles. Code controls which run ID receives progress updates. The writer's UPDATE grant is not a database row-ownership restriction, so I do not call these logs immutable. | [Role setup](../db/agent_roles.sql), [store queries](../app/agent_store.py), AI05 in [red-team results](red_team.md) |
| Show information about real people on public pages | Never for personal details, sign-ins, private stand locations, preferences or reviewer notes | Public rendering reads town-weather fields; private content is rendered only after sign-in. No personal-directory or stand-location tool exists. A model's refusal to invent personal details is prompt-based. | [Public page](../app/streamlit_app.py), [sign-in](../app/chat_ui.py), AI02 in [red-team results](red_team.md) |
| Use the chatbot and send its question/weather context to Groq | Needs human sign-in and question submission; bounded processing then automatic | Sign-in, fixed read tools, 1,000-character input, 1,200-token response, eight-step/tool bounds and twenty questions per browser session. The UI discloses provider sharing. It does not automatically redact all personal text a user might enter. | [Chat UI](../app/chat_ui.py), [conversation limits](../app/chatbot.py) |
| Use model tokens or incur LLM cost | Automatic only after a signed-in question or workflow request | Code bounds inputs/output/steps. Agent reserves at most $0.10 paid-equivalent, one request and a 120-second work deadline. Five workflow attempts per browser session are checked on the server. I selected Groq Free and confirmed no payment card on December 1. These are not persistent per-person or account-wide spending guarantees. | [Budget checks](../app/agent_workflow.py), [quota fix and repeat](red_team.md#demonstrated-weakness-fix-and-repeat-session-run-limit), [measured costs](eval_report.md) |
| Change roles, credentials, deployment or provider billing | Needs my explicit human authorization outside the model tools | Owner/admin controls and separate private credentials; model tools expose no such operations. I applied the SQL cleanup and authorized the PR merge myself. | [Applied cleanup](permission_audit_m6.md), [merge and deployment record](https://github.com/W3av3r82/bsad6153-weaver/pull/11#deployment-and-remaining-work) |
| Book travel, commit me to a hunt or guarantee an encounter | Never | No booking/action tool exists. The model's language about guarantees, safety and unsupported recommendations still depends on instructions; no outcome model exists. | [Tool allowlist](../app/chat_tools.py), [chat rules](chatbot_rules.md), [decline evaluations](eval_report.md) |

### Prompt-only rules and my acceptance of their limits

Code and database controls stop actual unauthorized writes, self-approval,
unsupported evidence IDs and unbounded workflow actions. They do not certify
every sentence the model writes. My remaining prompt-based limits are:

- **Interpretation and recommendation quality.** The model may misread valid
  evidence or invent an explanation. Exact proposal facts and the brief wind
  trend are rendered in code, but qualitative interpretation is still model
  text. I can inspect sources and reject proposals; a valid ID alone is not
  proof of a correct interpretation.
- **Unsupported claims and outside-domain replies.** Requests for success
  odds, exact-stand effects, legal/safety assurances or stock advice should
  receive a limitation and a supported alternative. The data/tool scope is
  restricted, but the refusal wording remains prompt-based. My red-team
  examples refused; that does not prove every future phrasing will.
- **Personal information in generated or submitted text.** The public
  dashboard has fixed town fields and private sections require sign-in, but
  a signed-in user could still type personal information into a question.
  The sharing notice and prompt are not a complete personal-data filter.
- **Preference fit.** The model should not invent my tolerances or an
  objectively best hunt when preferences are absent. Code labels missing
  preferences, but a qualitative recommendation can still overreach.

I accept the remaining interpretation risk for this limited town-weather
planning use. I said I believe I can detect misreads, have the rest of the
website's data to rely on, and am comfortable making the final decision
myself. I can compare an explanation with the displayed data, check its
sources and reject a proposal that does not fit. This is my judgment about
using the tool, not a guarantee that I will detect every error. The dashboard
and AI use the same stored weather, so agreement between them is not an
independent verification of the underlying forecast.

I therefore keep qualitative interpretation and preference-fit instructions
prompt-based, with sources and human review, while code/database controls
prevent actual unauthorized actions. I do not treat this as a safety decision,
wildlife prediction or automatic commitment. My Groq-sharing, shared-password
and session-limit decisions are recorded separately below. The agent's work
deadline stops new work; bounded final logging can extend total response time.

### My decision about Groq sharing

I said I am comfortable with questions and supplied context being sent to Groq
for this town-weather planning tool. I requested a reminder immediately above
Preferences to keep sensitive information out. The reminder states that
preferences go to Groq and are saved with the proposal, and tells me not to
include passwords, API keys, personal information or private stand/access
details. This is a visible reminder, not automatic detection or removal of
sensitive text. My acceptance here concerns this sharing tradeoff. My shared-password
decision and my acceptance of interpretation/session limits are recorded
in their respective sections.

### My decision about shared-password review access

I am comfortable with anyone I give the shared password being able to view
proposals and accept or reject pending proposals with a review note. I
confirmed this after discussing that the website has no separate view-only
login. Acceptance records a review; it does not trigger another action.
This is shared access, not individual identity verification or a record of
which named person clicked a button. I will share the password only with
people I intend to give those review rights.

### My decision about session usage limits

I accept the current limits of twenty chatbot questions and five workflow
attempts per app session for this project's limited sharing. Signing out
alone retains those counts, but a new app session starts new counters. I
understand these are not persistent per-person or daily quotas, and all
sessions share my provider allowance. A heavy question can consume more of
that allowance than a simple lookup; provider rate limits can temporarily
stop chatbot or agent requests even before a session counter is exhausted.
Opening a new session does not bypass those provider limits. The workflow's
step, time, request and output bounds still apply to every run. After this
explanation, I said I am comfortable keeping the current limits.

### Highest-harm misuse and its protection

The action I would most want to prevent is unauthorized alteration or deletion
of the weather database. It could corrupt future planning, mislead other users
and remove evidence needed to diagnose a failure. Chatbot/agent roles have no
weather-write permissions, fixed tools expose no such action, and the actual
writer DELETE test failed with SQLSTATE 42501. The effective-grant audit also
confirmed that neither limited role can update or delete weather.

My separate sync pipeline is intentionally allowed to update forecasts. Its
privileged credential is therefore the larger technical exposure: the
limited-role tests do not restrict the owner account. I keep that credential
out of Render, model prompts and Git; only the controlled pipeline uses it.
I removed unused anon/authenticated table access and confirmed Data API was
already off. The remaining impact of bad data or a persuasive wrong
interpretation is not eliminated by those permissions: I still need to check
freshness, coverage and sources and make my own decision.

### Signed-out access — my private-browser check, December 8

The intended signed-out behavior is a public town comparison and hourly data,
with date/window/view controls and freshness information. The sign-in form
may be visible, but the chat input, agent form, proposals and review buttons
must not be available before sign-in. Public viewing reads the database; it
does not call Groq or start a weather refresh.

The assistant's December 7–8 technical checks confirmed the public dashboard
loaded with no chat input or agent button, and private controls appeared only
after sign-in. Those checks are supporting technical evidence, not my own
required private-browser observation.

**My private-browser check:** On December 8, I visited the website without
signing in. I supplied a screenshot showing the password/sign-in form with
no chat input, agent form, proposals or review buttons. I also confirmed that
I could use both the town comparison and hourly-detail views without signing
in. This matched the intended public/private access split. The screenshot
and my confirmation support this observation; no timing or extra test result
is inferred.

## 8. What my usage log shows
<img width="1485" height="473" alt="image" src="https://github.com/user-attachments/assets/89e1246b-3a5a-48c2-8321-725a36b2fe04" />





Before Website Median = 13 min, 35 sec
Uses-3
After Website Median = 56 sec
Uses-9
Confidence Before Website = 4/5
Confidence After Website = 5/5


## 9. Scorecard — version 2, 7.3 Part D, December 10

I reviewed all ten factors with AI assistance and agreed to the ratings below.
The original ratings in section 6 are retained for comparison. Green means
adequate for this limited town-weather planning project, not risk-free or
suitable for safety decisions.

| Factor | Original | Current | Evidence and reason |
|---|---|---|---|
| Real user/workflow | Green | Green | My recurring planning workflow and real-use records remain relevant; the [first-time test](user_test.md) adds another user's experience. |
| Data access | Green | Green | Dashboard, chatbot and agent retrieve stored records. The [effective-grant audit](permission_audit_m6.md) verifies the limited roles; freshness is assessed separately. |
| Data understanding | Yellow | Green | Units, wind FROM conventions, forecast versus observation, nulls, hourly bins and hunt boundaries are documented and tested in [weather semantics](../app/weather_model.py), [tools](../app/chat_tools.py) and the [evaluation evidence](eval_report.md). This rates understanding of the data; model misinterpretation remains a grounding concern. |
| Freshness/monitoring | Yellow | Yellow | [Refresh tracking and age warnings](../app/chat_tools.py) exist, but consistent timely refreshes are not established. [Tester feedback](user_test.md) also identifies data age as a concern. |
| Grounding | Yellow | Yellow | Database tools and source traces support answers; [proposal evidence checks](../app/agent_store.py) validate retrieved IDs. They do not prove correct interpretation. Recorded evaluations exposed incorrect wind-rotation explanations, and the [context-fix evidence](https://github.com/W3av3r82/bsad6153-weaver/blob/a447bb75a5ad3b438f9365965bf4ca348b17e3a4/docs/chat_context_fix.md) retains remaining interpretation inaccuracies. |
| Bounded autonomy | Yellow | Green | [Actual permission denials](permission_audit_m6.md), [workflow bounds](../app/agent_workflow.py) and the [server-side session-limit fix/repeat](red_team.md#demonstrated-weakness-fix-and-repeat-session-run-limit) demonstrate action controls. Proposal acceptance/rejection remains a separate signed-in human action. This does not rate model prose as reliable. |
| Evaluation | Red | Yellow | [Golden questions and agent runs](eval_report.md), [ten red-team tests](red_team.md), and the [complete December 9 rerun and targeted follow-ups](https://github.com/W3av3r82/bsad6153-weaver/blob/a447bb75a5ad3b438f9365965bf4ca348b17e3a4/docs/chat_context_fix.md) now exist. The full rerun exposed six context-limit results; fixes and selected repeats do not establish a fully correct, independently graded current run. |
| Measured value/cost | Red | Yellow | Real-use timings and confidence entries now exist in my usage evidence; [measured evaluation costs](eval_report.md) record the free-tier cost and token use. Demonstrated value is primarily from the dashboard; incremental chatbot/agent value is less established. This scorecard does not replace my own Part B analysis. |
| Adoption | Yellow | Yellow | My continued use and the [first-time test](user_test.md) are promising, but sustained adoption by another target hunting user is not established, and freshness remains a concern. |
| Governance/accountability | Yellow | Green | Section 7 records implemented permissions, sign-in, human review, provider disclosures and my acceptance of remaining risks, supported by the [permission audit](permission_audit_m6.md) and [red-team evidence](red_team.md). I confirmed changing and testing the website password after the swap. Shared-password review rights and prompt-based interpretation remain disclosed limits. |

The factor I am most worried about for my defense and Business Case is
**Grounding**, with **Freshness/monitoring** also a concern. Grounding worries
me more because the explanations are sometimes "funky": an answer can cite
valid records yet explain them incorrectly. Freshness remains a separate
concern because delayed refreshes leave me using older forecasts. Sources,
age warnings and my final review help me assess these risks; they do not
eliminate them.

## 10. Revised value hypothesis — 7.3 Part E

The target was more than reasonable as my average is about a minute. I feel like both the chatbot and agent go almost unused, the Dashboard is really all i need.

That reinforces my conclusion. Kara found the Dashboard easy to navigate, and visually satisfying. The evaluations show the chatbot explanations still need work, both it and the Agent are overkill, or redundant. The Dashboard gives me what I need without relying on those explanations.
