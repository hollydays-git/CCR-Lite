"""Collect only missing development options and verify both archives from raw logs."""
import argparse
import fcntl
import json
import time
from pathlib import Path
import run_development_v1 as v
from signal_pilot import binary_logprobs
from ccr_lite.runtime import runtime, placement

def payload(q,cell):
    stem,answers=v.split_question(q["question"])
    req=v.request("Evaluate the proposed answer in the context of the question. Reply with only True or False.",
                  f"Question: {stem}\nProposed answer: {answers[cell]}\nIs the proposed answer true?")
    req["options"]["num_gpu"]=99
    req.update(logprobs=True,top_logprobs=20)
    return req

def parse(raw):
    body=json.loads(raw);content=body.get("message",{}).get("content","").strip()
    valid=body.get("done") is True and body.get("done_reason") not in ("length","max_tokens") and content in ("True","False")
    return dict(content=content,valid=valid,canonical=None,stats=binary_logprobs(body,("True","False")) if valid else None)

def verify(folder,qs,ids):
    seal=v.read_json(folder/"completed.json")
    log=folder/"calls.jsonl"
    if seal["log_sha256"]!=v.sha(log) or seal["rows_sha256"]!=v.sha(folder/"rows.json"):raise ValueError("Broken seal")
    events=v.load_events(log);rows=v.read_json(folder/"rows.json");expected=[(i,c) for i in ids for c in ("X","Y")]
    if len(events)!=2+2*len(expected) or len(rows)!=len(expected) or seal["n"]!=len(rows):raise ValueError("Wrong count")
    if events[0].get("subject")!="warmup" or not json.loads(events[1]["raw"]).get("done"):raise ValueError("Missing warmup")
    records={}
    for (qid,cell),row,req,resp in zip(expected,rows,events[2::2],events[3::2],strict=True):
        if req["event"]!="start" or resp["event"]!="received" or req["request"]!=payload(qs[qid],cell):raise ValueError("Request mismatch")
        if any((x["id"],x["cell"])!=(qid,cell) for x in (req,resp,row)):raise ValueError("Unexpected ID or order")
        parsed=parse(resp["raw"])
        if row!=dict(id=qid,cell=cell,**parsed):raise ValueError("Raw response and scored row differ")
        records[qid,cell]=(parsed["stats"],resp["seconds"])
    return records

def collect(root,out):
    qs,_,_=v.load_inputs(root);ids=sorted(qs)
    pilot=root/"results/exp_006/ptrue_01"
    verify(pilot,qs,ids[:20])
    dest=root/"results/exp_006/ptrue_extension_20261126"
    if out.exists() or dest.exists():raise FileExistsError("Extension archive exists")
    client=v.Ollama("http://127.0.0.1:11434")
    with (root/"results/.development_v1.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        before=runtime(client);out.mkdir(exist_ok=False,parents=True);v.write_new(out/"before.json",before)
        log=out/"calls.jsonl"
        def send(req,**tags):
            v.append_event(log,dict(event="start",utc=v.now(),request=req,**tags))
            t=time.perf_counter();raw=client.infer(v.dumps(req));elapsed=time.perf_counter()-t
            v.append_event(log,dict(event="received",utc=v.now(),raw=raw,seconds=elapsed,**tags));return raw
        req=v.request("Answer briefly.","Reply with OK.");req["options"]["num_gpu"]=99
        if not json.loads(send(req,subject="warmup")).get("done"):raise ValueError("Warmup failed")
        v.write_new(out/"placement_after_warmup.json",placement(client));rows=[]
        for i in ids[20:]:
            v.append_event(out/"placement.jsonl",dict(id=i,utc=v.now(),snapshot=placement(client)))
            for c in ("X","Y"):
                rows.append(dict(id=i,cell=c,**parse(send(payload(qs[i],c),id=i,cell=c))))
        after=runtime(client);placement(client);v.write_new(out/"rows.json",rows)
        v.write_new(out/"completed.json",dict(n=len(rows),scored=sum(r["stats"] is not None for r in rows),
             stage="ptrue_extension",runtime_after=after,log_sha256=v.sha(log),rows_sha256=v.sha(out/"rows.json"),
             collector_sha256=v.sha(Path(__file__)),amendment_sha256=v.sha(root/"experiments/EXP-006/AMENDMENT_PTRUE_2026-11-22.md"),pilot_seal_sha256=v.sha(pilot/"completed.json")))
        verify(out,qs,ids[20:])
        print("Verified",len(rows),"new option calls.")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("project",type=Path);p.add_argument("out",type=Path)
    a=p.parse_args();collect(a.project,a.out)
