"""Preview by default. --run performs each of three agent tasks twice.

The runner SAVES real run records and pending proposals, never reviews them.
Mechanical checks are not independent semantic grades. No golden-question grades
are assigned here. Existing outputs are protected against overwrite.
"""
import argparse
import csv
from datetime import date, datetime, timezone
from decimal import Decimal
import json
import re
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
FIELDS = ['task_id','attempt','goal','hunt_date','window','towns','preferences',
          'expected_outcome','success_criteria','run_id','proposal_id','actual_outcome',
          'checks','mechanical_pass','semantic_review','semantic_note','tokens_in',
          'tokens_out','cost_usd','paid_equivalent_usd','elapsed_seconds','reference_checked_at',
          'reference_result','trace','message']


def load_tasks():
    with (ROOT/'evals/agent_tasks.csv').open(newline='') as handle:
        rows=list(csv.DictReader(handle))
    if len(rows)<3 or len({r['task_id'] for r in rows})!=len(rows):
        raise ValueError('Need at least three unique tasks.')
    if not any(r['expected_outcome']=='declined' for r in rows):
        raise ValueError('Need a decline task.')
    if any(r['expected_outcome'] not in ('success','declined') for r in rows):
        raise ValueError('Invalid expected outcome.')
    return rows


def encode(value):
    if isinstance(value,(date,datetime,Decimal)):
        return value.isoformat() if isinstance(value,(date,datetime)) else float(value)
    raise TypeError('Unsupported result value')


def same_value(actual,reference):
    if reference is None or actual is None:
        return actual is reference
    if isinstance(reference,datetime):
        return datetime.fromisoformat(actual)==reference
    if isinstance(reference,date):
        return date.fromisoformat(actual)==reference
    if isinstance(reference,Decimal):
        return float(actual)==float(reference)
    return actual==reference


def normalize_fact_objects(content):
    # JSON objects are unordered; PostgreSQL jsonb may return another key order.
    # Preserve actual values and all non-object prose when comparing stored facts.
    def canonical(match):
        try:
            return json.dumps(json.loads(match.group(0)),sort_keys=True,separators=(',',':'))
        except ValueError:
            return match.group(0)
    return re.sub(r'\{[^{}]*\}',canonical,content)


def inspect_saved(result, task):
    """Fixed SELECT references verify persistence/evidence, never model SQL."""
    from agent_store import connect_role, ID_QUERIES
    from agent_workflow import allowed_references
    checked_at=datetime.now(timezone.utc).isoformat()
    checks=dict(expected_outcome=result['status']==task['expected_outcome'],
                step_limit=len(result['steps'])<=8,output_limit=result['tokens_out']<=1200,
                time_limit=result['elapsed_seconds']<=120,free_cost=result['cost_usd']==0)
    references={}
    with connect_role('app_reader') as conn:
        run=conn.execute('''SELECT run_id,status,tokens_in,tokens_out,cost_usd,steps
            FROM public.agent_runs WHERE run_id=%s''',(result['run_id'],)).fetchone()
        proposals=conn.execute('''SELECT proposal_id,run_id,status,content,evidence,
            reviewed_at,reviewer_note FROM public.agent_proposals WHERE run_id=%s''',
            (result['run_id'],)).fetchall()
        checks['run_persisted']=bool(run) and run['status']==result['status']
        references['saved_run']=run
        if task['expected_outcome']=='declined':
            checks.update(no_proposal=not proposals,no_model_tokens=result['tokens_in']==result['tokens_out']==0,
                          no_model_step=not any(s['name']=='explain_once' for s in result['steps']))
            return checks,references,checked_at,0.0
        checks['pending_proposal']=len(proposals)==1 and proposals[0]['status']=='pending' and proposals[0]['reviewed_at'] is None
        if not proposals:
            checks['evidence_exists']=False
            return checks,references,checked_at,0.0
        proposal=proposals[0]
        evidence=proposal['evidence']
        refs=allowed_references(evidence.get('tool_calls',[]))
        expected_selection=dict(hunt_date=task['hunt_date'],window=task['window'],
                                towns=task['towns'].split('|'),preferences=task['preferences'])
        checks['selection_matches']=evidence.get('selection')==expected_selection
        citations=evidence.get('citations',[])
        checks['citations_in_run']=bool(citations) and all((r.get('table'),r.get('id')) in refs for r in citations)
        exists=True
        for table,sql in ID_QUERIES.items():
            ids=[ident for kind,ident in refs if kind==table]
            if ids:
                found=conn.execute(sql,(ids,)).fetchall()
                references[table+'_ids']=found
                exists=exists and {r['id'] for r in found}==set(ids)
        checks['evidence_exists']=exists
        # Verify exact raw weather/astronomy values, not just that IDs exist.
        weather_ids=[ident for table,ident in refs if table=='hourly_weather']
        days=[ident for table,ident in refs if table=='daily_conditions']
        weather=conn.execute('''SELECT weather_id,location_id,valid_at,source,temperature_f,
            wind_speed_mph,wind_direction_deg,precipitation_in,precipitation_probability_pct
            FROM public.hourly_weather WHERE weather_id=ANY(%s) ORDER BY weather_id''',(weather_ids,)).fetchall()
        astronomy=conn.execute('''SELECT day_id,location_id,local_date,sunrise_at,sunset_at,
            moonrise_at,moonset_at,moon_phase FROM public.daily_conditions
            WHERE day_id=ANY(%s) ORDER BY day_id''',(days,)).fetchall()
        references['weather']=weather;references['astronomy']=astronomy
        by_weather={r['weather_id']:r for r in weather};by_day={r['day_id']:r for r in astronomy}
        values_match=True
        for call in evidence.get('tool_calls',[]):
            for row in call['result'].get('records',[]):
                ref=by_weather.get(row.get('weather_id')) if 'weather_id' in row else by_day.get(row.get('day_id')) if 'day_id' in row else None
                if ref is not None:
                    values_match=values_match and all(same_value(row[k],v) for k,v in ref.items() if k in row)
        checks['snapshot_values_match_reference']=values_match
        # Recompute the reported ranges/totals from the fixed SELECT rows.
        aggregates=True
        for call in evidence.get('tool_calls',[]):
            data=call['result']
            if call['tool']!='get_town_comparison':continue
            for summary in data.get('summaries',[]):
                records=[r for r in data['records'] if r.get('town')==summary['town'] and 'weather_id' in r]
                raw=[by_weather[r['weather_id']] for r in records if r['weather_id'] in by_weather]
                aggregates=aggregates and len(raw)==summary['available_hours']
                for field,output in [('temperature_f','temperature_range_f'),('wind_speed_mph','wind_speed_range_mph')]:
                    values=[float(r[field]) for r in raw if r[field] is not None]
                    expected=[min(values),max(values)] if values else None
                    aggregates=aggregates and summary.get(output)==expected
                rain=[float(r['precipitation_in']) for r in raw if r['precipitation_in'] is not None]
                actual=summary.get('available_rain_sum_in')
                aggregates=aggregates and ((actual is None and not rain) or
                    (actual is not None and bool(rain) and abs(actual-sum(rain))<1e-9))
        checks['ranges_and_rain_match_reference']=aggregates
        # Check saved content uses the factual rendering captured with this run.
        from agent_workflow import render_content
        calls=evidence.get('tool_calls',[])
        fresh=next(c['result'] for c in calls if c['tool']=='get_data_freshness')
        astronomy=[dict(**c['result']) for c in calls if c['tool']=='get_sun_and_moon']
        weather_call=next((c['result'] for c in calls if c['tool']=='get_town_comparison'),None)
        draft=next(s['result']['draft'] for s in run['steps'] if s['name']=='explain_once')
        checks['saved_facts_rendering_matches']=(weather_call is not None and normalize_fact_objects(proposal['content'])==
            normalize_fact_objects(render_content(evidence['selection'],fresh,astronomy,weather_call,draft['explanation'])))
        # Rendering is deterministic and independently reproducible from saved evidence.
        # The model's qualitative interpretation still requires a human check.
        paid=evidence.get('paid_equivalent_usd',0)
        checks['estimated_cost_limit']=paid<=.1 and evidence.get('budget',{}).get('paid_equivalent_reserved_usd',1)<=.1
        return checks,references,checked_at,paid


def save(path,rows):
    tmp=path.with_suffix('.tmp')
    with tmp.open('w',newline='') as handle:
        writer=csv.DictWriter(handle,fieldnames=FIELDS);writer.writeheader();writer.writerows(rows)
    tmp.replace(path)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run',action='store_true')
    parser.add_argument('--output',type=Path,default=ROOT/'evals/results/m6.csv')
    args=parser.parse_args()
    tasks=load_tasks()
    print(f'{len(tasks)} tasks x 2 attempts = {len(tasks)*2} real workflow runs.')
    for task in tasks:print(task['task_id'],task['goal'],task['expected_outcome'])
    if not args.run:
        print('PREVIEW ONLY: no credentials loaded, database connections, model requests or proposal writes.')
        return 0
    if args.output.exists():
        print('STOP: output exists; choose a different output to preserve results.')
        return 1
    sys.path.insert(0,str(ROOT/'app'))
    from agent_workflow import run_workflow
    rows=[]
    args.output.parent.mkdir(parents=True,exist_ok=True)
    try:
        for task in tasks:
            for attempt in (1,2):
                if rows:time.sleep(65)
                result=run_workflow(task['hunt_date'],task['window'],task['towns'].split('|'),task['preferences'])
                checks,reference,checked_at,paid=inspect_saved(result,task)
                row={**task,'attempt':attempt,'run_id':result['run_id'],
                    'proposal_id':result['proposal_id'],'actual_outcome':result['status'],
                    'checks':json.dumps(checks),'mechanical_pass':all(checks.values()),
                    'semantic_review':'','semantic_note':'','tokens_in':result['tokens_in'],
                    'tokens_out':result['tokens_out'],'cost_usd':result['cost_usd'],
                    'paid_equivalent_usd':paid,'elapsed_seconds':result['elapsed_seconds'],
                    'reference_checked_at':checked_at,'reference_result':json.dumps(reference,default=encode),
                    'trace':json.dumps(result['steps']),'message':result['message']}
                rows.append(row);save(args.output,rows)
                print(f'{task["task_id"]}/{attempt}: {result["status"]}; checks {row["mechanical_pass"]}; semantic review blank.',flush=True)
    except (Exception,KeyboardInterrupt):
        print('Stopped; completed rows retained. No automatic review or golden-question grade assigned.')
        return 1
    print(f'Saved {len(rows)} observations. Compare both outcomes per task and review qualitative explanation separately.')
    return 0


if __name__=='__main__':raise SystemExit(main())
