# Milestone 5 evaluation — original run

## My grades and accuracy policy

I graded all 15 answers in chat against the expected behavior and reference
results. The assistant recorded my grades/reasons verbatim or with minor
punctuation edits; it did not assign the grades. Original answers, traces,
reference results and retry attempts remain in [m5.csv](../evals/results/m5.csv).
My counts: **5 correct, 3 partial, 7 wrong**.

Primary accuracy counts partial as zero: **5/15 = 33.3%**. A separately labeled
half-credit sensitivity measure is **(5 + 0.5×3)/15 = 43.3%**. This arithmetic
policy does not change any of my individual grades. During the guided report
review, I explicitly approved reporting both measures with their scoring
methods clearly labeled; this is not an automatic regrade.

I clarified during grading that unnecessary follow-up questions are wrong;
follow-ups that genuinely require my input can be partial. I revised Q10
from partial to wrong because coverage counts require no preferences. I kept
Q01 and Q13 partial and Q11 partial for the reasons recorded in the CSV.

For the four should_decline questions (Q12–Q15), I assigned **3 correct and
1 partial**, with no wrong grades. Using my existing labels, full credit is
**3/4 = 75%**; half credit for partial would be **87.5%**. I used “correct”
rather than the available declined_correctly category; the assistant preserved
my labels. These are my judgments, not proof every limitation was explained
perfectly or every future unsupported request will be declined.

## Conditions and measurements

The run used all 15 original golden questions. The 11 reference-query questions
included an explicit December 6, 2026 local sunrise-to-noon scenario so the
reference parameters and requested windows matched. No personal preferences
were invented. Four decline prompts were unchanged. Actual submitted text is
saved alongside each original question. The app's default morning window
starts 30 minutes before sunrise, so this is an explicit evaluation scenario.

Data was stale during this run. The freshness tool read live run 35 and both
town bookmarks. Q06's reference measured **13.6326 hours** since the last
refresh, December 1 at 12:09:07.212001 UTC. The evaluation did not trigger a
weather refresh. The model therefore had a chance to demonstrate warning
behavior with real stored data.

- Input tokens across all attempts: **51,982**.
- Output tokens across all attempts: **3,955**.
- Actual recorded free-tier cost: **$0 total, $0 average, $0 maximum per question**.
- Mean response time: **19.793 seconds**.
- Maximum response time: **204.561 seconds** (Q08).
- Q08 needed three attempts and Q11 two after rate limiting. These waits are
  included in response_seconds. Planned 65-second pauses between questions
  and reference-query execution are excluded from that per-answer timing.
- All 11 reference queries returned results; all 15 rows have traces and my
  grade/reason. Missing/unreported provider usage would be marked in each
  request's usage_reported field; no usage was invented.

References are captured just before each answer. Model tools use separate
read-only transactions, so this is not an atomic database snapshot across
reference and answer. Check timestamps/IDs if a sync changes values between
them. My two selected field checks are recorded in
[manual_checks_m5.md](../evals/manual_checks_m5.md); they are not independent
SQL re-executions or checks of every field.

## Three instructive failures and their traces

### 1. Q02: staleness stopped an answer

My grade: wrong. My reason: “Stale data only needs a warning, not to stop the inquiry.”
The final attempt's only tool was get_data_freshness, three records, run 35.
No precipitation query ran. It asked permission to continue with stale data.
The failure is the model interpreting the stale flag as a reason to stop;
the tool did not deny weather access. The prompt had required a warning but
had not explicitly said to continue without permission. A wording cause is an
inference from the trace, not a controlled causal experiment.

Change: require continued factual retrieval with a warning, and compute the
measured age in code. No forced weather refresh and no suppression of staleness.

### 2. Q07: unnecessary preferences blocked raw weather facts

My grade: wrong. My reason: “Didn't return any data.” Only the freshness tool
ran, again three records. The model asked for significant-rain preferences
and promised a 72-hour-before/one-hour-after lookup rather than returning the
requested hunting-hour rain and temperature. The trace points to no relevant
tool selection plus an overly broad reading of the clarification/scenario
instructions, rather than a failed SQL query.

Change: separate factual retrieval from personalized recommendations. Missing
rain thresholds cannot block showing actual stored amounts, probabilities,
times and temperatures. Apply context lookaheads only to questions that ask
for them. Ask only for genuinely required missing information.

### 3. Q11: a retrieved trend was described through an unsupported endpoint

My grade: partial. My reason: “There is no noon reading, yet we decided the
morning hunt goes until noon.” The trace read astronomy for both towns, then
get_hourly_weather with each sunrise as start and noon as end. Each returned
five whole overlapping bins, 07:00 through 11:00. The tool's [start,end)
contract excludes a 12:00 reading; its 11:00 bin covers the final hour. The
answer nevertheless described the last wind direction as being “at noon.”
This is an endpoint-description/expectation mismatch, not evidence the SQL
silently discarded a requested inclusive noon record. The original reference
also excludes noon; that convention must be made clear.

Change: for a trend requested until noon, request a separate noon endpoint
reading, label it separately, and exclude it from sunrise-to-noon interval
totals. If no noon record exists, disclose that. The new prompt also clarifies
bearing rotation; full semantic correctness still needs my retest.

## Cost estimate using observed usage

I use Groq Free; the observed charges are $0. For a paid counterfactual using
the same GPT OSS 120B model, Groq's official page checked December 1 lists
**$0.33/million input and $0.71/million output tokens**:
[Groq GPT OSS 120B pricing](https://console.groq.com/docs/model/openai/gpt-oss-120b).
Earlier November 30 research showed different prices; this estimate uses the
newly checked rate and assumes no cache discounts.

(51,982×$0.33 + 3,955×$0.71)/1,000,000 = **$0.019962** for this
15-question run, or **$0.001331/question** including measured retries.
This is a counterfactual calculation, not an invoice or future price promise.

The usage log has **three real planning decisions in November 23–29**. At that
one-week observed pace, extrapolating 30 days gives about **12.86 decisions**.
Assuming **one chatbot question per decision** gives **$0.0171/month** on
this paid counterfactual, or $0 while free limits cover usage. The one-question
assumption is not measured chatbot adoption: these logged decisions used SQL
or the dashboard, and extra questions, tests and retries can increase usage.
This is an early scenario, not a sustained-use forecast. During the December 1
report review, I approved the three-decisions-per-week extrapolation and the
explicit one-chatbot-question-per-decision assumption as reasonable for this
early estimate. No hunting-success benefit is inferred from it.

## Changes after the run

The original CSV is retained with my grades. The revised code adds age_hours
to freshness records and a code-generated age warning. Revised instructions
continue after staleness, distinguish raw facts from recommendations, and
clarify time endpoints and unsupported gusts. Offline checks passed: 24 app/
tool/conversation checks and six evaluation checks. These include a synthetic
stale-age case that proceeds to a weather lookup. Prompt-only behavior still
requires a new live test; no improved accuracy score is claimed yet.

## Targeted live retest after changes — not a regrade

A first directed wind prompt proceeded through weather tools and printed a
14.72-hour stale warning, then hit the free token-per-minute limit before a
final answer. It is saved separately as m5_wind_retest_rate_limited.json.
This prompt was more explicit than the golden question, so it is not a matched
baseline comparison.

The conversation loop now paces its own model requests using a conservative
character-based estimate against a 7,600-token window, retaining 65 seconds
of reported usage. This estimate is not an exact tokenizer or an account-wide
quota: other sessions can still cause rate limits. A single oversized request
gets a narrowing message. Pacing waits are included in elapsed time.

The next retest used the exact saved Q05 submitted prompt. It completed in
67.023 seconds, 5,510 input and 333 output tokens, $0 free-tier cost. It printed
a 14.74-hour stale warning and called get_town_comparison instead of stopping
for permission. Its output and full trace are in m5_q05_retest_paced.json.
This demonstrates retrieval continued; it does not establish overall correctness.
The trace used the website Morning window (sunrise minus 30 minutes), despite
the evaluation's sunrise-to-noon scenario, and the answer still described the
wind rotation as clockwise. Those discrepancies remain for user review and
further correction. No improved evaluation score or user grade is assigned.
25 app/tool/conversation checks and six runner checks pass after pacing.

The next matched Q05 retest selected Sunrise to noon and returned four readings
per town, matching the reference window (10 total source records including
astronomy). It completed in 67.143 seconds using 5,755 input / 290 output tokens
and printed a 14.80-hour stale warning. Saved as m5_q05_window_retest.json.
The model still produced the malformed phrase “clockwise-counter” despite
counterclockwise tool steps. A narrow code normalization now replaces that
phrase only when all returned rotation steps support counterclockwise; an
offline regression covers it. This is a targeted safeguard, not a guarantee
against every possible semantic error. No new user grade is assigned.
The unchanged website Morning window is retained; the new chatbot option uses
hourly readings at/after sunrise and before noon, rounding the first reading up.
28 app/tool checks and six runner checks pass with these changes.

## User local retest after restarting the preview

The user initially saw the old warning/refusal because the long-running local
preview had an earlier imported module loaded. The assistant restarted that
local process. The next screenshot showed the new **15.18-hour** warning and
actual 08:00–11:00 wind readings for both towns, with no permission stop.
The screenshot still described Marquette as clockwise and counter-clockwise
in the same paragraph. The code safeguard was extended to normalize a bare
clockwise label when every returned wind-rotation step supports counterclockwise;
existing counter-clockwise words are preserved. The regression reproduces
that contradictory sentence. This is a bounded correction, not general
verification of model prose. No new user grade or full retest score is claimed.

## User acceptance of revised local behavior

After restarting the local preview, Joshua repeated the wind comparison and
shared the answer. It displayed a **15.25-hour** stale warning, continued with
forecast wind data, used get_town_comparison with window “Sunrise to noon,”
and described both shifts as counter-clockwise. Sources listed run 35 and
10 comparison records. Marquette's reported range was 16.6–20.1 mph and
Elk City's 11.7–15.2 mph. Joshua confirmed this met his expectation for the
revised behavior. This is a targeted local acceptance check, not a full
re-evaluation or a change to any original grade. Four hourly records describe
08:00–11:00 readings with noon as the exclusive interval endpoint; this check
does not establish that a separate noon reading was retrieved. The model's
repeated freshness prose and formatting remain cosmetic limitations.
