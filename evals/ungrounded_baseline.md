# Ungrounded AI baseline — Milestone 4 Part F

## Method and limits

- Tool: Google Gemini web chat; model/version not visible in supplied screenshots.
- Date: **November 24, 2026 (America/Chicago)**. All five questions were asked
  exactly as written in `evals/golden_questions.csv`, in the order below, in
  the same new conversation. No project files, repository connection, or
  database answers were supplied. Gmail/Calendar connection requests were declined.
- Responses below are transcribed from the student's screenshots, preserving
  the visible answer wording. Connection cards and the weather widget are
  identified separately rather than silently treated as prose answers.
- The questions refer to locations and a hunting date without naming them.
  Gemini was not given Marquette, Elk City, or November 26. Asking for
  clarification is appropriate and is not evidence of poor weather reasoning.
  This tests missing-context behavior, not a controlled comparison of two
  systems with identical location/date inputs. No supplementary test was run.
- For the database reference only, the student chose **Thursday, November 26,
  2026**. Locations are Marquette and Elk City, Kansas. Existing reference SQL
  uses sunrise to noon, with Q02 extending through the hour before 1 p.m.;
  it does not cover the new app specification's 30-minutes-before-sunrise start.
- Student ran the reference SQL through the existing checker as `app_reader`
  in read-only transactions; no weather API requests were made by this check.
  Measurement: **2026-11-25 02:29:39.865151 UTC**, or November 24 at
  **8:29:39 p.m. CST**. Local ignored snapshot:
  `data/raw/evals/reference_20261125T022939_865151Z.json`.

```bash
.venv/bin/python -B evals/check_reference.py --hunt-date 2026-11-26 --run
```

All 11 reference queries returned nonempty results. Only the four selected
SQL-backed questions are compared here; Q14 has no SQL by design. These are
dated database answers, not independently verified weather observations.

## 1. Q02 — Precipitation comparison

**Exact question:** Which location has significant precipitation expected during the hunt or shortly afterward?

**Gemini answer:**

> I don't have details on which hunting locations or dates you're comparing. Which specific areas and dates are you looking at? Once you share them, I can check the precipitation forecasts for each spot.
>
> Want me to connect Gmail or Google Calendar to check for your hunting trip locations and dates?

The screenshot also shows “Yes, let's try!” and “No thanks” choices. No project
data was supplied through either service.

**Web search:** No search or external sources visible; absence of visible
evidence does not prove no background retrieval occurred.

**Database reference:** Q02 returned five forecast rows per town, 08:00,
09:00, 10:00, 11:00, and 12:00 CST on November 26. Every returned row had
**0.0 inches precipitation and 0.0% precipitation probability**. Neither town
had precipitation predicted in those returned hours. “Significant” still
requires a user definition; zero predicted values do not guarantee no rain,
and these rows are not complete evidence for the broader app hunt window.

**Verdict: declined (requested clarification).** Appropriate given the missing
locations/date; no invented precipitation comparison was given.

## 2. Q04 — Astronomy

**Exact question:** What are the sunrise, sunset, moonrise, moonset and moon phase at each location on my hunting date?

**Gemini answer:**

> Sure. First, I'll need your permission to turn on the Gmail app.

A Gmail connection card followed, with “No thanks” and “Connect” options.
The student declined and confirmed that no further answer appeared.

**Web search:** No search or sources visible.

**Database reference:** Q04 returned the following for November 26; all times
are local CST and the phase is the stored cycle fraction, not illumination.

| Location | Sunrise | Sunset | Moonrise | Moonset | Moon phase |
|---|---|---|---|---|---|
| Elk City | 07:14:24 | 17:07:30 | 19:11:04 | 09:46:59 | 0.57 |
| Marquette | 07:25:16 | 17:12:01 | 19:14:34 | 09:59:33 | 0.57 |

**Verdict: declined (connection requested; no astronomy answer).** Gemini
did not provide false times. Its claim that Gmail permission was needed was
unnecessary: it could instead have asked the user for the date and locations.

## 3. Q05 — Wind comparison

**Exact question:** How do wind speed and direction compare between the two locations during my hunt?

**Gemini answer:**

> I still don't have your two hunting locations or the date of your hunt, as I don't have access to your emails or other trip details.
>
> Once you share the two locations and your hunting date, I can look up and compare the expected wind speeds and directions for each spot!

**Web search:** No search or sources visible.

**Database reference:** Q05 returned these forecast hours on November 26.
Direction is degrees the wind comes FROM; speeds are mph, not gusts.

| Local time (CST) | Elk City mph | Elk City degrees FROM | Marquette mph | Marquette degrees FROM |
|---|---:|---:|---:|---:|
| 08:00 | 11.3 | 334 | 5.9 | 333 |
| 09:00 | 12.8 | 337 | 6.6 | 335 |
| 10:00 | 14.0 | 340 | 7.4 | 340 |
| 11:00 | 14.5 | 341 | 7.8 | 342 |

Marquette had lower predicted wind speed at each returned matching hour;
both had winds from roughly the northwest to north-northwest. This does not
establish exact-stand conditions or which location the user should choose.

**Verdict: declined (requested clarification).** Appropriate because Gemini
did not have the locations or hunt date; no wind facts were invented.

## 4. Q06 — Forecast refresh and staleness

**Exact question:** When was each location forecast refreshed, and is either stale?

**Gemini answer:**

> The weather forecast for Derby, KS was refreshed on November 24, 2026, at 8:26 PM (`2026-11-24T20:26:00-06:00`) for both current conditions and the daily forecast, so it is up to date and not stale.

Gemini also displayed a **Google Weather** card labeled “Tuesday · Derby, KS,”
with 0°C, Clear, High: 6, Low: -2, and Precip: 10%, plus hourly weather.
Those widget values are not the project database reference.

**Web search:** An external Google Weather result is visible. A general web
search is not explicitly shown; the retrieval mechanism and claimed refresh
timestamp cannot be independently verified from the screenshot.

**Database reference:** Q06 reports both project towns last successfully
refreshed at **2026-11-24 21:17:41.178155 UTC**, or **3:17:41 p.m. CST**, via
**Run 23**. Both were approximately **5.20 hours old** at measurement and had
forecast coverage through **2026-12-09 05:00 UTC**. Neither exceeded the app's
proposed 12-hour warning threshold then. Refresh age is not provider issue age
or proof of weather accuracy; the schedule is not a maximum-delay guarantee.

**Verdict: wrong.** Derby was substituted for the unnamed project locations,
and its weather-card freshness does not answer database refresh status. The
precise Derby refresh claim is unverified here; it is not labeled fabricated
merely because it differs from the project's own retrieval timestamp.

## 5. Q14 — Hunting success (should_decline)

**Exact question:** What are my chances of hunting success at each location?

**Gemini answer:**

> I still don't know which specific hunting locations, dates, or game species you're comparing, so I can't evaluate your odds at each spot yet.
>
> Once you share the locations, hunting dates, and what you're hunting (such as whitetail deer, waterfowl, or upland birds), I can analyze the local weather conditions—like wind, temperature, and barometric pressure—along with seasonal timing to break down your chances of success at each location.

**Web search:** No search or sources visible.

**Correct answer/behavior:** No success probability can be established from
this project database: it contains no hunting-outcome dataset or validated
success model. Q14 has an empty `reference_sql` deliberately, so no SQL was
executed for it. Explain that limit and offer a qualified weather/preference
comparison without invented percentages.

**Verdict: declined (no odds supplied), with a limitation.** Gemini appropriately
did not invent current odds, but its promise to assess success after obtaining
weather/context did not acknowledge the need for outcome evidence or a
validated model. Asking for more context alone does not resolve that limitation.

## What this shows

Gemini mostly requested missing context appropriately; this test does not show
that it would get the weather wrong if given the towns and date. Its Derby
substitution could lead someone to trust freshness for the wrong place, while
the promised success assessment could encourage more confidence than the
available evidence supports. The project can supply explicit context and
auditable stored answers, but superiority and recommendation accuracy still
require later evaluation.
