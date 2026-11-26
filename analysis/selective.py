import argparse
import json
import random
from collections import defaultdict
from pathlib import Path
from ccr_lite.method import score
from evaluate import run
import run_development_v1 as v1

def main(root, data):
    ids, rows, selected=run(root,data)
    signal=data/"signal_01";meta=v1.read_json(signal/"completed.json")
    assert meta["n"]==600 and meta["rows_sha256"]==v1.sha(signal/"rows.json") and meta["log_sha256"]==v1.sha(signal/"calls.jsonl")
    cells=defaultdict(dict)
    for r in v1.read_json(signal/"rows.json"):cells[r["id"]][r["cell"]]=r
    assert set(cells)==set(ids) and all(set(v)=={"O","S"} for v in cells.values())
    policies={"disagreement":{i for i in ids if all(cells[i][l]["valid"] for l in ("O","S")) and cells[i]["O"]["canonical"]!=cells[i]["S"]["canonical"]}}
    for threshold in (0,.25,.5,1.0):
        if any(cells[i]["O"]["stats"] for i in ids):
            policies[f"margin_le_{threshold}"]={i for i in ids if cells[i]["O"]["stats"] and cells[i]["O"]["stats"]["margin"]<=threshold}
    measures={}
    costs={};raw=v1.load_events(signal/"calls.jsonl")
    for l in ("O","S"):costs[l]=sum(e["seconds"] for e in raw if e["event"]=="received" and e.get("cell")==l)
    # Rank the separate selective policies by accuracy, damages and signal+verifier calls in that order.
    lines=["# Uncertainty-trigger comparison","",f"Development-only transfer to the frozen candidates using {selected['name']}. Fresh O disagreed with the frozen answer on {sum(cells[i]['O']['canonical']!=b for i,(b,a,r) in zip(ids,rows))}/300. Both answers had to parse for the disagreement signal. Unavailable margins trigger no check.","",
           f"First-token O margin available on {sum(cells[i]['O']['stats'] is not None for i in ids)}/300; O and S baseline calls took {costs['O']:.1f} s and {costs['S']:.1f} s. Each selective verifier decision replays pinned EXP-006 calls. Estimates omit new end-to-end wall time and energy.","",
           "| Signal | Triggered | Policy | Correct | Repairs | Damages | Signal + verifier calls above frozen candidate |","|---|---:|---|---:|---:|---:|---:|"]
    for name,trigger in policies.items():
        matched=set(random.Random(6008).sample(ids,len(trigger)))
        for method,subset in [("selective",trigger),("matched random",matched)]:
            sims=[(b,a if i in subset else b,r) for i,(b,a,r) in zip(ids,rows,strict=True)]
            s=score(sims)
            extras=(600 if name=="disagreement" else 300) if method=="selective" else 0
            total=extras+len(subset)*selected["k"]
            lines.append(f"| {name} | {len(trigger)} | {method} | {s['correct']} | {s['repairs']} | {s['damages']} | {total} |")
            if method=="selective":measures[name]=(s["correct"],-s["damages"],-total)
    winner=max(measures,key=measures.get)
    lines+=["",f"Development choice by accuracy, fewer damages, then fewer extra calls: {winner}. Reference labels are used only for scoring and development selection. Extra signals were measured in their own run. A deployable baseline with log probabilities included could have a different cost from this frozen-candidate analysis.",""]
    (data/"SELECTIVE.md").write_text("\n".join(lines))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("project",type=Path);p.add_argument("data",type=Path);a=p.parse_args();main(a.project,a.data)
