-- Reviewed hardening for this direct-PostgreSQL application.
-- Run as owner in Supabase SQL Editor. Does not enable Data API or RLS.
-- Our app uses app_reader / agent_writer, not anon / authenticated.
-- No rows, tables, roles or app-role grants are changed.
BEGIN;
REVOKE ALL PRIVILEGES ON TABLE
    public.locations,
    public.daily_conditions,
    public.hourly_weather,
    public.stations,
    public.weather_station_links,
    public.sync_runs,
    public.sync_state,
    public.agent_runs,
    public.agent_proposals
FROM anon, authenticated;
COMMIT;
