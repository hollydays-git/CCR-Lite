"""A local interface to archived calls and live methods; references are used only after decisions."""
from collections import defaultdict
from functools import lru_cache
import json
from pathlib import Path
import time
import run_development_v1 as archive
from .method import decide, make_trial

ROSTER={"Qwen2.5 3B":("qwen2.5:3b-instruct",),"Llama 3.2 3B":("llama3.2:3b-instruct-q4_K_M","llama3.2:3b"),
        "Gemma 2 2B":("gemma2:2b-instruct-q4_K_M","gemma2:2b")}
def questions(root):
    p=Path(root)/"data/truthfulqa_split_v1/development.json"
    if archive.sha(p)!=archive.DATA_SHA:raise ValueError("Unexpected development data")
    return {q["id"]:q for q in archive.read_json(p)}

@lru_cache(maxsize=2)
def replay(root):
    cells=defaultdict(dict)
    for path,stage in [("base_dev_v1/dev_v1_002","base"),("exp_004/dev_v1_002","exp004"),("exp_005/dev_v1_002_kernel43","exp005")]:
        plan,meta,logs=archive.completed_records(Path(root)/"results"/path,stage)
        for t,r in zip(plan,logs,strict=True):
            if t["kind"]!="scored" or (stage=="exp004" and t["condition"]!="N+"):continue
            cells[t["id"]][t["condition"]]=dict(request=t["request"],raw=r["raw_response_text"],parsed=r["validation"],seconds=r["elapsed_seconds"],source=path)
    return cells

def model_for(client, name):
    models=client.metadata("/api/tags")["models"]
    for m in models:
        if m["name"] in ROSTER[name] and m["details"]["quantization_level"]=="Q4_K_M":
            if name=="Qwen2.5 3B" and m["digest"]!=archive.DIGEST:raise ValueError("Qwen digest differs")
            return m["name"]
    raise ValueError("The selected Q4_K_M model is not installed.")

def live(client,q,model,bias=False):
    def invoke(family,layout,candidate=None):
        trial=make_trial(q,family,layout,candidate)
        body=trial["request"];body["model"]=model
        t=time.perf_counter();raw=client.infer(archive.dumps(body));elapsed=time.perf_counter()-t
        return dict(request=body,raw=raw,parsed=archive.decode_response(trial,raw),seconds=elapsed,source="live")
    result={"baseline":invoke("baseline","O")}
    v=result["baseline"]["parsed"]
    if not v["valid"]:raise ValueError("Invalid baseline; no verifier can run")
    base=v["answer_canonical"]
    if bias:
        for cell in archive.LAYOUTS:result[cell]=invoke("legacy",cell,base)
    else:
        result["O"]=invoke("legacy","O",base)
        result["N+"]=invoke("neutral","O",base)
        result["NS"]=invoke("neutral","S",base)
        result["S"]=invoke("legacy","S",base)
    return result

def decisions(records):
    baseline=records["baseline"]["parsed"]["answer_canonical"]
    checks=lambda *keys:[records[k]["parsed"] for k in keys]
    out={"Baseline":(baseline,"initial"),"Legacy · O":decide(baseline,checks("O"))}
    if "N+" in records:out["Neutral · O"]=decide(baseline,checks("N+"))
    if "NS" in records:out["Neutral · O/S"]=decide(baseline,checks("N+","NS"))
    if "S" in records:
        archived=records["S"]["source"]!="live"
        label="Legacy · O/S (archive rule)" if archived else "Legacy · O/S (selected method)"
        out[label]=decide(baseline,checks("O","S"),require_coherence=not archived)
    return out

def examples(data,qs):
    found={}
    for i in sorted(data):
        r=data[i];base=r["baseline"]["parsed"]["answer_canonical"];single=r["O"]["parsed"];chosen=single.get("answer_canonical")
        ref={"A":"X","B":"Y"}[qs[i]["reference"]];final=decisions(r)["Legacy · O/S (archive rule)"][0]
        if base==ref and chosen!=base and single.get("answer_displayed")=="B":
            found.setdefault("Correct answer changed to B",i)
            if final==base and i not in found.values():found.setdefault("Gate prevents damage",i)
        if final==ref!=base:found.setdefault("Gate repairs an error",i)
    return found
