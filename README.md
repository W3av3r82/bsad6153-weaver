# Kansas Hunt Weather — BSAD 6153

**Student:** Joshua Weaver
**My decision:** Which day and hunting location in Kansas should I prioritize for whitetail hunting based on wind, temperature, precipitation, lunar cycle, sunrise/sunset, and moonrise/moonset?
**Website:** [kanzahuntweather.me](https://kanzahuntweather.me)

**Data source:** Visual Crossing Timeline Weather API.

## Milestone 6: fixed proposal workflow and evaluation

The `milestone-6` branch adds a signed-in workflow that reads stored town weather,
uses one model explanation, validates evidence and saves a pending proposal.
Only a person can accept/reject it; acceptance takes no further action. The
public dashboard stays available without sign-in. PR #11 was merged and deployed on December 7. Live dashboard, sign-in,
chatbot and pending-proposal creation were verified. The required 5–7 minute
student screencast and course submission remain.

Start with the [AI review log](docs/ai_review_m6.md),
[task and permission proof](docs/agent_design.md),
[annotated traces](docs/agent_traces.md),
[evaluation report](docs/eval_report.md) and
[ten red-team results](docs/red_team.md).
The original M6 chatbot score is 9/15 fully correct; selected corrected answers
are preserved separately rather than substituted for a full new score.
Unused API-role grants were removed and verified; Data API was already off.
Keep all connection values and the app password outside Git. Existing installations
use the additive agent schema/role files, not a rerun of the populated schema.

**Earlier Milestone 4 status:** My website is live on my own domain with town comparisons and hourly details for Marquette and Elk City. GitHub Actions is configured to check freshness hourly and request forecasts when the last successful live refresh or either town is at least 10 hours old, and the site warns when the last successful refresh is more than 12 hours old. I checked three displayed numbers against Supabase and tested that the reader credentials used by the deployed app allow reads but deny the tested writes. I posted my review of Kara’s project; I completed two timed website uses and improved the layout based on them. I addressed Kara’s feedback and posted my response. My screencast is recorded; I will submit the video link directly with the course assignment. See [submission materials](docs/submission.md). I kept the approximately 10-minute recording, which exceeds the requested 4–6 minutes.

This repository is one complete AI system, built over eight weeks: a real API, synced on a schedule into a
PostgreSQL database, shown on a public website, with a chatbot and an agent that answer and act from your
own data. You build it with an AI coding agent, and you read and verify everything it writes.

---

## Setting up your computer (Week 1 Setup)

You need a **Windows 10/11 or macOS computer where you can install software**, Git, Python 3.12, and your AI
coding agent (Claude Code, Codex, Antigravity, or Copilot). Let your agent help with the installs, but read
every command before you approve it, and keep auto-approve off.

1. **Clone this repository** into a short folder path that isn't synced by OneDrive or Dropbox, for example
   `C:\dev\bsad6153` on Windows or `~/dev/bsad6153` on macOS.
2. **Create and activate a virtual environment** from the project folder:

   | | Windows (PowerShell) | macOS (Terminal) |
   |---|---|---|
   | Create | `py -3.12 -m venv .venv` | `python3.12 -m venv .venv` |
   | Activate | `.venv\Scripts\Activate.ps1` | `source .venv/bin/activate` |

   You'll see `(.venv)` at the start of your prompt when it's active. Activate it every time you open a new terminal.
3. **Install the packages:** `pip install -r requirements.txt`
4. **Create your secrets file:** copy `.env.example` to `.env`, and put a fake value on the `TEST_SECRET=` line.
5. **Check everything:** `python scripts/check_setup.py` should end with `Setup OK`.
6. **Try the website:** `streamlit run app/streamlit_app.py` opens it in your browser. Press Ctrl+C to stop it.

### Working with your AI agent

- **You approve every command.** Read it first, and if you don't understand it, ask the agent what it does.
- **Ask for a plan before code:** "Before writing anything, tell me your plan."
- **Never paste a real key into the chat,** and never ask the agent to print your `.env` file.
- **The agent never gets the owner database password or deploy tokens.** That's how agents delete databases.
- **Record what you directed, read, verified, and decided** in each pull request's AI review log.

---

## Project layout

| Folder | What goes there | When |
|---|---|---|
| `ingest/` | Fetch, load, and sync code | Weeks 1&ndash;3 |
| `db/` | `schema.sql`, `roles.sql`, `queries.sql` | Weeks 2&ndash;6 |
| `docs/` | Data dictionary, logs, reports (see `docs/README.md`) | Every week |
| `evals/` | Golden questions and evaluation runs | Weeks 3&ndash;7 |
| `app/` | Your website (Streamlit) | Weeks 4&ndash;6 |
| `examples/` | A reference tool-using chatbot loop | Week 5 |
| `scripts/` | Setup and database checks | Weeks 0&ndash;2 |
| `data/sample/` | A small sample of raw API data (large downloads go in `data/raw/`, which Git ignores) | Week 1 |

## Secrets: where each one lives

| Secret | On your computer | On Render (website) | In GitHub Actions (sync) |
|---|---|---|---|
| `DATABASE_URL` (owner) | `.env` | **never** | Actions secret |
| `APP_DATABASE_URL` (weather reader / proposal reviewer) | `.env` | environment setting | if your checks need it |
| `AGENT_DATABASE_URL` | `.env` | environment setting | no |
| LLM key, `APP_PASSWORD` | `.env` | environment setting | no |
| Data API key | `.env` | no | Actions secret |

`.env.example` lists the names only. If a secret ever leaks, revoke or rotate it first, then tell the instructor.

---

## Chatbot setup and earlier baseline

Milestone 5 was merged in PR #10. The Milestone 6 branch keeps its shared
Groq `openai/gpt-oss-120b` chatbot and adds bounded multi-day rainfall summaries,
inclusive sunrise/noon coverage and brief code-rendered wind trends. The five
fixed read-only tools return source IDs and coverage; the app prepends a
measured warning when refreshes are stale or unknown. See
[chatbot rules](docs/chatbot_rules.md), the original
[M5 evaluation](docs/eval_m5.md) and the
[M5-versus-M6 report](docs/eval_report.md). Proposal reviews are the app role's
only new writes; weather tools keep read-only connections.

Keep `GROQ_API_KEY` and a strong, project-only `APP_PASSWORD` in ignored `.env`
and Render's environment settings. Never commit either value. A missing password
leaves the public data views available and disables chat. Share the password
privately with instructors only. No owner database credentials belong in Render.
Run the same local Streamlit command below to preview; the chat section is beneath
the public weather results. Each question must include its own date/window.

Offline checks: `.venv/bin/python -B -m unittest discover -s app -p 'test*.py'`.
The first golden-question evaluation, my own grades, five manual problem-input
checks and cost report are saved. Live retesting of the latest changes, the
review log, deployment and Milestone 5 screencast are still to finish.

## Deploying on Render (Week 4)

The Milestone 4 app is a read-only Streamlit website. It compares Morning,
Afternoon, and All day hunt windows, preceding 72-hour context, next-day weather,
and astronomy for Marquette and Elk City. Hourly detail includes a one-hour
buffer on both sides. It labels stored observations and forecasts separately;
elapsed forecasts are not verified observations. Missing coverage is disclosed.

### Milestone 4 progress and review links

- [Original app PR #9](https://github.com/W3av3r82/bsad6153-weaver/pull/9), merged for deployment.
- [Changes since PR #9](https://github.com/W3av3r82/bsad6153-weaver/compare/d4b8649..main):
  deployment evidence, weather cards, Sun/Moon panels, hourly tiles, corrected
  wind arrows, and hourly freshness checks.
- [App verification](docs/app_verification.md), [two timed uses](docs/usage_log.md),
  [code-tour judgments](docs/code_tour.md), and [peer-review record](docs/peer_review.md).

Still to finish: document the latest automatic-run evidence, resolve the screencast's
code-tour correction requirement, and check final links. I will provide the recording link directly
with the course assignment; its length exceeds the requested range.
My combined review's format also needs checking against the requirement for
three substantive comments. Completed work above is not a final submission.

### Run the website locally

From the repository folder, install the pinned dependencies if needed and
keep the `app_reader` Session pooler connection in your ignored `.env` as
`APP_DATABASE_URL`. Never paste its value into code or documentation.

```bash
.venv/bin/python -B -m streamlit run app/streamlit_app.py
```

The local site is normally at `http://localhost:8501`. Leave Terminal running
while using it; Ctrl+C stops the local server. Public hosting does not require
your computer to stay on.

### Freshness and cache choice

The banner reads the latest successful completed **live** run from `sync_runs`,
excluding replays, and warns after **12 hours** or when freshness is unknown.
Per-town refresh and coverage information can reveal location-specific gaps.
Twelve hours is the freshness warning target, not a guarantee: failures or delays
can leave older data indefinitely. A recent retrieval does not establish forecast
accuracy or the provider's issue time.

`st.cache_data` uses a **300-second (five-minute) TTL**, much shorter than the
10-hour refresh threshold. It reduces repeated database reads while limiting cached
results on a later interaction to about five minutes. A longer TTL could hide
new sync results; a very short TTL would create unnecessary database queries.
This cache never triggers Visual Crossing requests. Expiration causes a fresh
Supabase read on the next relevant interaction; it is not a five-minute timer.
Reload/interact to update an idle page. Date and town inputs are SQL parameters.

Summaries use whole hourly bins overlapping the selected interval, with no
rainfall proration. A fractional-boundary 72-hour window can overlap 73 bins;
this approximation is explained on screen. Do not add adjacent overlapping
summary totals together. Wind values are hourly speeds, not gusts.

### Render setup

1. Claim your free domain through the GitHub Student Developer Pack.
2. In Render, choose **New &gt; Blueprint**, pick this repository, and enter each secret when asked.
   (`render.yaml` describes the free service and explicitly selects `main`.)
   The app code must be merged to `main` before this deployment can serve it.
   Or create a **Web Service** by hand from `main` with:
   - Build command: `pip install -r requirements.txt`
   - Start command: `streamlit run app/streamlit_app.py --server.port $PORT --server.address 0.0.0.0 --server.headless true`
   - Environment variables: `PYTHON_VERSION=3.12.4` and `APP_DATABASE_URL`
   - The only secret needed now is the **app_reader** connection. Never add the
     owner `DATABASE_URL` or weather API key to Render. No LLM keys or sign-in
     password are needed for this milestone's public data views.
3. Under **Settings &gt; Custom Domains**, add your domain, then add the DNS records Render shows you at your
   registrar. Ask your agent to explain each record before you add it. HTTPS turns on automatically.
4. Free services sleep when idle and take about a minute to wake. Say so on your site.

Render's free tier sleeps after 15 minutes without inbound traffic; waking
typically takes about a minute. The app's About section explains this behavior.
See [Render's free-tier documentation](https://render.com/docs/free).

### My live website and domain

I deployed from `main` on Render's free plan on **November 29, 2026** and
checked that Town comparison and Hourly detail loaded. My public website is
[kanzahuntweather.me](https://kanzahuntweather.me); the Render address is
[bsad6153-weaver.onrender.com](https://bsad6153-weaver.onrender.com).
Render verified the main domain and `www` and issued HTTPS certificates for
both. The `www` address is configured to redirect to the main domain.

I registered `kanzahuntweather.me` through Namecheap's student offer for a
free first year. The domain page lists expiration as **November 29, 2027**.
Namecheap quoted **$23.98 USD for a one-year renewal** when I checked on
**November 28, 2026**. That is the quoted price, not a payment I made or a
guaranteed future rate. Auto-renew is off.

My Namecheap BasicDNS records point the domain to Render:

| Type | Host | Value | Purpose |
|---|---|---|---|
| A | `@` | `216.24.57.1` | Sends the main domain to Render's address. |
| CNAME | `www` | `bsad6153-weaver.onrender.com` | Sends the `www` name to my Render service. |

Both records use a 30-minute TTL. I replaced the four original GitHub Pages
A records when connecting Render. See [app verification](docs/app_verification.md)
for the public-view checks and the permission-denied results, and
[peer review](docs/peer_review.md) for my posted review and judgments.

---

## Troubleshooting

- **`pip install` fails with "No such file or directory" on Windows:** the folder path is too long. Move the
  project to a short path such as `C:\dev\bsad6153` and recreate `.venv`.
- **PowerShell says running scripts is disabled when you activate:** use Command Prompt instead and run
  `.venv\Scripts\activate.bat`, or ask the instructor. Don't change system security settings without asking.
- **`python` opens the Microsoft Store or isn't found:** use `py -3.12` on Windows or `python3.12` on macOS.
- **The database check can't connect:** use Supabase's Session pooler string, check the password, and check
  that your Supabase project isn't paused.

---

## Project Proposal

My project will support a recurring decision: which day and Kansas location should I prioritize for whitetail hunting? I want to compare wind, temperature, precipitation, sunrise/sunset, and lunar information in one place. These conditions will inform my planning rather than serve as a guaranteed prediction of deer encounters.

My primary source is the Visual Crossing Timeline Weather API. It provides historical and forecast weather, daily astronomy information, and related weather-station records. The initial collection contains 528 historical hourly records, 73 forecast hourly records, and four unique stations for Marquette, Kansas. Open-Meteo is my backup for weather information if Visual Crossing becomes unavailable. Switching would require adapting its fields and checking which astronomy features and station relationships are unavailable.

Today, I consult several weather applications, a lunar-cycle website, and a sunrise/sunset website. My baseline log records one decision that took 14 minutes and 7 seconds. Switching websites and repeating location searches makes comparisons time-consuming. I want the system to provide a clear view of my preferred locations, dates, and conditions. I will compare later decision times with my baseline rather than assume the system saves time.

By Week 6, my proposed agent would prepare and save a side-by-side scouting brief for locations and dates I explicitly select. It would combine relevant conditions, identify missing or stale information, and explain comparisons. I would make the final scouting choice; the agent would not assume my location or schedule.

Risks include daily API limits, disabled or expired credentials, increasing data volume, changing forecasts, missing fields, and confusing historical observations with predictions. Daylight-saving changes also require careful timestamp handling. The current fetcher protects credentials, waits between requests, retries temporary failures, and reports results. Future syncing will need explicit freshness tracking. Storage, public display, attribution, and sample-sharing practices must follow applicable terms and instructor guidance.

## How to run this project

Run these commands from the repository folder after completing the Python 3.12,
virtual environment, package installation, and `.env` setup above. Store your real
weather key only in `.env` as `VISUAL_CROSSING_API_KEY`; `.env.example` contains
only the blank variable name.

### 1. Run the offline checks

```bash
.venv/bin/python -B ingest/test_fetch.py
```

These four tests simulate API responses and waits. They do not read the API key,
contact Visual Crossing, or use API allowance. Successful output ends with `OK`.

### 2. Preview the download plan

```bash
.venv/bin/python -B ingest/fetch.py \
  --start 2026-10-01 \
  --end 2026-10-22 \
  --batch-days 1 \
  --forecast-days 3 \
  --minimum-records 500 \
  --budget 600 \
  --dry-run
```

This previews inclusive one-day historical batches for Marquette, Kansas, plus
three upcoming complete forecast days. Forecast dates are calculated when the
script runs, using `America/Chicago`. Dry-run mode reads no key, sends no API
requests, and writes no files.

### 3. Retrieve the data after checking your account allowance

```bash
.venv/bin/python -B ingest/fetch.py \
  --start 2026-10-01 \
  --end 2026-10-22 \
  --batch-days 1 \
  --forecast-days 3 \
  --minimum-records 500 \
  --budget 600
```

Unlike the preview, this command can use API allowance and writes responses to
`data/raw/visual_crossing/`. The `--budget` is a conservative allowance cap for
this run, including retries; it is not a dollar amount or an account-balance
check. Other account activity is not included, so inspect your provider usage
page before making live requests.

The summary reports downloaded and reused files, failures, distinct hourly
records, station records, missing core values, and reported `queryCost`.
The verified October 29, 2026 collection contained 528 historical hours,
73 forecast hours, and four unique stations. Future forecast counts and values
can differ, including around daylight-saving changes. Resource counts and the
provider's allowance accounting are different measurements.

### Saved files and refresh behavior

- `data/raw/` is ignored by Git. Full downloaded responses stay local.
- Matching saved responses are reused by default. A repeated command may be a
  cache-reuse run rather than a new API download; a saved forecast can be stale.
- Adding `--refresh` requests matching batches again and overwrites their saved
  files. It uses allowance and does not preserve the previous forecast version.
  Do not add it without checking the account's remaining allowance.
- Network timeouts, HTTP 429, and server errors have bounded retries. A persistent
  error or insufficient budget stops the affected download and is reported;
  already saved responses remain available.
- Read `docs/data_dictionary.md` for field meanings, relationships, null values,
  and the distinction between forecasts and historical observations.

Database loading and scheduled forecast syncing are implemented below. For a
screencast, show whether each response was freshly downloaded or reused; do not
present cached results as evidence of a new live request. Keep `.env` and your
API key off-screen.

## Milestone 2: database setup, loading, and queries

Run Python commands from the repository folder using the existing Python 3.12
virtual environment. Keep credentials in ignored `.env` only. Use Supabase's
**Session pooler** URI as `DATABASE_URL`, with any password symbols percent-encoded.
The Data API and automatically exposing new tables should remain disabled per
the course instructions. Do not display the connection string in a recording.

### Schema and connection

Review `docs/schema.md` for the five-table diagram and design decisions.
`db/schema.sql` creates locations, daily conditions, hourly weather, stations,
and weather-station links. It is intended for a fresh database and deliberately
fails if these tables already exist. Review it before applying it in Supabase's
SQL Editor; **do not rerun table creation on the populated course database**.

Check the connection from Terminal:

```bash
.venv/bin/python scripts/check_db.py
```

### Check and preview the loader without a database connection

```bash
.venv/bin/python -B ingest/test_load.py
.venv/bin/python -B ingest/load.py
```

The four offline tests check repeated daylight-saving hours, null measurements,
duplicate input, observation preference, invalid values, and unresolved station
references. Preview reads saved JSON under `data/raw/visual_crossing/`; it does
not read `.env`, contact an API, or connect to Supabase. Because raw data is not
committed, a fresh clone needs locally retrieved files before preview or loading.
Only use this project's fetcher's **US-unit** responses; the raw payload does
not independently declare its units.

### Apply the load after reviewing the preview

```bash
.venv/bin/python -B ingest/load.py --apply
```

`--apply` reads `DATABASE_URL` privately and writes to Supabase. The loader uses
parameterized SQL, inserts parent records before children, and commits the load
as one transaction. It uses `ON CONFLICT DO NOTHING`: existing records and their
links are left unchanged. It does not refresh forecasts or implement updates.
Invalid/conflicting input stops validation before connecting; database failures
are reported without printing credential-bearing exception details.

Run the same command a second time. With unchanged files and database contents,
the final `COMMITTED` summary should show **zero inserted in all five tables**.
This uses no weather API allowance. A reported failure is not proof of a commit;
check database state before claiming success.

### Observed course-run results

The student confirmed these loads in Terminal and inspected the Supabase table:

- Initial Marquette load: 1 location, 25 days, 601 hours, 4 stations, and 2,085 links.
- Repeating that load: zero newly inserted rows in every table.
- Added Elk City: 1 location, 22 days, 528 hours, 5 stations, and 2,635 links.
- Combined-file preview: 45 files, 2 locations, 47 location-days, 1,129 hours,
  9 stations, and 4,720 links. Of the hours, 1,056 are observations and 73 are
  saved forecasts. These counts describe this snapshot, not future downloads.

### Business queries and their limits

Open `db/queries.sql` and run individual SELECT statements in **Supabase's SQL
Editor**, not the Mac Terminal. These queries only read data. They compare
October 1-22, 2026 observations at Marquette and Elk City and exclude the saved
forecast snapshots. The five student-run result counts were 44, 96, 44, 44,
and 88 rows. They include JOINs, GROUP BY aggregation, and time filters.

`docs/questions.md` records the running question list, the student's surprising
wind/rainfall timing finding, and unanswered questions. Sunrise/sunset queries
select nearby hourly timestamps, not exact event-time measurements. Weather
patterns alone do not establish a front's cause/direction or predict deer encounters.
Coordinates and timezones remain stored for identity and time interpretation;
the business reports display location names and local times.

The Milestone 2 pull request still requires the student's own AI review log,
review confirmations, and a 4-6 minute screencast link. Do not treat this README
as a personal review log or proof that the pull request has been submitted.

## Milestone 3: forecast sync and automation

This milestone prioritizes **upcoming forecasts** for Marquette and Elk City.
Historical observations remain available for comparisons. The forecast endpoint
has no documented changed-since cursor, so each run refreshes the available
rolling forecast window rather than using a latest-hour timestamp to skip
predictions that may have changed. No historical gap is downloaded.

### Database additions and access

`db/roles.sql` creates the reader account; it is a create-once script, not a
password file. `db/sync_schema.sql` creates `sync_runs` and `sync_state`, and
grants their SELECT access to `app_reader`. Apply this additive migration once
after reviewing it. Never rerun the original weather table schema on the
populated database. `docs/schema.md` records the initial permission tests.
The student confirmed Data API is disabled. Keep it disabled.

### Local forecast sync

From the repository folder in Terminal:

```bash
.venv/bin/python -B ingest/sync.py
```

The default is a plan-only preview, without reading credentials or connecting.
Before a live test, write a prediction for inserted/updated **hourly** records.
Only after approving the API usage and database writes, run:

```bash
.venv/bin/python -B ingest/sync.py --apply
```

Settings come from environment variables first, then ignored `.env`:
`DATABASE_URL` is the owner Session pooler connection and
`VISUAL_CROSSING_API_KEY` is the weather key. Never display their values.
Weather upserts use parameterized values, update `last_updated_at` only for
changed entity values, and preserve observations against forecast overwrites.
Supporting-entity counts are separate from the headline hourly counts.
The data transaction includes entity changes, per-location refresh bookmarks,
and the success log. A separately committed pending log starts with status
`failed`, a null finish time, and an in-progress/interrupted explanation. A
crashed run is therefore never treated as successful. Failure details are
restricted to safe diagnostics; failed attempts exit nonzero.

`sync_state` holds each location's latest successful **live** refresh and
forecast coverage. Refresh timestamps record checks even when no weather
values change. `db/sync_status.sql` answers when the last live refresh succeeded
and lists changes in the last seven days. Manual replays are excluded from
live-freshness calculations and do not advance refresh bookmarks.

### Saved responses and offline checks

Live responses stay in ignored `data/raw/sync_forecasts/run_<run_id>/` locally.
They contain response JSON, not request parameters or API keys. GitHub-hosted
runner copies are temporary and are not uploaded as artifacts. The validator
excludes elapsed hours without source labels, reports their count, and does
not invent observations or relabel those hours. Future unlabeled hours and
unexpected source categories stop the run for review.

```bash
.venv/bin/python -B ingest/test_sync.py
.venv/bin/python -B ingest/test_load.py
.venv/bin/python -B ingest/test_fetch.py
.venv/bin/python -B ingest/sync.py --validate-dir data/raw/sync_forecasts/run_3
```

The last command is an offline validation example using the student's saved
Run 3 files, which are not in a fresh clone. To test an unchanged saved snapshot
against the database (writes and a new manual log, but no weather API calls):

```bash
.venv/bin/python -B ingest/sync.py --apply --replay-dir data/raw/sync_forecasts/run_3
```

A replay must not be labeled a scheduled live refresh. Local replay tests
confirmed 680 inserted / 0 updated, followed by 0 inserted / 0 updated. A later
live run (Run 6) fetched 680 hours, inserted 0, updated 382, and reported
`queryCost=2`; the student verified those counts in `sync_runs`. These are
observed snapshot results, not predictions for future runs. Earlier failures
revealed missing source labels; the validation was corrected rather than
silently labeling unknown data.

### GitHub Actions schedule and secrets

`.github/workflows/sync.yml` supports a manual **Run workflow** button and a
schedule at **42 minutes past every hour (UTC)**. A read-only freshness check
looks at the latest successful live run and both towns' refresh bookmarks.
The weather API is called only when a required timestamp is missing or at least
**10 hours old**. Fresh results skip the weather request. Invalid future or
naive timestamps and database-check failures stop the workflow without an API
request; the next scheduled check can try again. Manual runs use the same gate.

This replaces the original twice-daily schedule after I found data over 13 hours
old on November 29. Recent scheduled workflows started several hours after
their nominal times; the exact cause of the missing morning trigger was not
established. Hourly opportunities provide more chances to recover from a late
or skipped event, but GitHub can still delay or drop them. The website retains
its **12-hour stale warning**. See [GitHub scheduling limitations](https://docs.github.com/en/actions/how-tos/troubleshoot-workflows). Skipped freshness checks do not record a new
successful live sync or advance its timestamp.

Standard forecast requests normally cost one allowance unit per location:
about two per refresh and normally four to six daily before retries, against
the student's verified free-account allowance of 1,000 daily units. Hourly
checks themselves use no Visual Crossing allowance. The code caps attempts at
four per location/eight total and checks reported `queryCost`. This does not
measure other account activity or guarantee that uncertain timeout attempts
were uncharged. Inspect the provider account usage before extra live tests.

In repository **Settings → Secrets and variables → Actions**, add:

- `DATABASE_URL`: the owner **Session pooler** URI, not the app_reader URI.
- `VISUAL_CROSSING_API_KEY`: the Visual Crossing key.

The workflow refers only to those secret names and passes their values as
process environment variables. It does not print them, create a committed
`.env`, or upload raw responses. It installs only the three dependencies needed
for sync. The Python exit status makes failed syncs appear as failed Actions
jobs; configure your GitHub notification preferences to receive failures.
Database connection failures cannot be logged in an unreachable database, so
Actions logs and failure status remain necessary evidence.

### Rollout and required schedule evidence

Use PR 1, branch `milestone-3-sync`, for Parts A–D. A manual Actions run can be
tested from that branch once the workflow is discoverable; scheduled execution
requires the workflow on the default branch. Follow the course's rollout order:
place the reviewed workflow on `main`, verify a manual run, and collect real
scheduled successes. If a branch manual trigger is available before merge,
use it to verify PR 1 first. Do not count any local or manual run toward the
scheduled-run requirement.

At least **three successful scheduled runs spanning 48 hours** are required.
The original 12-hour schedule normally needed five successes to span 48 hours.
With freshness-gated hourly checks, count actual successful live refreshes, not
skipped workflow checks, and verify the elapsed time directly. Verify
actual timestamps rather than assuming the cron interval proves the span.
Then create PR 2, branch `milestone-3`, for Parts E–H. Data-quality measurements,
fairness check, golden questions, failure tests, and dated documentation remain
to be completed; this README does not claim those deliverables are finished.

## Credits

[Weather Data Provided by Visual Crossing](https://www.visualcrossing.com/).
Weather and astronomy data are retrieved through the
[Visual Crossing Timeline Weather API](https://www.visualcrossing.com/resources/documentation/weather-api/timeline-weather-api/).
See `docs/data_dictionary.md` for source details and data-use notes.
