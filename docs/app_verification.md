# App verification — Milestone 4

## Three displayed numbers checked against Supabase

On **November 28, 2026**, I opened the local website, selected **November 29,
2026**, **Morning**, **Hourly detail**, and **Marquette**. The hourly table
included the hunt window and its one-hour buffer on both sides. I compared
three numbers in the **8:00 a.m. CST** row with a direct Supabase query.

| Displayed value | Local website screenshot | Direct SQL result | Match? |
|---|---:|---:|---|
| Temperature | 36.6°F | 36.6°F | Yes |
| Wind speed | 21.3 mph | 21.3 mph | Yes |
| Wind direction, degrees FROM | 333° | 333.0° | Yes |

The website also displayed **NNW** for 333°, consistent with its 16-point
compass conversion. These are three fields from one location/hour, not three
independent time windows or checks of aggregated totals. All three matched;
no mismatch is invented for the assignment.

I ran this read-only SQL in Supabase's SQL Editor:

```sql
SELECT
    now() AS checked_at,
    w.valid_at AT TIME ZONE l.timezone AS local_time,
    w.temperature_f,
    w.wind_speed_mph,
    w.wind_direction_deg
FROM public.hourly_weather AS w
JOIN public.locations AS l
    ON l.location_id = w.location_id
WHERE l.name = 'Marquette, KS, United States'
  AND w.valid_at =
      TIMESTAMP '2026-11-29 08:00:00'
      AT TIME ZONE 'America/Chicago';
```

Result supplied from Supabase:

| checked_at (UTC) | local_time (CST) | temperature_f | wind_speed_mph | wind_direction_deg |
|---|---|---:|---:|---:|
| 2026-11-28 16:18:25.627394+00 | 2026-11-29 08:00:00 | 36.6 | 21.3 | 333.0 |

The measurement was **November 28 at 10:18:25 a.m. CST**. The website
screenshot showed a last successful live refresh of **November 27 at
10:45 p.m. CST**, about **11.5 hours old**. The website caches reads for five
minutes, so a later mismatch could reflect cache age or a newer sync. This
dated match verifies displayed stored values, not weather forecast accuracy.

The assistant transcribed this evidence from my screenshot and SQL output;
it did not independently rerun the live query.

## Public deployment and views

On November 29, 2026, Render successfully deployed commit `d4b8649` from
`main` on the free plan. I opened the public website and checked Town comparison
and Hourly detail. Both loaded weather data. The Marquette hourly view showed
8/8 hourly bins for November 29, Morning. The freshness banner warned that the
last successful live refresh was November 28 at 9:46 p.m. CST, 12.1 hours old.
This confirms the views loaded and the stale-data warning appeared; it does not
independently verify every displayed value.

Render showed both the main domain and `www` as verified with certificates
issued. I confirmed that [kanzahuntweather.me](https://kanzahuntweather.me)
loaded the app over HTTPS. Render also serves it at
[bsad6153-weaver.onrender.com](https://bsad6153-weaver.onrender.com).

## Write-denial test using the deployed reader credentials

On November 29, 2026, after deploying the app, I ran:

```bash
.venv/bin/python -B scripts/check_permissions.py
```

I ran this in my local Terminal. The script read `APP_DATABASE_URL` from my
local `.env`, the same connection value I had copied into Render's
`APP_DATABASE_URL`. This was a test using the deployed app's credentials,
not a command executed inside Render. No credential values are included here.

| Check | Result shown in Terminal |
|---|---|
| `SELECT current_user` | `app_reader` |
| `SELECT count(*) FROM public.hourly_weather` | Read succeeded: 2,385 hourly records |
| `DELETE FROM public.hourly_weather WHERE FALSE` | Permission denied, SQLSTATE `42501` |
| Zero-row INSERT into `public.locations` | Permission denied, SQLSTATE `42501` |

The INSERT statement was:

```sql
INSERT INTO public.locations (name, latitude, longitude, timezone)
SELECT 'permission_test', 0, 0, 'UTC' WHERE FALSE;
```

The script reported `PASS: read allowed; INSERT and DELETE denied.` Both write
probes targeted zero rows, and the script rolled back the test transactions.
No test changes were committed. These results check the named tables and
operations, not every possible database permission. The assistant transcribed
the result from my Terminal screenshot; it did not independently rerun the test.

## Remaining verification

- Guided code-tour review completed November 28; confirmed claims are marked
  ✔ in `docs/code_tour.md`. A later outdated line reference was corrected
  in writing from 325 to 329 after recording. The existing video remains
  unchanged and is not claimed to show that written correction.
- Review any further changes made after these deployment checks.
