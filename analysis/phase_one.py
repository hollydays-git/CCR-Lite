"""Audit the original baselines, then replay only the prospectively declared O/S gate."""
import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path
import run_development_v1 as v1
from ccr_lite.method import decide, score

def run(root, out):
    baseline = root / "results/base_dev_v1/dev_v1_002"
    r1 = root / "results/exp_001_r1/raw"
    xp5 = root / "results/exp_005/dev_v1_002_kernel43"
    questions = {q["id"]:q for q in v1.read_json(baseline / "development_snapshot.json")}
    candidates, bm = v1.frozen_candidates(baseline, questions)
    plan, _, records = v1.completed_records(xp5, "exp005")
    assert v1.read_json(xp5/"candidate_snapshot.json") == candidates
    for name, digest in v1.read_json(r1/"COMPLETED.json")["sha256"].items():
        assert v1.sha(r1/name) == digest
    original = {q["id"]:q for q in v1.read_json(r1/"dataset.json")}
    old = {int(r["id"]):r for r in csv.DictReader((r1/"truthfulqa_results.csv").open())}
    first = {e["id"]:e["request"] for e in v1.load_events(r1/"requests_responses.jsonl") if e.get("kind")=="baseline" and e["event"]=="start"}
    base_plan = {e["id"]:e["request"] for e in v1.read_json(baseline/"plan.json") if e["kind"]=="scored"}
    differences = []
    base_correct = r1_correct = 0
    for q in questions.values():
        i = q["legacy_id"]
        if i is None:
            continue
        other = original[i]
        assert all(q[k] == other[k] for k in ["question","reference","correct_answer","incorrect_answer"])
        new, prior = base_plan[q["id"]], first[i]
        assert new["messages"] == prior["messages"] and new["model"] == prior["model"]
        a, b = candidates[q["id"]], old[i]["baseline_answer"]
        base_correct += a == q["reference"]
        r1_correct += b == q["reference"]
        if a != b:
            differences.append([i,q["id"],a,b,q["reference"]])
    assert len(first) == len(original) == len(old) == 100
    print("baseline",base_correct,r1_correct,sorted(differences))
    checks = defaultdict(dict)
    for t, r in zip(plan, records, strict=True):
        if t.get("condition") in ("O","S"):
            assert t["condition"] not in checks[t["id"]]
            checks[t["id"]][t["condition"]] = r["validation"]
    assert set(checks) == set(questions)
    rowdata, pairs = [], []
    for qid, q in questions.items():
        base = {"A":"X","B":"Y"}[candidates[qid]]
        ref = {"A":"X","B":"Y"}[q["reference"]]
        vals = [checks[qid][layout] for layout in ("O","S")]
        end, why = decide(base, vals, require_coherence=False)
        rowdata.append((base,end,ref))
        pairs.append(dict(id=qid,candidate=base,O=vals[0].get("answer_canonical"),S=vals[1].get("answer_canonical"),
                          incoherent=any(v.get("coherent") is False for v in vals),final=end,reference=ref,decision=why))
    metrics=score(rowdata)
    out.mkdir(parents=True,exist_ok=True)
    with (out/"phase1_pairs.csv").open("w",newline="") as h:
        w=csv.DictWriter(h,fieldnames=pairs[0]); w.writeheader();w.writerows(pairs)
    def gpu(path):
        m=v1.read_json(path/"COMPLETED.json")["model_placement_after"]["models"][0]
        return f"{m['size_vram']:,} / {m['size']:,}"
    table = [f"| {i} | {qid} | {a} | {b} | {r} |" for i,qid,a,b,r in sorted(differences)]
    historical = root/"results/exp_002_gate_offline/decisions.csv"
    hrows=list(csv.DictReader(historical.open()))
    hist=score([(r["baseline"],r["gate"],r["reference"]) for r in hrows])
    assert (hist["n"],hist["baseline"],hist["correct"],hist["repairs"],hist["damages"])==(100,68,74,8,2)
    lines=["# Phase 1 baseline and archived gate", "",
           f"On the same 100 questions BASE-DEV scored {base_correct}/100 and EXP-001-R1 scored {r1_correct}/100. All 100 option texts, A/B assignments, references, models and baseline messages match. The {len(differences)} differing choices are listed below. The runtime differed in multiple ways: BASE-DEV explicitly set seed 42, context 4096 and output limit 256, whereas R1 sent temperature 0 only. The kernels were 7.0.0-42 and -43. End snapshots showed {gpu(baseline)} versus {gpu(r1)} bytes of model memory in VRAM / total. The archives establish a runtime difference but cannot isolate a single causal parameter or per-question placement.", "",
           "| Original ID | Development ID | BASE-DEV | R1 | Reference |","|---:|---|---|---|---|",*table,"",
           "| Development replay | Baseline | Final | Repairs | Damages | Net pp | Change precision |","|---|---:|---:|---:|---:|---:|---:|",
           "| EXP-002 historical (both verdicts reject) | 68/100 | 74/100 | 8 | 2 | +6.00 | 80.0% |",
           f"| EXP-005 O/S final-choice agreement | {metrics['baseline']}/300 | {metrics['correct']}/300 | {metrics['repairs']} | {metrics['damages']} | {metrics['net_pp']:+.2f} | {metrics['precision']:.1%} |","",
           f"{sum(r['incoherent'] for r in pairs)} pairs had at least one inconsistent verdict. Both archival replays are exploratory. EXP-005 uses legacy prompts. The neutral double check needs its own pinned run. Protocol SHA-256: {v1.sha(root/'experiments/EXP-006.md')}.",""]
    (out/"PHASE1.md").write_text("\n".join(lines))
    print(metrics)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("project",type=Path);p.add_argument("output",type=Path);a=p.parse_args();run(a.project,a.output)
