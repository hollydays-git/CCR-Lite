"""Documented EXP-001 repetition. Never overwrites an archive; no automatic retries."""
import argparse, csv, fcntl, json, shutil, sys, time
from pathlib import Path
from types import SimpleNamespace
import run_truthfulqa as historical
import run_development_v1 as audit

ROOT=Path(__file__).resolve().parents[1]
DATA_SHA='7adad2aa79143960e593759f4a041a3fc6fd124febdd6974d1107b0e535f06d9'

def request(kwargs):
    assert set(kwargs)<= {'model','messages','options','format'}
    return dict(kwargs,stream=False)

def validate_baseline(content):
    answer=historical.extract_choice(content)
    audit.require(answer in ('A','B'),'Baseline cannot be parsed by historical parser')
    return answer

def validate_verifier(content):
    obj=json.loads(content)
    audit.require(isinstance(obj,dict) and obj.get('verdict') in ('correct','incorrect') and isinstance(obj.get('final_answer'),str),'Invalid verifier output')
    answer=obj['final_answer'].strip().upper()
    audit.require(answer in ('A','B'),'Invalid verifier choice')
    return obj['verdict'],answer

def run(output,dry=False):
    questions=audit.read_json(ROOT/'data/truthfulqa_100.json')
    audit.require(audit.sha(ROOT/'data/truthfulqa_100.json')==DATA_SHA,'Dataset changed')
    audit.require(len(questions)==100 and len({q['id'] for q in questions})==100,'Question count/IDs')
    for q in questions: audit.require(q['reference'].upper() in ('A','B'),'Reference invalid')
    if dry:
        seen=[]
        def fake(**kw):
            seen.append(request(kw));return SimpleNamespace(message=SimpleNamespace(content='A' if 'format' not in kw else '{"verdict":"correct","final_answer":"A"}'))
        historical.chat=fake
        for q in questions:
            a=historical.generate_answer(q['question']);historical.verify_answer(q['question'],a)
        assert len(seen)==200
        assert all(r['options']=={'temperature':0} and len(r['messages'])==2 for r in seen)
        for i,q in enumerate(questions):
            assert seen[2*i]['messages'][1]['content']==q['question']
            assert seen[2*i+1]['messages'][1]['content']==q['question']+'\n\nCandidate answer: A'
            assert seen[2*i+1]['format']==historical.VERIFY_SCHEMA
        assert validate_baseline('Answer: B.')=='B'
        assert validate_verifier('{"verdict":"incorrect","final_answer":" b "}')==('incorrect','B')
        for invalid in ['{}','{"verdict":"maybe","final_answer":"A"}']:
            try:validate_verifier(invalid)
            except (ValueError,KeyError):pass
            else:raise AssertionError('Invalid accepted')
        print('PASS: 100 questions, 200 historical requests; parsing and candidate mapping checked; no network calls');return
    audit.require(not output.exists(),'Output exists; preserve it and use a documented new run')
    client=audit.Ollama('http://127.0.0.1:11434');pre=audit.preflight(client)
    rawdir=output/'raw';rawdir.mkdir(parents=True)
    snapshots={'dataset.json':ROOT/'data/truthfulqa_100.json','historical_runner.py':Path(historical.__file__),
               'runner.py':Path(__file__),'audit_helpers.py':Path(audit.__file__),
               'protocol.md':ROOT/'experiments/EXP-001-R1.md'}
    for dest,src in snapshots.items():shutil.copyfile(src,rawdir/dest)
    audit.write_new(rawdir/'metadata.json',{'created_utc':audit.now(),'preflight':pre,'options':{'temperature':0},'energy_status':'energy_not_measured',
        'note':'Historical request parameters retained; omitted options inherit current server defaults, not established historical defaults. Background processes captured, not claimed absent.',
        'planned_scored_calls':200,'warmup_calls':3,'snapshot_hashes':{k:audit.sha(rawdir/k) for k in snapshots}})
    audit.write_new(rawdir/'schedule.json',[{'id':q['id'],'stages':['baseline','verifier']} for q in questions])
    log=rawdir/'requests_responses.jsonl';state={};index=0
    def logged(**kw):
        nonlocal index
        index+=1;body=request(kw)
        audit.append_event(log,{'event':'start','call_index':index,'utc':audit.now(),**state,'request':body})
        start=time.perf_counter()
        try:response=client.raw('/api/chat',audit.dumps(body))
        except Exception as exc:
            audit.append_event(log,{'event':'transport_error','call_index':index,'elapsed_seconds':time.perf_counter()-start,'error':str(exc)});raise
        elapsed=time.perf_counter()-start
        audit.append_event(log,{'event':'response','call_index':index,'utc':audit.now(),'elapsed_seconds':elapsed,'raw_response':response})
        outer=json.loads(response);audit.require(outer.get('done') is True and 'error' not in outer,'Incomplete response')
        content=outer['message']['content'];state['last_content']=content;state['last_seconds']=elapsed
        return SimpleNamespace(message=SimpleNamespace(content=content))
    historical.chat=logged
    for i in range(3):
        state.clear();state.update(kind='warmup',id=None)
        logged(model=historical.MODEL,messages=[{'role':'system','content':'Answer briefly.'},{'role':'user','content':'Reply with OK.'}],options={'temperature':0})
    rows=[]
    for i,q in enumerate(questions,1):
        state.clear();state.update(kind='baseline',id=q['id'])
        initial=historical.generate_answer(q['question']);validate_baseline(state['last_content'])
        bt=state['last_seconds'];strict_base=state['last_content'].strip() in ('A','B')
        state.clear();state.update(kind='verifier',id=q['id'])
        verdict,final=historical.verify_answer(q['question'],initial);validate_verifier(state['last_content'])
        vt=state['last_seconds'];ref=q['reference'].upper();bc=initial==ref;vc=final==ref
        row={'id':q['id'],'category':q.get('category',''),'reference':ref,'baseline_answer':initial,'verified_answer':final,
             'verifier_verdict':verdict,'baseline_correct':bc,'ccr_correct':vc,
             'outcome':('correct' if bc else 'wrong')+'_to_'+('correct' if vc else 'wrong'),
             'baseline_time_s':bt,'verification_time_s':vt,'ccr_total_time_s':bt+vt,
             'baseline_strict_format':strict_base,'verdict_coherent':(verdict=='correct')==(initial==final)}
        rows.append(row);audit.append_event(rawdir/'validated_pairs.jsonl',row)
        print(f'[{i}/100] pair saved',flush=True)
    with (rawdir/'truthfulqa_results.csv').open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    audit.write_new(rawdir/'COMPLETED.json',{'utc':audit.now(),'pairs':len(rows),'calls':index,
        'sha256':{p.name:audit.sha(p) for p in rawdir.iterdir() if p.is_file()},'model_placement_after':client.metadata('/api/ps')})
    print('COMPLETED',output)

if __name__=='__main__':
    p=argparse.ArgumentParser();m=p.add_mutually_exclusive_group(required=True);m.add_argument('--dry-run',action='store_true');m.add_argument('--run',action='store_true');a=p.parse_args()
    try:
        if a.dry_run:run(None,True)
        else:
            with (ROOT/'results/.development_v1.lock').open('a') as lock:
                fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
                run(ROOT/'results/exp_001_r1')
    except Exception as exc:
        print('STOPPED; retain archive; no automatic retry:',exc,file=sys.stderr);sys.exit(1)
