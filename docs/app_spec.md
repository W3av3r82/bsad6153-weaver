# Milestone 4 website specification

**Audience and purpose:** Help Joshua compare hunting conditions in Marquette and Elk City, Kansas, without switching websites. Public visitors should understand the town-level weather, its source, and its limitations. Personal hunting locations and preferences remain private.

**Three questions:** (1) How do conditions compare between towns during my selected hunt? (2) What rainfall, wind, and temperatures preceded the hunt? (3) What weather is expected the following day? These extend the comparisons and sunrise/sunset joins in `db/queries.sql` and the weather-context questions in `evals/golden_questions.csv`.

**Controls and time windows:** Provide a hunt-date selector and three options, using each town's local sunrise and sunset:

| Option | Hunt window | Extended check |
|---|---|---|
| Morning | Sunrise minus 30 minutes through noon | Rain: one hour before and after |
| Afternoon | 1 p.m. through sunset plus 30 minutes | Rain: one hour before and after |
| All day | Sunrise minus 30 minutes through sunset plus 30 minutes | All weather: one hour before and after |

**Two views:**

1. **Comparison:** Both towns side by side, with temperature and wind-speed lows/highs, rainfall, and maximum hourly rain probability for the selected windows. Distinguish hunt-window and extended-window summaries. Include sunrise, sunset, moonrise, moonset, and moon phase as information, without predicting hunting success. For the 72 hours immediately before each town's hunt start, show rainfall total, wind-speed low/high, and temperature low/high. Show the next local calendar day's temperature range, rainfall, rain probability, and wind.
2. **Hourly detail:** Select a town and inspect temperature, wind speed and direction, rainfall, and rain probability around the hunt and extended window.

**Truthful presentation:** Use existing stored observations and forecasts; no additional ingestion. Label observations, forecasts, mixtures, missing measurements, and incomplete coverage. Elapsed forecasts remain forecasts. Never treat missing rainfall as zero or describe partial totals as complete. Explain hourly resolution and the boundary convention used for summaries. Wind ranges describe hourly speeds, not gusts. Maximum hourly rain probability is not the probability of rain across the whole window. Use °F, mph, inches, and local times; wind direction means where wind comes from.

**Connection and safety:** Connect only through `APP_DATABASE_URL` as `app_reader`; use parameterized SELECT queries. Never write to the database, expose credentials or raw error traces, publish private hunting information, or claim legal hunting hours or guaranteed outcomes. Empty results and failures receive plain-language messages.

**Freshness and completion:** At the top, show the last successful live sync and its age from `sync_runs`, excluding replays. Warn when older than 12 hours or unavailable; show per-town coverage limitations. Twelve hours is the expected refresh interval, not a guaranteed maximum. Cache reads with `st.cache_data` for five minutes and explain the tradeoff in the README. Include required Visual Crossing attribution, a student-project About section, and the Render free-tier wake-up notice. Done means both views work, filters change parameterized queries, three displayed numbers are independently verified, reader permissions are tested, and deployment/local-run instructions are documented.

**November 29 schedule update:** After my timed use showed 13.4-hour-old data,
I approved hourly freshness checks with API refreshes due at 10 hours. The
12-hour website warning remains. Scheduled timing is still not guaranteed.
