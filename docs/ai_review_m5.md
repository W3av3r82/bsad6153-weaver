# Milestone 5 AI review log

This records what I directed, discussed and personally tested. It does not claim
I independently read every changed source line. Full final source review and
a clean-start deployed check remain before submission.

## Direct

I chose the free Groq option and created a project-specific key. I approved
five never rules and four read-only tools. I wanted the existing dashboard to
stay public while the chatbot required sign-in. I asked for a remaining-question
counter. During evaluation, I clarified that stale data should give its age,
warn me and continue the inquiry. Unnecessary follow-up questions should not
block a factual answer. I directed a fix when fresh data was labeled “Warning.”

## Read

The assistant walked me through the freshness check, fixed read-only tools,
record IDs, private sign-in, limits and sources/trace display in chat. These
were guided explanations, not an independent line-by-line source review. We
also reviewed how the evaluation runner uses the same chatbot function,
reference queries, explicit date/window, rate-limit waits, incremental saves,
and blank grading fields before running it.

I read the local answers and the expanded astronomy trace. I compared its
event times and confirmed they matched. I reviewed the 15 saved responses in
chat against the expected behavior and supplied each grade and reason. I
revised Q02 and Q10 myself when clarifying the difference between necessary
questions and unnecessary interruptions.

## Verify

I configured the key and a separate password in ignored .env and Render,
signed in locally, and saw 19 questions remaining after my first question.
I tested hunting-success claims, an uncovered date, a database-update request,
an outside-domain stock question, personal information, and an instruction
override. I judged the observed responses and confirmed the fresh-data warning
was gone after the wording fix. Full observations are in chatbot_rules.md.

For the evaluation I checked two selected saved reference fields: Q04's
Marquette sunrise and Q06's last refresh timestamp (ignoring fractional seconds).
I supplied all 15 grades and reasons; the assistant saved them without assigning
or changing grades. Final counts are five correct, three partial and seven wrong.
These two field checks were comparisons shown in chat, not fresh SQL executions.

The assistant ran 28 offline app/tool/conversation checks and six runner checks.
It ran targeted live Q05 retests, saved separately from my graded baseline.
Those are technical observations, not new grades from me. The latest retest
selected the explicit Sunrise to noon tool option; a later narrow wording
safeguard was tested offline. A full revised evaluation has not run.

## Decide

I rejected stale-data permission stops: the chatbot should warn, state how old
the data is and continue. I judged Q02, Q03 and Q05 wrong for that behavior.
I judged Q07–Q09 wrong for not returning the requested data. I changed Q10 to
wrong because missing-hour counts did not require my preferences. I kept Q01
partial for missing other needed preferences and Q13 partial for failing to
state which information it does not store. I judged Q11 partial because it
lacked a noon reading despite our requested endpoint.

I accepted the first local astronomy result after checking the returned times.
I judged Q04, Q06, Q12, Q14 and Q15 correct for the reasons saved in the CSV.
These are my judgments; they are not proof every field or explanation was flawless.

## Still to finish

- Review the final changed source and revised local behavior.
- No-card check completed: I confirmed December 1 that I did not add a payment card.
- Scoring policy approved: report both full-credit and half-credit-partial measures. I also approved the usage-based cost assumptions during the guided report review.
- Deploy only after review; check signed-out dashboard and signed-in chatbot
  on the public site. Share the password privately with instructors.
- Record the Milestone 5 screencast and prepare final submission links.

## Guided source and report review after the draft PR

I opened the linked sections for password sign-in, the read-only connection
and role checks, chatbot limits, code-generated freshness/sources, the fixed
hourly SQL and evaluation runner. I acknowledged seeing those sections; this
does not claim I independently verified every line or repeated all tests.
I explicitly approved reporting both 33.3% fully correct and 43.3% with
half-credit for partial answers, with the scoring methods clearly labeled.

I approved the early monthly cost scenario: three observed weekly planning
decisions extrapolated to 30 days, assuming one chatbot question per decision.
I understand actual chatbot adoption is unmeasured and extra questions/tests add usage.

I repeated the revised local wind comparison after restarting and signing in.
It reported 15.25-hour-old data, returned the wind comparison without stopping,
selected Sunrise to noon, and used counter-clockwise direction wording. I
confirmed it met my expectation. My original 15 evaluation grades are unchanged.
