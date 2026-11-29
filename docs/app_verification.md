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

## Remaining verification

- Guided code-tour review completed November 28; confirmed claims are marked
  ✔ in `docs/code_tour.md`. No genuine ✘ was found; the screencast correction
  requirement remains unresolved rather than fabricated.
- Demonstrate write denial using the deployed app's credentials once Render
  is configured. Prior reader-account tests do not replace this deployment check.
- Review deployed behavior and any changes made after these local checks.
