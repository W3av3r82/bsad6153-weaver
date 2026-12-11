# Usage Log (Weeks 4&ndash;8)

Every time you use your own system for a real decision, add a row using the same columns as
your baseline log. Before the website is available, record the status checks, scripts, or
queries you ran in the "What I used" column. Time yourself so you can compare with your baseline.

| Date | What I was deciding | What I used (site / script / queries) | Time (min) | Did it help? Why or why not? | What I wished I knew | Confidence (1&ndash;5) |
|---|---|---|---|---|---|---|
| 2026-11-23 | Whether to hunt Marquette or Elk City on Thursday morning, November 26 | Ran forecast-freshness checks from db/sync_status.sql and assisted SQL queries in Supabase comparing morning weather and astronomy, the preceding 72-hour precipitation forecast, and weather through Thursday night | 8 min, 41 sec total, with AI assistance (8:16 initial comparison + 0:25 wider forecast check) | Yes; considerably easier. I favored Marquette because lighter wind and slightly colder temperatures suit my hunting style at this point in the season. Compared with my single 14:07 baseline, this trial saved 5:26 (about 38%). | I want a fast, simple snapshot of both locations showing wind, temperature, precipitation, moonrise/moonset, recent precipitation, and incoming weather. The follow-up query added the wider precipitation/weather forecast window; actual rainfall was not verified, and forecasts were sufficient for this planning decision. | 4/5 |
| 2026-11-29 | Which hunt time and location would be better for December 5 | I used kanzahuntweather.me to compare Marquette and Elk City for both morning and afternoon | 1 min, 28 sec | Yes. I compared both locations and hunt times and chose Marquette in the afternoon. | Nothing was confusing, but I would prefer the site to be more visually pleasing. I think that could help me compare the information faster. | 4/5 because forecasts can change and the data was more than 12 hours old |

| 2026-11-29 | For December 6, which place would be better for an all-day hunt? | I compared both towns on kanzahuntweather.me using the updated layout | 1 min, 14 sec | Yes. I chose Elk City. The updated layout made the data much easier to identify. | The data was 13.4 hours old, so I asked why it had not refreshed. | 4/5 based on the age of the data |

**Notes on anything that went wrong, or that I didn't trust:**

- This was one real planning trial with AI assistance locating and explaining queries and interpreting results. It does not establish independent-use savings, sustained adoption, or better hunting outcomes.
- Accessing the SQL editor and finding the results-limit control required guidance. The first wider-window export was limited to 100 rows; the full results were then obtained.
- The freshness check reported both locations had refreshed about four hours earlier and had forecast coverage beyond November 26. This checks refresh timing and coverage, not forecast accuracy.
- All records in the wider weather query were labeled `fcst`. They described forecast precipitation, not confirmed rainfall observations. I accepted forecasts for this decision.
- The original morning comparison did not include the wider precipitation/weather window. My reported additional time for that follow-up was 25 seconds, included in the 8:41 total.
- The total was above my current five-minute target. More timed real uses are needed; the 14:07 baseline is one observation, not an average.
- I might stop using the system if it takes longer, is difficult to access, produces confusing results, or requires repeated searches on other websites. My planned response is a public website with a simple two-location snapshot and a chatbot; this trial used Supabase queries, not that website.

**First timed website use — November 29:**

My question was, "Which is a better hunt time and location?" I looked at
December 5, 2026, compared both towns in the morning and afternoon, and selected
Marquette in the afternoon. It took 1 minute and 28 seconds. My confidence was
4/5 because forecasts can change and the data was older than 12 hours.

Compared with my 14:07 baseline, this use was 12:39 faster, about 90% less time.
That is one comparison, not proof that every decision will be that much faster.
I would like a more visually pleasing layout, and I think that could shave off
more time. I asked for a clearer visual layout after this use. The assistant built matching
weather cards and expandable context sections. I also asked for Sun and Moon
pictures, with the Moon showing the hunt-date phase and arrows for rise and set
with the times underneath. Those panels were added to the layout. I later checked the updated site and
recorded a second timed use below.

I also asked for the hourly table to become left-to-right tiles with the weather
inside each hour, a wind-direction arrow, and less repetition of Forecast. The
assistant built that follow-up. The arrow shows where the wind blows, while
FROM labels where it comes from. A shared forecast label is used when every
hour is a forecast; mixed sources keep their labels. My second timed use
below records my experience with the revised layout.

I then asked for a clock-like wind visual in the town comparison: an arrow for
the final direction and a fading trail back to the starting direction. The
assistant added a compass using consecutive available hourly readings,
with the last available hour labeled and gaps left unconnected. I noticed the
arrow initially pointed toward the source, which made an east wind look like
it was blowing east. I asked for a correction and confirmed the corrected
arrow. Both arrow and trail now show where the wind blows; FROM names its
origin. My second timed use records the updated layout, without proving that
the layout alone caused the shorter time.

**Second timed website use — November 29:**

My question was, "For Dec 6th, which place would be better for an all-day
hunt?" I chose Elk City. It took 1 minute and 14 seconds. My confidence was
4/5 because the data was 13.4 hours old. The updated layout made the data much
easier to identify.

That was 12:53 faster than my 14:07 baseline, about 91% less time. It was also
14 seconds faster than my first website use, but I answered a different
question, so that alone does not prove the layout caused the time savings.

## Corrected table supplied by me for the 7.3 review

Transcribed from my [corrected table](https://github.com/user-attachments/assets/89e1246b-3a5a-48c2-8321-725a36b2fe04). Values and Before/Between/After labels are copied as supplied, without recalculating the analysis. These rows consolidate uses described above; overlapping entries are not additional sessions. November 23 confidence is corrected to 4/5 as I confirmed.

| Use | Date | What I was deciding | Features used | Time (min, sec) | # seconds | Distrust/Errors | Confidence (1–5) | Summary shown in image |
|---|---|---|---|---|---|---|---|---|
| Before | 2026-10-28 | Which day to hunt this weekend | Several weather apps, lunar cycle website, sunrise sunset site | 14 min, 7 seconds | 847 | Not recorded | 4/5 | |
| Between | 2026-11-23 | Marquette or Elk City for November 26 morning | Supabase SQL with AI assistance | 8 min, 41 sec | 521 | Needed guidance; initial export limited to 100 rows; forecast rainfall not verified as observations | 4/5 | |
| Before | 2026-11-28 | Compare Marquette and Elk City for a December 2 hunt | Manual research on iPad; no project system or AI assistance; specific sources not recorded | 12 min, 2 seconds | 722 | Not recorded | 4/5 | Median Before (minutes) |
| Before | 2026-11-28 | Compare Marquette and Elk City for a December 6 hunt | Manual research on phone; no project system or AI assistance; specific sources not recorded | 13 min, 35 seconds | 815 | Not recorded | 4/5 | 13.5833333333333 |
| After | 2026-11-29 | Compare towns for an all-day hunt December 6 | Dashboard with updated layout | 74 | 74 | Data was 13.4 hours old; questioned delayed refresh | 4/5 | |
| After | 2026-11-29 | Which hunt time and location would be better for December 5 | I used kanzahuntweather.me dashboard to compare Marquette and Elk City for both morning and afternoon | 1 min, 28 sec | 88 | No | 4/5 | |
| After | 2026-12-04 | Which hunt time and location would be better for Dec 5 | I used kanzahuntweather.me dashboard to compare Marquette and Elk City for both morning and afternoon | 1 min, 21 sec | 81 | No | 5/5 | |
| After | 2026-12-05 | Which hunt time and location would be better for Dec 6 | I used kanzahuntweather.me dashboard to compare Marquette and Elk City for both morning and afternoon | 52 | 52 | No | 5/5 | |
| After | 2026-12-06 | What are the conditions for an all-day hunt at Marquette for Dec 7 | I used kanzahuntweather.me dashboard to evaluate conditions Marquette | 56 | 56 | No | 5/5 | |
| After | 2026-12-06 | Which hunt time and location would be better for Dec 12 | I used kanzahuntweather.me dashboard to compare Marquette and Elk City for both morning and afternoon | 49 | 49 | No | 5/5 | |
| After | 2026-12-08 | Which hunt time and location would be better for Dec 12 & 13 | I used kanzahuntweather.me dashboard to compare Marquette and Elk City for both morning and afternoon | 49 | 49 | No | 5/5 | |
| After | 2026-12-09 | Which hunt time and location would be better for Dec 19 & 20 | I used kanzahuntweather.me dashboard to compare Marquette and Elk City for both morning and afternoon | 55 | 55 | No | 5/5 | Median After (Seconds) |
| After | 2026-12-10 | What are the conditions for an all-day hunt at Marquette for Dec 12 | I used kanzahuntweather.me dashboard to evaluate conditions Marquette | 57 | 57 | No | 5/5 | 56 |
