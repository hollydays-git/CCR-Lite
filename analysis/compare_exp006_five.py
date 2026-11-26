"""Offline reproduction of the five-arm development decision."""
import argparse
import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from collections import Counter
import random
from ccr_lite.method import score
import evaluate
from extend_ptrue import verify, v

def compare(root,extension,out):
    root=root.resolve(); data=root/"results/exp_006"; pilot=data/"ptrue_01"
    qs,_,_=v.load_inputs(root)
    ids=sorted(qs)
    early=verify(pilot,qs,ids[:20]);later=verify(extension,qs,ids[20:])
    assert len(early)==40 and len(later)==560 and not early.keys() & later.keys()
    cells=early|later
    sig=v.read_json(extension/"completed.json")
    assert sig["amendment_sha256"]==v.sha(root/"experiments/EXP-006/AMENDMENT_PTRUE_2026-11-22.md") and sig["pilot_seal_sha256"]==v.sha(pilot/"completed.json")
    pins=("kernel","driver","server","model","digest","quant","power_mode","mains")
    for folder in (pilot,extension):
        events=v.load_events(folder/"placement.jsonl")
        wanted=ids[:20] if folder==pilot else ids[20:]
        assert [e["id"] for e in events]==wanted
        before=v.read_json(folder/"before.json"); after=v.read_json(folder/"completed.json")["runtime_after"]
        assert all(before[k]==after[k]==v.read_json(pilot/"before.json")[k] for k in pins)
        for record in [v.read_json(folder/"placement_after_warmup.json")]+[e["snapshot"] for e in events]:
            m,=[m for m in record["models"] if m.get("digest")==before["digest"]]
            assert m["size_vram"]==m["size"]>0 and m["context_length"]==4096
    with TemporaryDirectory() as td:
        scratch=Path(td)
        for sub in ("verifiers_01","repeat_01"):(scratch/sub).symlink_to(data/sub,target_is_directory=True)
        original_ids,legacy,best4=evaluate.run(root,scratch)
        original=v.read_json(scratch/"metrics.json")
        assert ids==original_ids and original==v.read_json(data/"metrics.json")
    rows=[];pairs=[];reasons=Counter()
    groups=[qs[i]["group_id"] for i in ids]
    for i,(baseline,previous,reference) in zip(ids,legacy,strict=True):
        x,y=[cells[i,c][0] for c in ("X","Y")]
        px=x["probability"] if x else None;py=y["probability"] if y else None
        if px is None or py is None:final=baseline;reason="missing"
        elif px==py:final=baseline;reason="tie"
        else:final="X" if px>py else "Y";reason="higher_score"
        reasons[reason]+=1;rows.append((baseline,final,reference))
        pairs.append(dict(id=i,group_id=qs[i]["group_id"],source="pilot" if (i,"X") in early else "extension",
                       baseline=baseline,reference=reference,legacy2=previous,p_true_x=px,p_true_y=py,final=final,reason=reason))
    pt=dict(name="ptrue",k=2,**score(rows),ci=evaluate.interval(rows,groups),seconds=sum(s for _,s in cells.values()),
            missing=reasons["missing"],ties=reasons["tie"],scored_options=sum(k is not None for k,s in cells.values()))
    rank=lambda a:(a["correct"],-a["damages"],-a["k"])
    winner=pt if rank(pt)>rank(best4) else best4
    direct=[(p["legacy2"],p["final"],p["reference"]) for p in pairs]
    selected_rows=rows if winner==pt else legacy
    signal=data/"signal_01"
    assert v.read_json(signal/"completed.json")["rows_sha256"]==v.sha(signal/"rows.json")
    signals={(r["id"],r["cell"]):r for r in v.read_json(signal/"rows.json")}
    trigger={i for i in ids if all(signals[i,l]["valid"] for l in ("O","S")) and signals[i,"O"]["canonical"]!=signals[i,"S"]["canonical"]}
    matched=set(random.Random(6008).sample(ids,len(trigger)))
    def policy(subset):return score([(b,a if i in subset else b,r) for i,(b,a,r) in zip(ids,selected_rows,strict=True)])
    result=dict(configurations=original["configurations"]+[pt],winner=winner["name"],
        go=winner["correct"]-winner["baseline"]>=9 and (winner["precision"] or 0)>.6,
        ptrue_vs_legacy2=dict(**score(direct),ci=evaluate.interval(direct,groups)),groups=len(set(groups)),
        selective=dict(triggered=len(trigger),disagreement=policy(trigger),matched_random=policy(matched)),
        archive_sha256={str(folder.name):v.sha(folder/"calls.jsonl") for folder in [pilot,extension,data/"verifiers_01"]})
    out.mkdir(exist_ok=True,parents=True)
    with (out/"per_question.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(pairs[0]));w.writeheader();w.writerows(pairs)
    (out/"comparison.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(json.dumps({"P(True)":pt,"winner":result["winner"],"go":result["go"]}))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("project",type=Path);p.add_argument("extension",type=Path);p.add_argument("output",type=Path)
    a=p.parse_args();compare(a.project,a.extension,a.output)
