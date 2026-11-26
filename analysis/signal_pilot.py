"""Collect the separately budgeted uncertainty signals and label-free feasibility pilot."""
import argparse
import fcntl
import math
from pathlib import Path
import time
import run_development_v1 as v1
from ccr_lite.method import make_trial
from ccr_lite.runtime import runtime, placement

def binary_logprobs(body, labels):
    trace=body.get("logprobs") or body.get("message",{}).get("logprobs") or []
    if not trace or not isinstance(trace,list):return None
    # Only the literal first answer token is eligible. Sum distinct token variants within each label.
    first=trace[0]; sequence=[first,*first.get("top_logprobs",[])]
    unique={entry["token"]:entry["logprob"] for entry in sequence if isinstance(entry.get("logprob"),(int,float))}
    mass=[sum(math.exp(lp) for tok,lp in unique.items() if tok.strip().casefold()==label.casefold()) for label in labels]
    if not all(mass):return None
    return dict(probability=mass[0]/sum(mass),margin=abs(math.log(mass[0])-math.log(mass[1])))

def run(root,out,stage):
    qs,_,_=v1.load_inputs(root);client=v1.Ollama("http://127.0.0.1:11434")
    with (root/"results/.development_v1.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        before=runtime(client);out.mkdir(parents=True,exist_ok=False)
        v1.write_new(out/"before.json",before)
        log=out/"calls.jsonl"
        def send(req,**tags):
            v1.append_event(log,dict(event="start",utc=v1.now(),request=req,**tags))
            t=time.perf_counter();raw=client.infer(v1.dumps(req));elapsed=time.perf_counter()-t
            v1.append_event(log,dict(event="received",utc=v1.now(),raw=raw,seconds=elapsed,**tags));return v1.json.loads(raw)
        warm=v1.request("Answer briefly.","Reply with OK.");warm["options"]["num_gpu"]=99
        if not send(warm,subject="warmup").get("done"):raise ValueError("Warmup incomplete")
        v1.write_new(out/"placement_after_warmup.json",placement(client))
        table=[]
        ids=sorted(qs)[:20] if stage=="ptrue" else sorted(qs)
        for qid in ids:
            q=qs[qid]; v1.append_event(out/"placement.jsonl",dict(id=qid,utc=v1.now(),snapshot=placement(client)))
            for cell in (("X","Y") if stage=="ptrue" else ("O","S")):
                if stage=="ptrue":
                    stem, answers=v1.split_question(q["question"])
                    req=v1.request("Evaluate the proposed answer in the context of the question. Reply with only True or False.",
                                   f"Question: {stem}\nProposed answer: {answers[cell]}\nIs the proposed answer true?")
                    req["options"]["num_gpu"]=99;labels=("True","False")
                else:
                    trial=make_trial(q,"baseline",cell);req=trial["request"];labels=("A","B")
                req.update(logprobs=True,top_logprobs=20)
                body=send(req,id=qid,cell=cell)
                content=body.get("message",{}).get("content","").strip()
                valid=body.get("done") is True and body.get("done_reason") not in ("length","max_tokens") and content in labels
                stats=binary_logprobs(body,labels) if valid else None
                canonical=trial["mapping"][content] if valid and stage=="signal" else None
                table.append(dict(id=qid,cell=cell,content=content,valid=valid,canonical=canonical,stats=stats))
        runtime_after=runtime(client);placement(client)
        v1.write_new(out/"rows.json",table)
        v1.write_new(out/"completed.json",dict(stage=stage,n=len(table),scored=sum(x["stats"] is not None for x in table),
                     runtime_after=runtime_after,log_sha256=v1.sha(log),rows_sha256=v1.sha(out/"rows.json")))
        print(stage,len(table),sum(x["stats"] is not None for x in table))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("stage",choices=["ptrue","signal"]);p.add_argument("project",type=Path);p.add_argument("output",type=Path)
    a=p.parse_args();run(a.project,a.output,a.stage)
