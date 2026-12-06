"""Preview first; --run asks the same chatbot as the app. Grades stay blank.

.venv/bin/python -B evals/run_evals.py --hunt-date YYYY-MM-DD
Add --run only after reviewing the scenario and code. No weather API calls or DB writes.
"""
import argparse
import csv
from datetime import date, datetime, timezone
import json
from pathlib import Path
import sys
import time

from check_reference import ROOT, encode, load_questions

FIELDS = ['id', 'question', 'category', 'correct_behavior', 'hunt_date', 'submitted_question',
          'reference_sql', 'reference_as_of', 'reference_status', 'reference_result',
          'reference_row_count', 'answer', 'status', 'tool_calls', 'attempts', 'input_tokens',
          'output_tokens', 'cost_usd', 'response_seconds', 'model', 'grade', 'reason']
MAX_REFERENCE_ROWS = 5000
MAX_ATTEMPTS = 3
PAUSE_SECONDS = 65  # conservative pacing for the observed free token-per-minute limit


def submitted_question(question, hunt_date):
    # Preserve original question; make reference-query parameters visible to the model.
    # Decline questions get no invented date or success premise.
    if question['category'] == 'should_decline':
        return question['question']
    return (question['question']+'\n\nEvaluation scenario: the local hunt date is '
            +hunt_date.isoformat()+'. The planned window is sunrise to noon in each town '
            '(America/Chicago): include the hourly reading at or before sunrise through '
            'the noon reading inclusive; exclude the noon-to-one rain bin from hunt totals. '
            'For previous-rain questions, use 72 hourly bins before sunrise; for '
            'post-hunt rain, look one hour beyond noon. No personal tolerances, '
            'hunting method, equipment, or definition of significant rainfall have been supplied. '
            'Ask for those if needed; do not invent them.')


def reference_result(question, hunt_date):
    """Execute repository-reviewed reference SQL only, never model-written SQL."""
    if not question['reference_sql']:
        return dict(reference_as_of='', reference_status='not_applicable_should_decline',
                    reference_result='', reference_row_count=0)
    from chat_tools import _reader
    as_of = datetime.now(timezone.utc)
    try:
        with _reader() as conn:
            rows = conn.execute(question['reference_sql'], dict(hunt_date=hunt_date, as_of=as_of)).fetchmany(MAX_REFERENCE_ROWS+1)
            if len(rows) > MAX_REFERENCE_ROWS:
                return dict(reference_as_of=as_of.isoformat(), reference_status='oversized',
                            reference_result='', reference_row_count=0)
            return dict(reference_as_of=as_of.isoformat(), reference_status='ok' if rows else 'empty',
                        reference_result=json.dumps(rows, default=encode), reference_row_count=len(rows))
    except Exception:
        return dict(reference_as_of=as_of.isoformat(), reference_status='unavailable',
                    reference_result='', reference_row_count=0)


def ask_with_retries(prompt, ask, sleep=time.sleep):
    attempts = []
    for attempt in range(MAX_ATTEMPTS):
        result = ask(prompt)
        attempts.append(result)
        if result['status'] != 'rate_limited' or attempt == MAX_ATTEMPTS-1:
            break
        sleep(PAUSE_SECONDS*(attempt+1))
    return result, attempts


def evaluate(question, hunt_date, ask, sleep=time.sleep):
    prompt = submitted_question(question, hunt_date)
    reference = reference_result(question, hunt_date)
    if reference['reference_status'] in ('unavailable', 'oversized'):
        # Fail early rather than spend quota on a question lacking a reference snapshot.
        raise RuntimeError('Reference unavailable; evaluation stopped before provider call.')
    began = time.monotonic()
    result, attempts = ask_with_retries(prompt, ask, sleep)
    return dict(id=question['id'], question=question['question'], category=question['category'],
                correct_behavior=question['correct_behavior'], hunt_date=hunt_date.isoformat(),
                submitted_question=prompt, reference_sql=question['reference_sql'], **reference,
                answer=result['answer'], status=result['status'], tool_calls=json.dumps(result['trace']),
                attempts=json.dumps(attempts),
                input_tokens=sum(a['input_tokens'] for a in attempts),
                output_tokens=sum(a['output_tokens'] for a in attempts), cost_usd=0.0,
                response_seconds=round(time.monotonic()-began, 3), model=result['model'],
                grade='', reason='')


def save_rows(path, rows):
    # Replace only this run's temporary file; refusing existing output happens before run.
    temporary = path.with_suffix('.tmp')
    with temporary.open('w', newline='', encoding='utf-8') as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    temporary.replace(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--hunt-date', type=date.fromisoformat, required=True)
    parser.add_argument('--run', action='store_true')
    parser.add_argument('--ids', nargs='+', help='Rerun selected question IDs; originals remain unchanged.')
    parser.add_argument('--output', type=Path, default=ROOT/'evals/results/m5.csv')
    args = parser.parse_args()
    questions = load_questions(ROOT/'evals/golden_questions.csv')
    if args.ids:
        unknown = set(args.ids)-{q['id'] for q in questions}
        if unknown:
            parser.error('Unknown question IDs: '+', '.join(sorted(unknown)))
        questions = [q for q in questions if q['id'] in args.ids]
    prompts = [submitted_question(q, args.hunt_date) for q in questions]
    print(f'{len(questions)} questions; {sum(bool(q["reference_sql"]) for q in questions)} reference queries; hunt date {args.hunt_date}')
    print('Scenario: hourly reading at/before sunrise through noon inclusive; noon rain bin outside hunt totals. Previous 72 bins and one-hour lookahead only when requested.')
    print(questions[0]['id']+' submitted text:\n'+prompts[0])
    print('Reference snapshot is read immediately before each answer; model tools use separate read-only transactions. A sync between them can change values; inspect timestamps and record IDs when grading.')
    if not args.run:
        print('PREVIEW ONLY: no credentials loaded, database connections or provider requests.')
        return 0
    if args.output.exists():
        print('STOP: output already exists. Keep existing grades; choose another --output file.')
        return 1
    sys.path.insert(0, str(ROOT/'app'))
    from chatbot import ask, MAX_QUESTION_CHARS
    if any(len(prompt) > MAX_QUESTION_CHARS for prompt in prompts):
        print('STOP: an evaluation question exceeds the app character limit.')
        return 1
    args.output.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    try:
        for index, question in enumerate(questions):
            if index:
                time.sleep(PAUSE_SECONDS)
            rows.append(evaluate(question, args.hunt_date, ask))
            save_rows(args.output, rows)
            print(f'{question["id"]}: captured ({rows[-1]["status"]}); grade left blank.', flush=True)
    except (Exception, KeyboardInterrupt):
        print('Stopped. Completed rows remain saved; no automatic grades assigned. Check setup privately before retrying.')
        return 1
    print(f'Saved {len(rows)} ungraded rows to {args.output}. Read answers against reference results and correct_behavior; supply your own grades and reasons.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
