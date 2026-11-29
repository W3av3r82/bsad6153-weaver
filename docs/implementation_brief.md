# Implementation Brief: Should This Use AI?
**Joshua Weaver | November 29, 2026 | Version 2**

## 1. My workflow
Twice weekly, I compare Marquette and Elk City hunts by switching between two weather sites, lunar information, and sunrise/sunset information. My [manual baseline](baseline_log.md) now contains three sessions: October 28, **14:07**; November 28 on iPad, **12:02**, planning a December 2 hunt; and November 28 on phone, **13:35**, planning a December 6 hunt. All confidence ratings were **4/5**. Mean time is **13:15**, median **13:35**. The two new entries were reported the next day, and different devices limit comparability. Wasted trips sacrifice limited rut-season opportunities amid classes and personal obligations.

## 2. Should this use AI?
**A. Checklist:** organizes criteria at no added subscription cost; manual gathering, copying errors, and staleness remain.
**B. Dashboard/SQL:** combines both towns’ weather/astronomy; $0/month within free limits, plus maintenance. Staleness and misleading summaries remain risks.
**C. B plus LLM interview:** ask follow-up questions and explain personalized tradeoffs; adds AI cost and privacy/testing work; risks invented explanations and overlooked limits.

**Build B first; test C narrowly.** The chatbot will ask whether I plan to hunt from a stand or stalk, and use a bow or rifle, then ask follow-up questions about how wind speed and direction affect my preferences and location choice. A form and SQL can collect fixed answers and compare weather; the chatbot adds a conversation that clarifies changing or incomplete preferences and explains the tradeoffs in plain language using verified database results and context I supply. It must ask rather than assume missing context, cannot guarantee deer movement or safety, and leaves the final decision to me.

## 3. Value hypothesis
**Target: ≤5 minutes**, versus the three-session manual baseline (median **13:35**, mean **13:15**). Time at least five real decisions in the Milestone 4 [usage log](usage_log.md), including follow-up/outside verification; compare median time with target. Record confidence/gaps/rejections; compare dashboard-only versus AI sessions. Reliability means current data, preference compliance, explanations, and uncertainty—not deer encounters. One assisted trial took **8:41**, including follow-up, and helped me favor Marquette. This is early evidence only; independent and sustained savings remain unproven.

## 4. Early cost estimate
Assume nine sessions/month × 20 AI responses, averaging 4,000 input and 1,000 billed output tokens/response, including billed reasoning. GPT-6.1 Terra [pricing](https://developers.openai.com/api/docs/models/gpt-6.1-terra): $1/million input and $5/million output, or **$0.009/response; $1.62/month**. History, retries, tests, and visitors add cost.

Budget **$0/month each**, within limits: [Supabase](https://supabase.com/pricing), standard public-repository [Actions](https://docs.github.com/en/billing/concepts/product-billing/github-actions), [Render Free](https://render.com/docs/free) (sleeps idle), and [Visual Crossing](https://www.visualcrossing.com/resources/documentation/what-can-i-do-with-the-visual-crossing-weather-free-plan/) (normally four forecast units/day versus my verified 1,000/day). Excludes labor/taxes/domain/subscriptions; prices checked November 17, 2026.

Before Milestone 5: **$20 prepaid OpenAI credit, auto-reload off**, a $20 [hard limit](https://developers.openai.com/api/docs/guides/spend-limits), and an app cutoff below $20 for in-flight headroom. Controls remain planned; enforcement can lag. Limit requests; at cutoff, pause AI, retain dashboard. Measure costs in Milestone 5. Credit is separate from ChatGPT subscriptions.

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