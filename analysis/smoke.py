import argparse
from datetime import datetime, timezone
from pathlib import Path
from ccr_lite.demo import decisions,live,model_for,questions
import run_development_v1 as v1

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--one",action="store_true");a=p.parse_args()
    root=Path(__file__).resolve().parents[1];qs=questions(root);client=v1.Ollama("http://127.0.0.1:11434")
    model=model_for(client,"Qwen2.5 3B")
    out=root/"demo_runs";out.mkdir(exist_ok=True)
    stamp=datetime.now(timezone.utc).isoformat()
    v1.append_event(out/"smoke.jsonl",dict(run=stamp,event="preflight",version=client.metadata("/api/version"),placement=client.metadata("/api/ps")))
    for qid in sorted(qs)[:1 if a.one else 5]:
        r=live(client,qs[qid],model);verdict=decisions(r)
        v1.append_event(out/"smoke.jsonl",dict(run=stamp,utc=v1.now(),id=qid,records=r,decisions=verdict))
        if not all(x["parsed"]["valid"] for x in r.values()):raise ValueError("Invalid answer in smoke test")
        print(qid,verdict)
    v1.append_event(out/"smoke.jsonl",dict(run=stamp,event="completed",placement=client.metadata("/api/ps")))
