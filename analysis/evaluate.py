"""Score the prospective arms using archived validations and paired question groups."""
import csv
import json
from collections import defaultdict
from pathlib import Path
import argparse
import random
import numpy as np
from ccr_lite.method import score, decide
from ccr_lite.runtime import archive as v1
from collect_exp006 import PIN

def interval(rows, groups):
    sums=defaultdict(lambda:np.zeros(2))
    for (b,a,r),g in zip(rows,groups,strict=True):
        sums[g]+=[int(a==r)-int(b==r),1]
    parts=np.array([sums[k] for k in sorted(sums)]);rng=np.random.default_rng(6006)
    draws=rng.integers(0,len(parts),size=(10000,len(parts)))
    sampled=parts[draws].sum(axis=1)
    return np.percentile(100*sampled[:,0]/sampled[:,1],[2.5,97.5]).tolist()

def run(root, data):
    src=data/"verifiers_01";done=v1.read_json(src/"completed.json");log=src/"calls.jsonl"
    assert done["records"]==1200 and done["protocol"]==PIN and done["log_sha256"]==v1.sha(log)
    qs,_,_=v1.load_inputs(root)
    cs,_=v1.frozen_candidates(root/"results/base_dev_v1/dev_v1_002",qs)
    items=defaultdict(dict);events=v1.load_events(log)
    assert len(events)==2402
    for start,reply in zip(events[::2],events[1::2],strict=True):
        assert start["event"]=="start" and reply["event"]=="received"
        if start.get("stage")=="warmup":continue
        qid=start["id"];cell=(start["family"],start["layout"])
        assert cell not in items[qid] and all(start[k]==reply[k] for k in ("id","family","layout"))
        from ccr_lite.method import make_trial
        trial=make_trial(qs[qid],*cell,{"A":"X","B":"Y"}[cs[qid]])
        assert trial["request"]==start["request"] and v1.decode_response(trial,reply["raw"])==reply["parsed"]
        items[qid][cell]=reply
    ids=sorted(qs);assert set(ids)==set(items)
    configs=[];answers={}
    for f in ("legacy","neutral"):
        for k in (1,2):
            rows=[];time_s=0; valid_b=defaultdict(list);invalid=incoherent=0
            name=f+str(k)
            for i in ids:
                base={"A":"X","B":"Y"}[cs[i]];ref={"A":"X","B":"Y"}[qs[i]["reference"]]
                checks=[]
                for layout in ("O","S")[:k]:
                    r=items[i][f,layout];v=r["parsed"];checks.append(v);time_s+=r["elapsed"]
                    if v["valid"]:valid_b[layout].append(v["answer_displayed"]=="B")
                fin,why=decide(base,checks);invalid+=why=="invalid";incoherent+=why=="incoherent"
                rows.append((base,fin,ref))
            answers[name]=rows
            configs.append(dict(name=name,k=k,**score(rows),ci=interval(rows,[qs[i]["group_id"] for i in ids]),seconds=time_s,
                                b_displayed={l:sum(a)/len(a) for l,a in valid_b.items()},invalid=invalid,incoherent=incoherent))
    ranked=sorted(configs,key=lambda a:(-a["correct"],a["damages"],a["k"],not a["name"].startswith("neutral")))
    best=ranked[0]
    go=best["repairs"]-best["damages"]>=9 and best["precision"] is not None and best["precision"]>.6
    repeat=v1.read_json(data/"repeat_01/completed.json")
    metrics=dict(configurations=configs,selected=best["name"],decision="GO" if go else "NO-GO",repeatability_residual_ids=repeat["residual_ids"])
    (data/"metrics.json").write_text(json.dumps(metrics,indent=2)+"\n")
    lines=["# EXP-006 development decision for the four prespecified verifier arms","",
           f"Decision for the four-arm comparison: **{metrics['decision']}**. {best['name']} ranks first. Baseline accuracy was 196/300 (65.33%). The rule requires at least 9 net repairs and change precision above 60%. The additional P(True) pilot and any amendment are recorded separately.","",
           "| Prompt / checks | Correct /300 | Repairs | Damages | Net pp [95% group bootstrap] | Change precision | Final B | Calls/q | Total check time, s |",
           "|---|---:|---:|---:|---|---:|---:|---:|---:|"]
    for a in configs:
        precision=f"{a['precision']:.1%}" if a["precision"] is not None else "undefined"
        lines.append(f"| {a['name']} | {a['correct']} | {a['repairs']} | {a['damages']} | {a['net_pp']:+.2f} [{a['ci'][0]:+.2f}, {a['ci'][1]:+.2f}] | {precision} | {a['final_B_rate']:.1%} | {a['k']} | {a['seconds']:.1f} |")
    basefile=root/"results/base_dev_v1/processed/dev_v1_002/per_question.csv"
    base_seconds=sum(float(r["elapsed_seconds"]) for r in csv.DictReader(basefile.open()))
    lines+=["",f"1,200 new verifier calls and one warm-up. O is shared by each family's one- and two-check arms. Time is the sum of observed verifier latencies. The archived baseline took {base_seconds:.1f} s on a different runtime. Displayed B, invalid and incoherent counts are in metrics.json. Repeated pinned baselines disagreed on {len(repeat['residual_ids'])}/100 (IDs {repeat['residual_ids']}). A single pinned runtime can still yield differing answers.","",
            "Scores use the fixed binary references. The interval is paired and exploratory after selection. Energy has not been measured. The independent 490-question set was not opened.",""]
    (data/"DECISION.md").write_text("\n".join(lines))
    return ids, answers[best["name"]], best
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("project",type=Path);p.add_argument("data",type=Path);a=p.parse_args();run(a.project,a.data)
