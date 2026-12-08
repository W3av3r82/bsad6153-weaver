"""Read-only recheck after fixing the JSON-order checker. No workflow/model reruns.

Preserves original m6.csv. Default preview; --run writes m6_checked.csv with
fresh reference-query timestamps and original workflow times/tokens/outcomes.
"""
import argparse
import csv
import json
from pathlib import Path
import sys

from run_agent_evals import ROOT, load_tasks, inspect_saved, save, encode


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run',action='store_true')
    parser.add_argument('--input',type=Path,default=ROOT/'evals/results/m6.csv')
    parser.add_argument('--output',type=Path,default=ROOT/'evals/results/m6_checked.csv')
    args=parser.parse_args()
    with args.input.open(newline='') as handle:rows=list(csv.DictReader(handle))
    tasks={task['task_id']:task for task in load_tasks()}
    if len(rows)!=len(tasks)*2:
        print('STOP: original repeated evaluation is incomplete.');return 1
    if not args.run:
        print(f'PREVIEW: recheck {len(rows)} saved attempts; no model calls or database writes.');return 0
    if args.output.exists() or args.output.resolve()==args.input.resolve():
        print('STOP: protect existing output/original results.');return 1
    sys.path.insert(0,str(ROOT/'app'))
    # Loading workflow initializes local limited connection settings; no owner URL used.
    import agent_workflow
    checked=[]
    for row in rows:
        result=dict(run_id=int(row['run_id']),status=row['actual_outcome'],
            steps=json.loads(row['trace']),tokens_in=int(row['tokens_in']),tokens_out=int(row['tokens_out']),
            elapsed_seconds=float(row['elapsed_seconds']),cost_usd=float(row['cost_usd']))
        checks,reference,at,paid=inspect_saved(result,tasks[row['task_id']])
        reference['recheck_note']='JSON object order normalized; this is a reference recheck, not a new workflow attempt.'
        reference['original_evaluation_file']=args.input.name
        reference['original_checks']=json.loads(row['checks'])
        corrected={**row,'checks':json.dumps(checks),'mechanical_pass':all(checks.values()),
            'reference_checked_at':at,'reference_result':json.dumps(reference,default=encode),
            'paid_equivalent_usd':paid}
        assert corrected['semantic_review']==row['semantic_review'] and corrected['semantic_note']==row['semantic_note']
        checked.append(corrected);save(args.output,checked)
        print(row['task_id']+'/'+row['attempt']+': mechanical checks '+str(all(checks.values())),flush=True)
    return 0


if __name__=='__main__':raise SystemExit(main())
