# Milestone 6 trace review

## Three observed input scenarios

| Run | Input | Recorded result | Model tokens in/out | Proposal / human decision |
|---|---|---|---|---|
| 4 | Both towns, December 8, 2026, Morning; lighter-wind preference | Success, eight steps | 1,789 / 166 | Proposal 2 created pending; Joshua later accepted with his own note |
| 5 | Both towns, December 9, 2026, Afternoon; preferences blank | Success, eight steps | 1,719 / 178 | Proposal 3 created pending; Joshua later rejected with his own note |
| 6 | Both towns, December 9, 2027, Morning | Declined, four steps; no proposal | 0 / 0 | No review action available |

All recorded free-tier costs were $0. Outcomes were verified using actual
app_reader SELECTs. Run 4 began as an assistant smoke test; runs 5–6 were
initiated through the UI. Joshua confirmed the run 6 zero-token trace in chat.
Reviewer notes remain in the private database and are not copied here.

## Chosen trace: run 4 — factual steps for guided review

This is a fixed workflow. Python decides the sequence; the model only writes
the explanation in step 6. The table below records what happened. Joshua reviewed the listed steps in two groups: he said “all good” for
steps 1–4 and “looks good” for steps 5–8, when also asked about wasted work
or misread results. No such issue was reported. These are guided judgments,
not a separate numerical audit of every proposal fact.

| Step | Operation | What the trace records | Joshua's judgment |
|---|---|---|---|
| 1 | validate_inputs | Validated the explicit date, supported towns/window and bounded preference input | Sensible — “all good” (guided steps 1–4 review) |
| 2 | get_data_freshness | Read freshness; stale results produce an age warning rather than blocking retrieval | Sensible — “all good” (guided steps 1–4 review) |
| 3 | get_sun_and_moon | Read each selected town's astronomy for boundaries and the proposal | Sensible — “all good” (guided steps 1–4 review) |
| 4 | get_weather | Retrieved matching stored conditions, missingness and source labels | Sensible — “all good” (guided steps 1–4 review) |
| 5 | reserve_budget | Reserved a bounded single model request against the cost/output limits | Sensible — “looks good” (guided steps 5–8 review) |
| 6 | explain_once | One qualitative explanation, with 1,789 input and 166 output tokens | Sensible — “looks good” (guided steps 5–8 review) |
| 7 | validate_evidence | Checked typed citations were retrieved for this run and covered each selected town | Sensible — “looks good” (guided steps 5–8 review) |
| 8 | save_proposal | Rechecked evidence existence in the database, saved proposal 2 pending, finalized run success atomically | Sensible — “looks good” (guided steps 5–8 review) |

Acceptance occurred later through the separate human UI; it was not an agent
step. A rejected proposal can still have run status success: generation and
human acceptance are distinct outcomes.

## Trace-driven development change: runs 3 to 4

Run 3 retrieved weather and reached the model, then failed validation before
saving a proposal. Its saved explanation repeated a numeric calendar date,
which violated the design's separation of code-generated exact facts from
qualitative model explanation. The IDs themselves were not identified as the
cause of that rejection. The assistant inspected that saved draft, clarified
the prompt to avoid numerical dates/quantities and restating astronomy, and
retained the validation check. Run 4 then passed and saved a pending proposal.
Both traces remain in agent_runs. This is a targeted before/after observation,
not proof the prompt guarantees compliance on every future run.

An earlier assembly bug in run 2 also remains logged: a duplicate town keyword
stopped the workflow before a model call. The fixture was updated to include
the real tool's town field and the merge was corrected.

The assistant identified and corrected these development issues. Joshua has now reviewed the successful run's steps as recorded above.
He also confirmed the explanation/facts separation made sense after reviewing
the run 3 rejection and run 4 success. This does not guarantee future compliance. These notes are Milestone 6 trace documentation, not the no-AI usage
log or classmate-test notes for 7.3.
