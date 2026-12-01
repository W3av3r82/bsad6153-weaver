# AI code tour — Milestone 4

AI-drafted November 28, 2026, against the local app files before their first
Milestone 4 app-code commit. I checked the referenced code with step-by-step
coaching and confirmed the claims below. The assistant recorded my responses;
it did not mark these as independently reviewed without my confirmation.
Line numbers must be rechecked if the code changes.

## app/read_model.py — database access and cached reads

This module loads local settings, opens short-lived read-only connections,
checks the database role, and retrieves dates, freshness, towns, astronomy,
and hourly weather. It does not write records.

| Claim to check | Lines | My verdict and correction |
|---|---|---|
| Local `.env` settings are loaded without overriding existing environment settings. | 13 | ✔ Confirmed in guided review |
| The app selects its connection secret from `APP_DATABASE_URL`, with no owner-URL fallback. | 21–24 | ✔ Confirmed in guided review |
| `psycopg.connect` opens the connection with a 10-second connection timeout, read-only transactions, and a 15-second statement timeout. | 26–27 | ✔ Confirmed in guided review |
| The role-check query runs here; a role other than `app_reader` is rejected before application-data queries run. | 30–33 | ✔ Confirmed in guided review |
| The freshness query selects the latest finished successful run whose details mode is `live`, excluding replay runs. | 36–40 | ✔ Confirmed in guided review |
| Catalog reads are cached for 300 seconds; the connection context and repeatable-read setting are here. | 14, 43–48 | ✔ Confirmed in guided review |
| The catalog date-range query runs here with town names supplied as parameters. It describes daily-record availability, not proof of complete hourly coverage. | 49–54 | ✔ Confirmed in guided review |
| Catalog errors become safe public exceptions; original exception text is not forwarded. | 55–58 | ✔ Confirmed in guided review |
| Board reads are cached for 300 seconds. Towns are checked against the supported list, and the connection is opened here. | 61–69 | ✔ Confirmed in guided review |
| Town and per-town sync-state query runs here, binding town names. | 70–74 | ✔ Confirmed in guided review |
| Hunt-date astronomy query runs here, binding town names and the selected date. | 75–78 | ✔ Confirmed in guided review |
| Hourly query runs here, binding towns and date bounds from four dates before the hunt through the day after it. | 79–86 | ✔ Confirmed in guided review |
| The board result includes freshness from the same repeatable-read transaction. | 67–87 | ✔ Confirmed in guided review |
| Board errors are replaced with safe messages rather than raw server errors. | 88–92 | ✔ Confirmed in guided review |

**Secret-loading nuance:** `load_dotenv` loads the local `.env` into the
process environment. Although only `APP_DATABASE_URL` is selected for app
connections, this does not mean other local `.env` values are absent from
the process. Render must receive only the app credentials it needs, never
the owner `DATABASE_URL`.

## app/weather_model.py — calculations, without database access

This module computes hunt windows, selects overlapping hourly bins, summarizes
available measurements and missingness, and converts wind degrees to compass
labels. It reads no secrets and opens no database connections or SQL queries.

| Claim to check | Lines | My verdict and correction |
|---|---|---|
| Local calendar boundaries are converted to absolute UTC instants. | 12–13 | ✔ Confirmed in guided review |
| Morning starts 30 minutes before sunrise and ends at noon; afternoon starts at 1 p.m. and ends 30 minutes after sunset; all day combines those sunrise/sunset boundaries. Missing required astronomy produces no window. | 16–29 | ✔ Confirmed in guided review |
| Expected bins start at the whole UTC hour containing the start and continue while the bin start is before the end. Whole boundary bins may extend outside the exact interval. | 32–40 | ✔ Confirmed in guided review |
| Coverage counts absent hours and missing measurements separately. Low/high and rainfall sums use available values; completely absent rainfall is None, not zero. | 43–58 | ✔ Confirmed in guided review |
| Compass conversion wraps around north; missing direction stays unavailable. | 61–66 | ✔ Confirmed in guided review |

For a fractional-hour start, a 72-hour context can overlap **73 whole bins**.
The app discloses this approximation; it does not prorate precipitation or
claim that 73 full hourly totals are an exact 72-hour measurement.

## app/streamlit_app.py — controls and displayed information

The assistant updated this section on November 29 after the visual-layout change.
The earlier guided review is historical. My November 29 follow-up judgments
are recorded below; they cover the specific claims we checked, not every new line. Lines 250–255 add presentation-only styling, and lines 106–117 display
weather metrics in pairs. The same summary calculations supply their values. The initial live view
showed times and arrows but no icons: Streamlit stripped the inline SVG. The
assistant changed these to embedded SVG images. I later confirmed that the
Sun/Moon information follows the selected hunt date; see my follow-up below.

Wind compass addition: lines 39–87 draw a fading trail of
consecutive available hourly wind-travel bearings and point downwind at
the last available hour. Text labels retain the original FROM bearings. Missing hours are not connected. The arc is a visual link between
hourly directions, not a measurement of continuous wind rotation. Both the comparison compass and hourly tiles use downwind arrows. This
arrow calculation, hourly-gap handling, and fading behavior were confirmed
in my November 29 follow-up judgments below.

This file displays the two views and calls the data-access module. It does
not itself read environment secrets, open a database connection, or execute
SQL; those operations are in `read_model.py` above.

| Claim to check | Lines | My verdict and correction |
|---|---|---|
| The banner calculates age and warns when the latest successful live refresh is missing, in the future, or older than 12 hours. | 13, 21–32 | ✔ Original guided review retained; moved references checked by assistant |
| Summary cards disclose missing hours/measurements, label partial rainfall sums, show source counts, and warn that elapsed forecasts are not observations. | 90–119 | ✔ Original review plus November 29 follow-up judgments below |
| The moon image uses the stored hunt-date cycle fraction. Sun and Moon panels show rise/set arrows, times to stored seconds, timezone, and date. Missing phases/times remain unavailable; no midnight is invented. | 122–183 | ✔ Original review plus November 29 follow-up judgments below |
| Per-town freshness and missing astronomy have their own warnings. | 186–198 | ✔ Original guided review retained; moved references checked by assistant |
| Hourly detail displays horizontally scrolling hour tiles with temperature, wind speed, FROM compass label and a downwind arrow, rainfall, and rain probability. Uniform sources are labeled once; mixed observations and forecasts are labeled on each tile. Unknown direction has no directional arrow. | 201–246 | ✔ Original review plus November 29 follow-up judgments below |
| Catalog failures are displayed as safe messages, and no available dates produces a friendly empty state. | 258–268 | ✔ Original guided review retained; moved references checked by assistant |
| Date, period, view, and town controls are here. The selected date and towns are passed to `load_board`; period selects calculations within the fetched date range. | 269–289 | ✔ Original guided review retained; moved references checked by assistant |
| Board failures and missing town results have friendly messages. | 290–302 | ✔ Original guided review retained; moved references checked by assistant |
| Comparison cards show the hunt prominently. Expandable sections contain the one-hour buffer, preceding 72 hours, and following local calendar day. Sun and Moon panels remain visible below the hunt metrics. Only all-day buffers show all weather summaries; other buffers show rain summaries. | 303–323 | ✔ Original review plus November 29 follow-up judgments below |
| Hourly detail includes the hunt and one-hour buffer, then astronomy. | 324–332 | ✔ Original guided review retained; moved references checked by assistant |
| Hourly-boundary and missing-data limits are explained on the page. | 333–338 | ✔ Original guided review retained; moved references checked by assistant |
| About includes student-project context, refresh/cache limits, Visual Crossing attribution, and the Render wake-up notice. | 342–349 | ✔ Original guided review retained; moved references checked by assistant |

## November 29 follow-up: my confirmed judgments

I checked these specific claims with guided coaching and marked each correct.
The assistant recorded my answers; a working page alone did not count as a
code-review judgment.

| Claim I checked | Code I viewed | My verdict |
|---|---|---|
| The comparison arrow adds 180 degrees to the last available FROM bearing, so wind from east points west. | `app/streamlit_app.py` 67–71 | ✔ Correct |
| The moon image uses the selected hunt date's stored phase. | `app/read_model.py` 75–78 and `app/streamlit_app.py` 152 | ✔ Correct |
| Expandable weather context retains the one-hour buffer, previous 72 hours, and day-after-hunt summaries. | `app/streamlit_app.py` 310–318 | ✔ Correct |
| All-forecast hours share a Forecast hours label; mixed observations and forecasts retain individual source labels. | `app/streamlit_app.py` 210–215, 229 | ✔ Correct |

On the public site I also confirmed the corrected wind arrow, date-dependent
Sun/Moon times and phase, all three context summaries, and the left-to-right
hourly tiles with the weather fields and shared forecast label. These visual
checks are separate from the four code judgments above. Additional display
and freshness-gate judgments are recorded in the later sections below.

## app/test_app.py — offline checks, not production weather

This file uses synthetic fixtures and mocked access to test the app. It does
not independently verify live database numbers. Importing `read_model` also
loads its local environment settings, but these tests do not make database
connections or weather API calls.

| Claim to check | Lines | My verdict and correction |
|---|---|---|
| Fixtures create synthetic town, astronomy, and hourly records. | 18–33 | ✔ Confirmed in guided review |
| Window tests exercise all periods, missing astronomy, daylight-saving day lengths, partial rain, mixed sources, and compass wrapping. | 36–80 | ✔ Confirmed in guided review |
| Access tests simulate failures and non-reader roles, and inspect bound query arguments without a live connection. | 83–111 | ✔ Confirmed in guided review |
| Streamlit AppTest exercises selectors, empty/error states, and a stale warning with mocked data. | 114–157 | ✔ Confirmed in guided review |

## My corrections and final check

In the original November 28 review, I confirmed the claims then checked. No
incorrect explanation was identified, so I did not invent a ✘. The November 29
follow-up records specific new judgments; unchanged behavior retains the
original review rather than being claimed as a new review. I also checked the
meaning of the five-minute cache: it can trigger a new Supabase read on a later
interaction, not a new Visual Crossing API call or an automatic background
refresh every five minutes. A 72-hour fractional-boundary window can overlap
73 whole hourly bins; the page discloses that approximation.

The screencast instruction asks for one actual ✘ and its correction. That item
is not fully demonstrated in the existing recording. A genuine outdated
reference was later corrected in writing below; the video remains unchanged.
The wind-arrow display bug below is a real correction, but is not automatically
proof that an earlier code-tour explanation was wrong. These confirmations do not establish live forecast accuracy or
replace deployed credential verification.

### Wind-arrow correction — November 29

I noticed that the comparison arrow made an east wind look like it was blowing
east. I asked for a correction. The assistant rotated the arrow and trail by
180 degrees so both show where the wind blows, while FROM labels still name
its origin. The earlier compass had pointed toward the source. I confirmed
the corrected arrow on the public website and checked `last+180` in the code.

## Hourly freshness gate: my November 29 judgments

| Claim I checked | Lines in `scripts/check_sync_due.py` | My verdict |
|---|---|---|
| Valid, complete refresh information less than 10 hours old skips the weather request; at least 10 hours old makes it due. | 8, 12–18 | ✔ Correct |
| Missing live history or either required town timestamp makes a refresh due. | 16–17 | ✔ Correct |
| A future timestamp or one without a time zone raises an error instead of authorizing weather retrieval. | 14–15 | ✔ Correct |

I viewed these lines with coaching and explicitly marked each claim correct.
I also checked `.github/workflows/sync.yml` line 36 and marked it ✔ Correct:
the weather-fetching step runs only when the freshness output is `true`.
I also viewed and marked these claims ✔ Correct:

- `scripts/check_sync_due.py` 22–23 opens the freshness-check connection with
  `default_transaction_read_only=on`.
- Lines 33–36 write only the refresh decision to GitHub's output file, not the
  connection string.
- Lines 43–47 stop failures with a fixed message instead of printing the
  underlying connection error.

These judgments complete my guided review of the freshness-check script and
its workflow condition. They do not prove that GitHub has executed the new
automatic schedule. Additional display judgments follow below.

## New supporting test file

`scripts/test_check_sync_due.py` contains five offline tests for fresh data,
the 10-hour boundary, stale town state, missing state, and invalid clocks. It
does not make database connections or weather requests. This description was
checked by the assistant, then I viewed the five functions at lines 12–33
and marked the explanation ✔ Correct: made-up times test the decisions without
contacting the database or weather API.

### Additional wind-trail judgments

I viewed the one-hour timestamp condition at `app/streamlit_app.py` line 59
and marked ✔ Correct: missing hourly directions leave gaps in the trail. I
also viewed the opacity calculation and its use at lines 55–64 and marked
✔ Correct: older readings are fainter and later readings are brighter.

### Additional Sun/Moon judgments

I viewed `app/streamlit_app.py` 164–166 and marked ✔ Correct: event times
use the town's time zone, show seconds and dates, and remain unavailable when
missing. I viewed 128–129 and marked ✔ Correct: a missing or invalid phase
shows Phase unavailable instead of an invented phase. I viewed 171–173 and
marked ✔ Correct: drawings are embedded images rather than inline SVG.

### Final display follow-up judgments

I viewed `app/streamlit_app.py` 217–224 and marked ✔ Correct: missing hourly
measurements stay unavailable and missing wind direction has no invented
arrow. I viewed 237–243 and marked ✔ Correct: tiles display each hour's
stored temperature, wind speed, rainfall, and rain chance. I viewed 90–119
and marked ✔ Correct: comparison cards retain the existing summary
calculations, hourly coverage, and missing-data warnings.

The original guided review remains the evidence for unchanged behavior. The
assistant rechecked moved line references; my new judgments above cover the
changed display behavior and freshness gate. Automatic scheduling still needs
to be observed. The written-reference correction found after recording is
documented below; it is not claimed to appear in the screencast.

### Peer-feedback follow-up: hourly town heading

At Kara's suggestion, I approved repeating the selected town above the hourly
tiles. `app/streamlit_app.py` line 329 displays the town name plus
“Hourly weather.” My approval of the change is recorded; I have not yet
confirmed its live appearance or reviewed this new line.

### November 30: past-date freshness clarification

I approved a notice for past hunt dates in response to Kara's feedback. It
explains that the banner measures the last live forecast retrieval, not the
age or accuracy of the selected day's records. Existing observation and
forecast labels remain. The condition and message at `app/streamlit_app.py`
281–284 were checked by the assistant; my follow-up review is pending.

### Written correction found after recording — November 30

✘ **Earlier explanation:** the hourly-town-heading paragraph cited line 325
as the line that displays the town name and “Hourly weather.”

✔ **Correction:** line 325 selects the town record with
`place = board['places'][0]`. The heading is displayed by `st.subheader` at
line **329**. The reference became outdated after the past-date notice added
four lines above it. The assistant found this mismatch during a recheck,
explained it to me, and I agreed to correct the written tour. This is an
outdated reference, not a newly discovered weather-calculation error.

I chose to keep my existing recording. This correction was documented after
recording and is not claimed to appear in the video. The video discusses the
separate wind-arrow code correction. The instructor determines whether the
written reference correction meets the intended code-tour criterion; it does
not change the video's contents or length.
