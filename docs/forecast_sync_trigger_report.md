# Enabled scheduled workflow produces no new runs

Prepared November 29, 2026, for GitHub Support or Community. Not submitted.
Last checked: **November 30, 2026, 01:57 UTC / November 29, 7:57 p.m. CST**.

## Problem

My public repository's enabled forecast workflow runs successfully through
`workflow_dispatch`, but no new `schedule` runs appear after the last
scheduled run listed below. I understand cron execution is not exact; I am
asking whether the scheduler registration or associated actor has a problem.
There is no failed-run error message for the missing events because no run
record is visible.

- Account: `W3av3r82`
- Repository: https://github.com/W3av3r82/bsad6153-weaver
- Workflow: https://github.com/W3av3r82/bsad6153-weaver/blob/main/.github/workflows/sync.yml
- Workflow runs: https://github.com/W3av3r82/bsad6153-weaver/actions/workflows/sync.yml
- Workflow ID: `420851803`
- Default branch: `main`
- Current schedule: `42 * * * *` (UTC)

## Evidence and attempted recovery

1. The repository API reports public, not a fork, not archived, not disabled,
   and default branch `main`. The workflow file is present on `main`.
2. The workflow menu shows **Disable workflow**, indicating it is enabled.
3. The last visible scheduled run is
   [#25](https://github.com/W3av3r82/bsad6153-weaver/actions/runs/46221839612),
   created **2026-11-29 03:46:08 UTC** (November 28, 9:46 p.m. CST), successful.
4. The original schedule was `17 11,23 * * *`. It was changed to
   `17 * * * *` in commit `d94bbaa` after missing/delayed scheduled runs.
   Several subsequent hourly opportunities produced no visible run.
5. I changed the cron to `23 * * * *` through the GitHub web editor in commit
   [`065bbc6`](https://github.com/W3av3r82/bsad6153-weaver/commit/065bbc6bc51a146af90fc7393e1c0a26cf860eaa).
   GitHub identifies its author as `W3av3r82` and committer as `web-flow`.
   This was an attempted recovery following the documented cron-change step,
   not proof of an actor-account problem.
6. [Manual run #26](https://github.com/W3av3r82/bsad6153-weaver/actions/runs/46329316260)
   on that commit was created **2026-11-30 00:30:34 UTC** (November 29,
   6:30 p.m. CST) and succeeded. Both the freshness gate and weather-sync
   steps completed. Its log reports database Run 33 successful at 00:31:54 UTC:
   684 hours fetched, 48 inserted, 636 updated, `queryCost=2`.
7. The cron was subsequently changed to `42 * * * *` in commit `6321fd7`.
   No scheduled run for the **00:42 or 01:42 UTC** opportunities was visible
   at 01:57 UTC. The run collection still contained 26 runs, newest #26 manual.
8. All visible runs were completed; no queued/in-progress run was found to
   explain a concurrency backlog at the time of this check.

The API request used to inspect the run collection was:

```text
GET /repos/W3av3r82/bsad6153-weaver/actions/runs
```

## What the workflow does

An hourly job first checks database freshness. It calls the weather API only
when a successful live timestamp or either town's timestamp is missing or at
least 10 hours old. Fresh data skips the weather step. This step-level gate
cannot explain the absence of the whole workflow run: a fresh-data check
should still appear as a scheduled workflow with the weather step skipped.

The workflow has one job, `ubuntu-latest`, a 20-minute timeout, and concurrency
group `forecast-sync` with `cancel-in-progress: false`. There are no branch or
path filters on the schedule. Manual and scheduled events use the same code.

## Platform status and limits of the diagnosis

GitHub reported an [Actions incident](https://www.githubstatus.com/incidents/0fj57jwq889s)
from November 29, 03:22 to 03:48 UTC. This overlapped the last successful
scheduled run, but was resolved well before the later missing opportunities.
It does not prove the cause of the missing events.

[GitHub's troubleshooting guide](https://docs.github.com/en/actions/how-tos/troubleshoot-workflows)
documents delayed/dropped scheduled events and a stopped-schedule recovery
by changing cron. Neither a valid cron nor a manual success establishes that
automatic scheduling works. The exact internal cause remains unknown.

## Request

Could you check this workflow's schedule registration and associated actor,
and advise why no new scheduled run records are appearing? Please let me know
what additional non-secret diagnostics would help. No credentials or secret
values are included in this report.

## Interim operation

The manual freshness-gated run refreshed the data successfully. Manual runs
remain an interim option, not a verified fix for scheduling. The public site
retains its 12-hour stale-data warning. Avoid repeated manual runs while data
is fresh. Leave the hourly cron stable while investigating.

Submission route: use the [GitHub Support portal](https://support.github.com/)
if the account has applicable support access; otherwise use
[GitHub Community](https://github.com/orgs/community/discussions).
See [support eligibility and ticket guidance](https://docs.github.com/en/support/contacting-github-support/creating-a-support-ticket).
