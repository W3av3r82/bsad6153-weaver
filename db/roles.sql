-- Milestone 3: run as the database owner after reviewing this file.
-- No passwords belong in this file or Git history.
-- Set the app_reader password privately in Supabase, then store its Session
-- pooler connection in .env as APP_DATABASE_URL.
-- This script creates a NEW role; if it already exists, stop and inspect it.

BEGIN;

CREATE ROLE app_reader LOGIN
    NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOREPLICATION NOBYPASSRLS;

GRANT USAGE ON SCHEMA public TO app_reader;

-- Explicitly grant only SELECT on the project's data tables.
REVOKE ALL PRIVILEGES ON TABLE
    public.locations,
    public.daily_conditions,
    public.hourly_weather,
    public.stations,
    public.weather_station_links
FROM app_reader;

GRANT SELECT ON TABLE
    public.locations,
    public.daily_conditions,
    public.hourly_weather,
    public.stations,
    public.weather_station_links
TO app_reader;

-- No INSERT, UPDATE, DELETE, TRUNCATE, sequence, or table-creation grants.
-- PostgreSQL PUBLIC grants apply to all roles, even with NOINHERIT.
-- Verify effective permissions using the actual app_reader connection;
-- do not assume these grants alone prove read-only access.
-- Part C: db/sync_schema.sql grants SELECT on sync_runs and sync_state.
-- After those tables exist, run the following separately (not this CREATE ROLE again):
-- GRANT SELECT ON public.sync_runs, public.sync_state TO app_reader;

COMMIT;

-- Milestone 6: after the agent and sync tables exist, NEW installations only.
-- Existing databases: run agent_roles.sql instead; do not recreate app_reader.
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
