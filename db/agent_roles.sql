-- Milestone 6 grants for the EXISTING database. Apply AFTER agent_schema.sql.
-- Run once as database owner; an existing agent_writer causes an error so inspect it.
-- Set its password PRIVATELY in Supabase; never write it here.
BEGIN;

CREATE ROLE agent_writer LOGIN
    NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOREPLICATION NOBYPASSRLS;
GRANT USAGE ON SCHEMA public TO agent_writer;

REVOKE ALL PRIVILEGES ON TABLE
    public.locations, public.daily_conditions, public.hourly_weather,
    public.stations, public.weather_station_links, public.sync_runs,
    public.sync_state, public.agent_runs, public.agent_proposals
FROM agent_writer;

-- Remove inherited PUBLIC table access on the new private proposal/run tables.
REVOKE ALL PRIVILEGES ON public.agent_runs, public.agent_proposals FROM PUBLIC;
REVOKE ALL PRIVILEGES ON public.agent_runs, public.agent_proposals FROM anon, authenticated;
REVOKE ALL PRIVILEGES ON public.agent_runs, public.agent_proposals FROM app_reader;

GRANT SELECT ON
    public.locations, public.daily_conditions, public.hourly_weather,
    public.stations, public.weather_station_links, public.sync_runs,
    public.sync_state, public.agent_runs, public.agent_proposals
TO agent_writer;
GRANT INSERT, UPDATE ON public.agent_runs TO agent_writer;
-- No status, created_at, review fields, IDs or proposal UPDATE permission.
GRANT INSERT (run_id, content, evidence) ON public.agent_proposals TO agent_writer;

GRANT SELECT ON public.agent_runs, public.agent_proposals TO app_reader;
-- Only the separate signed-in HUMAN review function may use this grant.
-- Existing weather/chat tool connections keep default_transaction_read_only=on.
GRANT UPDATE (status, reviewed_at, reviewer_note) ON public.agent_proposals TO app_reader;

-- No sequence grants needed for GENERATED ALWAYS AS IDENTITY columns.
-- No new weather-table writes, DELETE, TRUNCATE, schema CREATE or role memberships.
-- Effective access must still be proved through both actual login connections.
COMMIT;
