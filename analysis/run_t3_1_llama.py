"""One prospective Llama transfer run. Archive is exclusive; ambiguous calls are never retried."""
import fcntl
import platform
import random
import subprocess
from pathlib import Path
import run_development_v1 as v
from ccr_lite import method
from ccr_lite.runtime import ask

ROOT=Path(__file__).resolve().parents[1]
CONFIG=ROOT/"configs/t3_1_llama.json"
PROTOCOL=ROOT/"experiments/T3_1_LLAMA.md"
RUN=ROOT/"results/t3_1_llama/run_001"

def order(questions,cfg):
    ids=sorted(questions)
    random.Random(cfg["order_seed"]).shuffle(ids)
    return ids

def trial_for(q,stage,candidate,cfg):
    family="baseline" if stage=="baseline" else "legacy"
    layout="S" if stage=="S" else "O"
    t=method.make_trial({"id":q["id"],"question":q["question"]},family,layout,candidate)
    if t["request"]["options"]!=cfg["options"]:raise ValueError("Frozen request options differ")
    t["request"]["model"]=cfg["model"];t["request_json"]=v.dumps(t["request"])
    return t

def runtime(client,c):
    drv=subprocess.check_output(["nvidia-smi","--query-gpu=name,driver_version","--format=csv,noheader"],text=True).strip()
    model=next(m for m in client.metadata("/api/tags")["models"] if m["name"]==c["model"])
    state=dict(model=model,server=client.metadata("/api/version")["version"],kernel=platform.release(),gpu=drv,
               power=Path("/sys/firmware/acpi/platform_profile").read_text().strip(),
               mains=Path("/sys/class/power_supply/ADP0/online").read_text().strip(),placement=client.metadata("/api/ps"))
    if not (model["digest"]==c["digest"] and model["details"]["quantization_level"]==c["quantization"]
            and state["server"]==c["ollama_version"] and state["kernel"]==c["kernel"] and drv.endswith(", "+c["driver"])
            and state["power"]=="performance" and state["mains"]=="1"):raise RuntimeError("Runtime differs from locked settings: "+str(state))
    return state

def placement(client,c):
    snapshot=client.metadata("/api/ps")
    models=[m for m in snapshot["models"] if m["digest"]==c["digest"]]
    if len(models)!=1 or not (models[0]["size_vram"]==models[0]["size"]>0 and models[0]["context_length"]==c["options"]["num_ctx"]):
        raise RuntimeError("GPU placement or context changed: "+str(snapshot))
    return snapshot

def warmup(c):
    req=v.request("Answer briefly.","Reply with OK.");req.update(model=c["model"],options=c["options"])
    return {"request":req,"kind":"warmup"}

def collect():
    c=v.read_json(CONFIG);qs,_,inputs=v.load_inputs(ROOT)
    ids=order(qs,c);client=v.Ollama("http://127.0.0.1:11434")
    with (ROOT/"results/.development_v1.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        start=runtime(client,c);RUN.mkdir(parents=True,exist_ok=False)
        files=[CONFIG,PROTOCOL,Path(__file__),Path(method.__file__),Path(v.__file__),ROOT/"src/ccr_lite/runtime.py",ROOT/"configs/baseline.yaml",ROOT/"configs/legacy.yaml"]
        v.write_new(RUN/"before.json",dict(utc=v.now(),runtime=start,config=c,order=ids,
                    sha256={str(p.relative_to(ROOT)):v.sha(p) for p in files},input_hashes=inputs))
        log=RUN/"calls.jsonl"
        w=ask(client,warmup(c),log,stage="warmup")
        if not w["parsed"]["valid"]:raise ValueError("Invalid warm-up")
        v.write_new(RUN/"after_warmup.json",placement(client,c))
        scored=0
        for ix,i in enumerate(ids,1):
            v.append_event(RUN/"placement.jsonl",dict(id=i,utc=v.now(),snapshot=placement(client,c)))
            q=qs[i];b=ask(client,trial_for(q,"baseline",None,c),log,id=i,stage="baseline")["parsed"];scored+=1
            if b["valid"]:
                for layout in ("O","S"):
                    ask(client,trial_for(q,layout,b["answer_canonical"],c),log,id=i,stage=layout);scored+=1
            if ix%50==0:print(f"{ix}/300 complete, {scored} scored calls",flush=True)
        end=runtime(client,c);placement(client,c)
        v.write_new(RUN/"completed.json",dict(utc=v.now(),questions=len(ids),scored=scored,warmups=1,runtime=end,
                     hashes={k:v.sha(RUN/k) for k in ("before.json","after_warmup.json","calls.jsonl","placement.jsonl")}))
if __name__=="__main__":collect()
