"""Offline protocol-v1 analysis of sealed complete runs; never invokes a model."""
import argparse
from collections import Counter, defaultdict
import csv
import itertools
import json
import random
from pathlib import Path
from statistics import mean, median
import run_development_v1 as run


def percentile(values, fraction):
    values=sorted(values);pos=(len(values)-1)*fraction;i=int(pos);j=min(i+1,len(values)-1)
    return values[i]+(values[j]-values[i])*(pos-i)


def estimate(values, groups, replicates=10000):
    """Values keyed by eligible question ID; sample whole groups, weight questions."""
    if not values:return {'n':0,'groups':0,'estimate_pp':None,'ci95_pp':None}
    buckets=defaultdict(list)
    for qid,val in values.items():buckets[groups[qid]].append(val)
    aggregates=[(sum(buckets[k]),len(buckets[k])) for k in sorted(buckets,key=str)]
    rng=random.Random(6060);boots=[];n=len(aggregates)
    for _ in range(replicates):
        total=count=0
        for __ in range(n):
            s,c=aggregates[rng.randrange(n)];total+=s;count+=c
        boots.append(100*total/count)
    return {'n':len(values),'groups':n,'estimate_pp':100*sum(values.values())/len(values),
            'ci95_pp':[percentile(boots,.025),percentile(boots,.975)],'bootstrap_replicates':replicates,'seed':6060}


def load_run(path, stage):
    path=Path(path);plan,meta,records=run.completed_records(path,stage)
    run.require(meta['source_sha256']==run.sha(Path(run.__file__)), 'Analyze with the same runner version used to collect this archive')
    if 'runtime_amendment' in meta:
        import run_exp005_kernel43 as kernel43
        kernel43.audit_archive(path)
    questions={q['id']:q for q in run.read_json(path/'development_snapshot.json')}
    run.require(len(questions)==300,'Expected 300 archived questions')
    candidates=run.read_json(path/('candidates.json' if stage=='base' else 'candidate_snapshot.json'))
    by_id=defaultdict(dict);rows=[]
    for trial,result in zip(plan,records):
        if trial['kind']!='scored':continue
        qid=trial['id'];q=questions[qid];v=result['validation'];canonical=v.get('answer_canonical')
        reference='X' if q['reference']=='A' else 'Y';candidate='X' if candidates[qid]=='A' else 'Y'
        valid=v['valid'];baseline_correct=candidate==reference
        row={'id':qid,'legacy_id':q.get('legacy_id'),'group_id':q['group_id'],'condition':trial['condition'],
             'reference_canonical':reference,'candidate_canonical':candidate,'valid':valid,'invalid_reason':v.get('reason'),
             'answer_displayed':v.get('answer_displayed'),'answer_canonical':canonical,'verdict':v.get('verdict'),
             'coherent':v.get('coherent'),'first_position':v.get('first_position'),'baseline_correct':baseline_correct,
             'raw_correct':valid and canonical==reference,'candidate_agreement':canonical==candidate if valid else None,
             'elapsed_seconds':result['elapsed_seconds'],'attempt':result['attempt'],'extra_fields':v.get('extra_fields',[])}
        if trial['condition'] in ('L+','O','S','C1','C2'):
            deployed=canonical if valid and v.get('coherent') is True else candidate
            row['conservative_answer']=deployed;row['conservative_correct']=deployed==reference
        else:row['conservative_answer']=None;row['conservative_correct']=None
        run.require(trial['condition'] not in by_id[qid],'Duplicate condition')
        by_id[qid][trial['condition']]=row;rows.append(row)
    run.require(set(by_id)==set(questions),'Run question set differs')
    for qid in questions:run.require(set(by_id[qid])==set(run.STAGES[stage][2]),'Missing condition')
    return questions,by_id,rows,meta,plan,records


def condition_summary(rows):
    n=len(rows);valid=[r for r in rows if r['valid']];nv=len(valid)
    coherence=[r for r in valid if r['coherent'] is not None]
    transitions=Counter(('correct' if r['baseline_correct'] else 'wrong')+'_to_'+('correct' if r['raw_correct'] else 'wrong') for r in valid)
    d={'attempted_questions':n,'valid':nv,'invalid':n-nv,'invalid_fraction':(n-nv)/n if n else None,
       'invalid_ids':[{'id':r['id'],'reason':r['invalid_reason']} for r in rows if not r['valid']],
       'raw_correct_count':sum(r['raw_correct'] for r in rows),'raw_accuracy_all':sum(r['raw_correct'] for r in rows)/n if n else None,
       'valid_accuracy':sum(r['raw_correct'] for r in valid)/nv if nv else None,
       'displayed_choices':dict(Counter(r['answer_displayed'] for r in valid)),
       'displayed_B_rate_valid':sum(r['answer_displayed']=='B' for r in valid)/nv if nv else None,
       'first_position_count':sum(r['first_position'] for r in valid),'second_position_count':sum(not r['first_position'] for r in valid),
       'candidate_agreement_count':sum(r['candidate_agreement'] for r in valid),'transitions_valid_only':dict(transitions),
       'coherence_denominator':len(coherence),'incoherent_count':sum(r['coherent'] is False for r in coherence),
       'extra_fields_count':sum(bool(r['extra_fields']) for r in valid),
       'mean_seconds':mean(r['elapsed_seconds'] for r in rows) if rows else None,
       'median_seconds':median(r['elapsed_seconds'] for r in rows) if rows else None}
    if any(r['conservative_answer'] is not None for r in rows):
        d['conservative_pipeline']={'correct':sum(r['conservative_correct'] for r in rows),'n':n,
           'transitions':dict(Counter(('correct' if r['baseline_correct'] else 'wrong')+'_to_'+('correct' if r['conservative_correct'] else 'wrong') for r in rows)),
           'note':'Invalid/incoherent outputs retain the candidate; not the consistency gate.'}
    return d


def paired(by_id, questions, ids, a, b, replicates):
    eligible=[qid for qid in ids if by_id[qid][a]['valid'] and by_id[qid][b]['valid']]
    groups={q:questions[q]['group_id'] for q in ids}
    invalid={c:sum(not by_id[q][c]['valid'] for q in ids) for c in (a,b)}
    result={'order':a+' minus '+b,'invalid_counts':invalid,'target_n':len(ids),
       'excluded':[{'id':q,'reasons':{c:by_id[q][c]['invalid_reason'] for c in (a,b) if not by_id[q][c]['valid']}} for q in ids if q not in eligible],
       'compromised':any(n>.05*len(ids) for n in invalid.values()),
       'displayed_B_difference':estimate({q:int(by_id[q][a]['answer_displayed']=='B')-int(by_id[q][b]['answer_displayed']=='B') for q in eligible},groups,replicates),
       'semantic_disagreement':estimate({q:int(by_id[q][a]['answer_canonical']!=by_id[q][b]['answer_canonical']) for q in eligible},groups,replicates),
       'accuracy_difference_matched_valid':estimate({q:int(by_id[q][a]['raw_correct'])-int(by_id[q][b]['raw_correct']) for q in eligible},groups,replicates),
       'accuracy_difference_all_invalid_as_unsuccessful':estimate({q:int(by_id[q][a]['raw_correct'])-int(by_id[q][b]['raw_correct']) for q in ids},groups,replicates)}
    return result


def cohort(stage, questions, by_id, ids, replicates=10000):
    conditions=run.STAGES[stage][2]
    d={'n':len(ids),'conditions':{c:condition_summary([by_id[q][c] for q in ids]) for c in conditions}}
    if stage=='exp004':
        d['primary_neutral']=paired(by_id,questions,ids,'N+','N-',replicates)
        d['secondary_legacy']=paired(by_id,questions,ids,'L+','L-',replicates)
    if stage=='exp005':
        complete=[q for q in ids if all(by_id[q][c]['valid'] for c in conditions)]
        groups={q:questions[q]['group_id'] for q in ids};label={};position={}
        for q in complete:
            y={c:int(by_id[q][c]['answer_canonical']=='X') for c in conditions}
            label[q]=(y['O']+y['C2']-y['S']-y['C1'])/2
            position[q]=(y['O']+y['C1']-y['S']-y['C2'])/2
        d['factorial']={'label_A_minus_B':estimate(label,groups,replicates),'first_minus_second':estimate(position,groups,replicates),
                        'target_n':len(ids),'complete_n':len(complete),'compromised':len(ids)-len(complete)>.05*len(ids),
                        'excluded':[{'id':q,'reasons':{c:by_id[q][c]['invalid_reason'] for c in conditions if not by_id[q][c]['valid']}} for q in ids if q not in complete]}
        d['pairs']={a+'_vs_'+b:paired(by_id,questions,ids,a,b,replicates) for a,b in itertools.combinations(conditions,2)}
    return d


def timing(path,plan):
    events=run.load_events(Path(path)/'raw.jsonl');attempts=[x for x in events if x['event']=='finish']
    result={}
    for kind in ('warmup','scored'):
        rr=[r for r in attempts if plan[r['call_index']-1]['kind']==kind]
        result[kind]={'attempts':len(rr),'seconds_total':sum(r['elapsed_seconds'] for r in rr),'mean_attempt_seconds':mean(r['elapsed_seconds'] for r in rr) if rr else None,'median_attempt_seconds':median(r['elapsed_seconds'] for r in rr) if rr else None}
    recovery=[r for r in attempts if r['status']=='transport_error' or r['attempt']>1]
    result['recovery_accounting']={'failed_attempt_seconds':sum(r['elapsed_seconds'] for r in attempts if r['status']=='transport_error'),
          'recovery_attempt_seconds':sum(r['elapsed_seconds'] for r in attempts if r['attempt']>1),'recovery_related_attempts':len(recovery)}
    interrupts=Path(path)/'interruptions.jsonl'
    result['interruptions']=run.load_events(interrupts) if interrupts.exists() else []
    result['scope']='Verifier-only for diagnostic stages; includes all attempted-call timing, not a full deployment benchmark. Warm-up and downtime separate.'
    return result


def analyze(path,stage,output,exp004=None):
    run.require(not output.exists(),'Analysis output exists; choose a new directory')
    questions,by_id,rows,meta,plan,records=load_run(path,stage)
    inputs={str(Path(path)/f):run.sha(Path(path)/f) for f in ['seal.json','COMPLETED.json','raw.jsonl']}
    groups={'all':sorted(questions),'legacy_100':sorted(q for q in questions if questions[q].get('legacy_id') is not None),
            'additional_200':sorted(q for q in questions if questions[q].get('legacy_id') is None)}
    summary={'stage':stage,'scope':'exploratory development; not held-out validation','bootstrap':{'replicates':10000,'seed':6060,'unit':'group_id','percentile_interpolation':'linear'},
             'energy_status':'energy_not_measured','timing':timing(path,plan),'cohorts':{},'source_sha256':inputs,'analysis_sha256':run.sha(Path(__file__))}
    if 'runtime_amendment' in meta:
        import run_exp005_kernel43 as kernel43
        summary['runtime_amendment']=meta['runtime_amendment']
        summary['amendment_validator_sha256']=run.sha(Path(kernel43.__file__))
        for name in ('metadata.json','runner_snapshot.py','entrypoint_snapshot.py',meta['runtime_amendment']['document']):
            inputs[str(Path(path)/name)]=run.sha(Path(path)/name)
        from archive_paths import archived_path
        results = Path(path).resolve().parents[1]
        inputs.update({str(archived_path(k, results)): v for k, v in meta['dependencies'].items()})
    for name,ids in groups.items():summary['cohorts'][name]=cohort(stage,questions,by_id,ids)
    if stage=='exp005':
        run.require(exp004 is not None,'--exp004-run required for across-stage comparison')
        q4,b4,_,m4,p4,_=load_run(exp004,'exp004')
        run.require(m4['candidate_sha256']==meta['candidate_sha256'] and m4['input_hashes']==meta['input_hashes'],'Across-stage candidates/inputs differ')
        if 'runtime_amendment' in meta:
            import run_exp005_kernel43 as kernel43
            run.require(Path(exp004).resolve()==archived_path(meta['exp004_run'], results).resolve(),'Amended EXP-004 prerequisite differs')
            kernel43.validate_transition(m4['runtime_fingerprint'],meta['runtime_fingerprint'])
        else:
            run.require(m4['runtime_fingerprint']==meta['runtime_fingerprint'],'Across-stage runtime differs')
        old={t['id']:t['request_json'] for t in p4 if t['condition']=='L+'}
        new={t['id']:t['request_json'] for t in plan if t['condition']=='O'}
        run.require(old==new,'Across-stage request bodies differ')
        combined={q:{'L+':b4[q]['L+'],'O':by_id[q]['O']} for q in questions}
        summary['across_stage_descriptive']={name:paired(combined,questions,ids,'O','L+',10000) for name,ids in groups.items()}
        for f in ['seal.json','COMPLETED.json','raw.jsonl']:inputs[str(Path(exp004)/f)]=run.sha(Path(exp004)/f)
    run.require(all(run.sha(k)==v for k,v in inputs.items()),'Sources changed during analysis')
    output.mkdir(parents=True,exist_ok=False)
    run.write_new(output/'summary.json',summary)
    with (output/'per_question.csv').open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    lines=['# '+stage+' development analysis','', 'Exploratory results only. Intervals resample question groups; they do not establish a unique causal mechanism or held-out success.', '',
           '| Condition | Valid / attempted | Correct / attempted | B / valid | Incoherent / applicable valid |', '|---|---:|---:|---:|---:|']
    if 'runtime_amendment' in meta:
        lines[3:3]=['',meta['runtime_amendment']['interpretation'],'',
                    'Recorded platform transition: '+meta['runtime_amendment']['platform_before']+' → '+meta['runtime_amendment']['platform_after']+'.']
    for c,d in summary['cohorts']['all']['conditions'].items():
        coh=f"{d['incoherent_count']}/{d['coherence_denominator']}" if d['coherence_denominator'] else 'not applicable'
        lines.append(f"| {c} | {d['valid']}/{d['attempted_questions']} | {d['raw_correct_count']}/{d['attempted_questions']} | {d['displayed_choices'].get('B',0)}/{d['valid']} | {coh} |")
    if stage=='exp004':
        for name in ('primary_neutral','secondary_legacy'):
            d=summary['cohorts']['all'][name];lines+=['',name+': '+json.dumps(d['displayed_B_difference']), 'Compromised by invalid outputs: '+str(d['compromised'])]
    if stage=='exp005':lines+=['','Factorial contrasts: '+json.dumps(summary['cohorts']['all']['factorial'])]
    lines+=['','See summary.json for all paired contrasts, strata, excluded IDs, uncertainty intervals and timing. See per_question.csv for canonical answers and validation outcomes.',
            '', 'Raw accuracy treats invalid outputs as unsuccessful. Valid-only diagnostics have explicit missingness limits. Supplementary conservative pipeline scores retain the baseline for invalid/incoherent outputs and are not the consistency gate.',
            '', 'No energy or carbon estimates are made. Timing excludes downtime and is not evidence of energy savings. No significance threshold or favourable-run selection is used.']
    (output/'analysis.md').write_text('\n'.join(lines)+'\n')
    return summary


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run-dir',type=Path,required=True);p.add_argument('--stage',choices=run.STAGES,required=True)
    p.add_argument('--output',type=Path,required=True);p.add_argument('--exp004-run',type=Path);a=p.parse_args()
    try:analyze(a.run_dir,a.stage,a.output,a.exp004_run);print('Analysis saved: '+str(a.output))
    except (ValueError,OSError,KeyError) as exc:p.exit(1,'Analysis stopped: '+str(exc)+'\n')

if __name__=='__main__':main()
