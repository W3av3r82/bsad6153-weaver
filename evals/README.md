# evals/

How you prove your system gives correct answers.

| Week | File | What it does |
|---|---|---|
| 3 | `golden_questions.csv` | 15+ questions with columns `id, question, category, reference_sql, correct_behavior, source` |
| 3 | `check_reference.py` | Runs every reference query as `app_reader` and confirms each one succeeds |
| 5 | `run_evals.py` | Asks your chatbot every golden question; records answer, tool calls, tokens, cost, time, and the reference result |
| 5&ndash;7 | `results/weekN.csv` | One results file per evaluation run, graded by you |

Reference answers are SQL, not fixed values, because your data keeps syncing.

## Milestone 5 runner — review before live use

`run_evals.py` imports the same `chatbot.ask` used by the local site. Preview:

```bash
.venv/bin/python -B evals/run_evals.py --hunt-date 2026-12-06
```

December 6 is a preview scenario, not a claim that a live evaluation has run.
The original 15 questions are preserved. For the 11 reference-query questions,
the submitted prompt includes the selected local date and the reference SQL's
sunrise-to-noon scenario, with the 72-hour prior-rain and one-hour post-hunt
lookahead conventions. This differs from the website's sunrise-minus-30-minute
planning window. Missing personal preferences remain unspecified. Four decline
questions stay unchanged. Both original and submitted question are saved.

After reviewing the code and confirming the date/scenario, add `--run` to use
Groq allowance and execute the reviewed SELECTs as app_reader. The preview does
neither. The runner saves each completed row in `evals/results/m5.csv`, refuses
to overwrite existing results/grades, waits 65 seconds between questions and
retries rate-limited questions at most three times with increasing waits.
A normal 15-question run needs at least about 15 minutes. Long answers may
still hit the free token limit; that outcome is recorded rather than hidden.

Each row contains the answer, full tool results/arguments, attempt traces,
tokens across attempts, $0 free-tier cost, elapsed time including retries,
reference SQL and its captured result, timestamps, and expected behavior.
References and chatbot tools use separate read-only transactions: a sync
between them can change the underlying data. Compare timestamps/IDs and rerun
an affected question rather than assume a changed forecast is a model error.
The row cap is 5,000 for reference results; oversized/unavailable references
stop before spending model quota. Empty results are saved explicitly.

`grade` and `reason` are always blank. The student must read the runner,
check two reference rows by hand, and grade all 15 answers independently using
correct, partial, wrong, declined_correctly, should_have_declined or
declined_wrongly. No automatic grading is implemented.

Offline checks:

```bash
.venv/bin/python -B -m unittest discover -s evals -p 'test*.py'
```
