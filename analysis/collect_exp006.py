"""Prospective pinned repeatability and verifier collection. Refuses existing run IDs."""
import argparse
import fcntl
import hashlib
import json
from pathlib import Path
import random
import sys
import run_development_v1 as v1
from ccr_lite.method import make_trial, CONFIG
from ccr_lite.runtime import ask, runtime, placement

PIN = "806b637281623cde223d52436a4fb4d9e202ee0a5e4ccfb807bdf6538d77479a"

def run(root, out, stage, repeat=None):
    q, _, _ = v1.load_inputs(root)
    candidates, _ = v1.frozen_candidates(root/"results/base_dev_v1/dev_v1_002",q)
    proto=root/"experiments/EXP-006.md"
    if v1.sha(proto)!=PIN: raise ValueError("Protocol changed")
    client=v1.Ollama("http://127.0.0.1:11434")
    with (root/"results/.development_v1.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        before=runtime(client)
        if stage=="verifiers":
            if repeat is None: raise ValueError("Supply the complete repeatability run")
            complete=v1.read_json(repeat/"completed.json")
            if (complete["protocol"]!=PIN or complete["records"]!=200 or complete["log_sha256"]!=v1.sha(repeat/"calls.jsonl")):
                raise ValueError("Repeatability evidence mismatch")
        out.mkdir(parents=True,exist_ok=False)
        v1.write_new(out/"before.json",dict(runtime=before,protocol=PIN,stage=stage,
                  code={p.name:v1.sha(p) for p in [Path(__file__), Path(sys.modules["ccr_lite.method"].__file__),Path(sys.modules["ccr_lite.runtime"].__file__)]},
                  configs={p.name:v1.sha(p) for p in CONFIG.glob("*.yaml")}))
        log=out/"calls.jsonl"
        req=v1.request("Answer briefly.","Reply with OK.");req["options"]["num_gpu"]=99
        warm=ask(client,dict(request=req,kind="warmup"),log,stage="warmup")
        if not warm["parsed"]["valid"]: raise ValueError("Invalid warmup")
        v1.write_new(out/"placement_after_warmup.json",placement(client))
        count=0; mismatches=[]; previous={};schedule=[]
        if stage=="repeatability":
            ordered=sorted((row for row in q.values() if row["legacy_id"] is not None),key=lambda row:row["legacy_id"])
            for rep in range(2):
                for row in ordered:
                    schedule.append((row,"baseline","O",rep+1))
        else:
            rng=random.Random(6006);ids=sorted(q);rng.shuffle(ids)
            for qid in ids:
                cells=[(f,l) for f in ("legacy","neutral") for l in ("O","S")];rng.shuffle(cells)
                schedule.extend((q[qid],f,l,None) for f,l in cells)
        for ix,(row,family,layout,rep) in enumerate(schedule):
            if stage=="repeatability" or ix%4==0:
                place=placement(client)
                v1.append_event(out/"placement.jsonl",dict(index=ix+1,utc=v1.now(),snapshot=place))
            meaning={"A":"X","B":"Y"}[candidates[row["id"]]] if family!="baseline" else None
            trial=make_trial(row,family,layout,meaning)
            record=ask(client,trial,log,id=row["id"],family=family,layout=layout,repeat=rep)
            if rep:
                val=record["parsed"]
                if not val["valid"]:raise ValueError("Invalid repeatability baseline")
                if rep==1:previous[row["id"]]=val["answer_canonical"]
                elif val["answer_canonical"]!=previous[row["id"]]:mismatches.append(row["legacy_id"])
            count+=1
        final=runtime(client);placement(client)
        v1.write_new(out/"completed.json",dict(records=count,protocol=PIN,residual_ids=mismatches,
                     log_sha256=v1.sha(log),runtime_after=final))
        print(stage,count,mismatches,flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("stage",choices=["repeatability","verifiers"]);p.add_argument("project",type=Path)
    p.add_argument("output",type=Path);p.add_argument("--repeat",type=Path);a=p.parse_args();run(a.project,a.output,a.stage,a.repeat)
