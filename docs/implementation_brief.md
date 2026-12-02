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