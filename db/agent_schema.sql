-- Milestone 6 additive migration for the EXISTING database; review before running.
-- Run once as database owner in Supabase SQL Editor. No credentials in this file.
-- Do not rerun db/schema.sql on the populated database.
BEGIN;

CREATE TABLE public.agent_runs (
    run_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    started_at timestamptz NOT NULL DEFAULT now(),
    finished_at timestamptz,
    status text NOT NULL DEFAULT 'running'
        CHECK (status IN ('running', 'success', 'declined', 'stopped', 'failed')),
    goal text NOT NULL CHECK (char_length(goal) BETWEEN 1 AND 1000),
    steps jsonb NOT NULL DEFAULT '[]'::jsonb CHECK (jsonb_typeof(steps) = 'array'),
    tokens_in integer NOT NULL DEFAULT 0 CHECK (tokens_in >= 0),
    tokens_out integer NOT NULL DEFAULT 0 CHECK (tokens_out >= 0),
    cost_usd numeric NOT NULL DEFAULT 0 CHECK (cost_usd >= 0),
    CHECK ((status = 'running' AND finished_at IS NULL)
        OR (status <> 'running' AND finished_at IS NOT NULL)),
    CHECK (finished_at IS NULL OR finished_at >= started_at)
);

CREATE TABLE public.agent_proposals (
    proposal_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    run_id bigint NOT NULL REFERENCES public.agent_runs(run_id),
    created_at timestamptz NOT NULL DEFAULT now(),
    content text NOT NULL CHECK (char_length(content) BETWEEN 1 AND 12000),
    evidence jsonb NOT NULL CHECK (jsonb_typeof(evidence) = 'object'),
    status text NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'accepted', 'rejected')),
    reviewed_at timestamptz,
    reviewer_note text CHECK (char_length(reviewer_note) <= 1000),
    CHECK ((status = 'pending' AND reviewed_at IS NULL AND reviewer_note IS NULL)
        OR (status IN ('accepted', 'rejected') AND reviewed_at IS NOT NULL)),
    CHECK (reviewed_at IS NULL OR reviewed_at >= created_at)
);

COMMIT;
