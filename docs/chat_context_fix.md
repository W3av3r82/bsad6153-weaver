# Chatbot context and lookup reuse — December 10, 2026

Technical evidence, not a replacement for student usage analysis or user-test notes.

The complete [December 9 rerun](../evals/results/m6_full_rerun_2026-12-09.csv) saved 15 ungraded answers: six `context_limit`, nine `ok` technical statuses. `ok` does not mean a correct answer. The six size failures occurred after records were retrieved; the application's conservative 7,600-token estimate stopped the next request, rather than Groq rejecting it.

Changes:
- Consolidate repeated instructions while retaining explicit declines plus alternatives, stale-data continuation, coverage/source semantics, read-only boundaries and preference rules.
- Keep full records, nulls, source IDs and code-computed summaries. Express timestamp instants in America/Chicago for the model; original representations remain in the raw trace.
- Reuse exact allowlisted public-weather tool lookups within the signed-in browser session for at most five minutes. Every question checks database freshness independently; changed sync records invalidate the cache. Changed arguments require another lookup. Errors and empty results are not cached. Sign-out clears the cache; storage is bounded to 32 entries. Reused results carry original retrieval time in cache_info. Reuse saves database work, not provider context; prompt consolidation fixes the recorded size failures.
- Do not raise token, tool, session or provider limits. Do not reuse previous user questions or personalized answers as context. Manual database edits without a new sync marker may take up to five minutes to appear in reused lookups.

Validation:
- 57 app tests and 13 evaluation tests pass. New tests cover exact reuse, fresh checks each question, sync change, scope change, expiry, failure exclusion, trace isolation and DST-aware timestamp conversion.
- Replay the six formerly blocked recorded context packages through the same estimator: Q01 7,006; Q02 7,018; Q05 7,014; Q07 7,013; Q09 7,009; Q10 7,015, all below the unchanged 7,600 guard. This is a size check, not semantic grading or a full live rerun.
- [Initial targeted checks](../evals/results/m6_context_fix_2026-12-10.csv): Q01 returned data but mislabeled UTC as local; Q09 had a database-tool error; Q12 explicitly declined a guaranteed buck encounter and offered weather.
- [Instruction-only timezone repeat](../evals/results/m6_context_fix_checked_2026-12-10.csv) retained the timezone error and a Q09 tool failure. Neither attempt is hidden.
- [Final local-time-context checks](../evals/results/m6_context_fix_localtime_2026-12-10.csv): Q01 and Q09 returned answers with technical status ok instead of context_limit. Q01 still contains interpretation inaccuracies (including a temperature-gap description inconsistent with its own table); student grades remain blank. This fix does not establish a fully correct evaluation or justify Green for grounding.

These targeted checks preserve earlier failures; they are not a second complete 15-question rerun. The student must grade answers against references independently.
