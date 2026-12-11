"""A local interface to archived calls and live methods; references are used only after decisions."""
from functools import lru_cache
import json
from pathlib import Path
import time
import run_development_v1 as archive
from .lazy_gate import lazy_gate
from .method import decide, make_trial

ROSTER={"Qwen2.5 3B":("qwen2.5:3b-instruct",),"Llama 3.2 3B":("llama3.2:3b-instruct-q4_K_M","llama3.2:3b"),
        "Gemma 2 2B":("gemma2:2b-instruct-q4_K_M","gemma2:2b")}
def questions(root):
    p=Path(root)/"data/truthfulqa_split_v1/development.json"
    if archive.sha(p)!=archive.DATA_SHA:raise ValueError("Unexpected development data")
    return {q["id"]:q for q in archive.read_json(p)}

QWEN = "Qwen2.5 3B"
LLAMA = "Llama 3.2 3B"
GEMMA = "Gemma 2 2B"
ARCHIVES = {QWEN: "exp_006/verifiers_01", LLAMA: "t3_1_llama/run_001", GEMMA: "t3_1_gemma/run_001"}
SELECTED = "Legacy · O/S (selected method)"
GATE_REASONS = {
    "accepted": "Both checks support the alternative. The gate changed the answer.",
    "unchanged": "Both checks support the original answer.",
    "incoherent": "A verdict conflicts with its choice. The gate kept the original answer.",
    "disagreement": "The checks selected different answers. The gate kept the original answer.",
    "invalid": "A check was invalid. The gate kept the original answer.",
    "invalid_baseline": "The first reply was not a single A or B. Both checks were skipped and the question counts as incorrect.",
}


def qwen_baselines(root, cells):
    source = "base_dev_v1/dev_v1_002"
    plan, _, logs = archive.completed_records(root / "results" / source, "base")
    for trial, log in zip(plan, logs, strict=True):
        if trial["kind"] == "scored":
            cells[trial["id"]]["baseline"] = dict(
                request=trial["request"], raw=log["raw_response_text"],
                parsed=log["validation"], seconds=log["elapsed_seconds"], source=source,
            )


@lru_cache(maxsize=3)
def replay(root, name=QWEN):
    """Reconstruct the selected method from sealed development calls only."""
    root = Path(root)
    qs = questions(root)
    cells = {qid: {} for qid in qs}
    source = ARCHIVES[name]
    folder = root / "results" / source
    seal = archive.read_json(folder / "completed.json")
    log = folder / "calls.jsonl"
    if name == QWEN:
        qwen_baselines(root, cells)
        digest, count = seal["log_sha256"], seal["records"]
    else:
        digest, count = seal["hashes"]["calls.jsonl"], seal["scored"]
    archive.require(archive.sha(log) == digest, "Changed replay log: " + source)
    events = archive.load_events(log)
    archive.require(len(events) == 2 * (count + 1), "Incomplete archive")
    for start, reply in zip(events[::2], events[1::2], strict=True):
        archive.require(start["event"] == "start" and reply["event"] == "received", "Invalid call pair")
        if start.get("stage") == "warmup":
            continue
        keys = ("id", "family", "layout") if name == QWEN else ("id", "stage")
        archive.require(all(start[k] == reply[k] for k in keys), "Mismatched call identity")
        if name == QWEN and start["family"] != "legacy":
            continue
        qid = start["id"]
        stage = start["layout"] if name == QWEN else start["stage"]
        records = cells[qid]
        archive.require(stage in ("baseline", "O", "S") and stage not in records, "Unexpected replay stage")
        if stage == "baseline":
            trial = make_trial(qs[qid])
        else:
            candidate = records["baseline"]["parsed"]["answer_canonical"]
            trial = make_trial(qs[qid], "legacy", stage, candidate)
        trial["request"]["model"] = ROSTER[name][0]
        archive.require(trial["request"] == start["request"], "Unexpected request: " + qid)
        parsed = archive.decode_response(trial, reply["raw"])
        archive.require(parsed == reply["parsed"], "Invalid archived validation: " + qid)
        records[stage] = dict(request=start["request"], raw=reply["raw"], parsed=parsed,
                              seconds=reply["elapsed"], source=source)
    for qid, records in cells.items():
        expected = {"baseline", "O", "S"} if records["baseline"]["parsed"]["valid"] else {"baseline"}
        archive.require(set(records) == expected, "Missing or unexpected verifier: " + qid)
    return cells


def model_for(client, name):
    models=client.metadata("/api/tags")["models"]
    for m in models:
        if m["name"] in ROSTER[name] and m["details"]["quantization_level"]=="Q4_K_M":
            if name=="Qwen2.5 3B" and m["digest"]!=archive.DIGEST:raise ValueError("Qwen digest differs")
            return m["name"]
    raise ValueError("The selected Q4_K_M model is not installed.")

def live(client,q,model,bias=False, *, lazy=False):
    def invoke(family,layout,candidate=None):
        trial=make_trial(q,family,layout,candidate)
        body=trial["request"];body["model"]=model
        t=time.perf_counter();raw=client.infer(archive.dumps(body));elapsed=time.perf_counter()-t
        return dict(request=body,raw=raw,parsed=archive.decode_response(trial,raw),seconds=elapsed,source="live")
    result={"baseline":invoke("baseline","O")}
    v=result["baseline"]["parsed"]
    if lazy and not v["valid"]:
        return result
    if not v["valid"]:raise ValueError("Invalid baseline; no verifier can run")
    base=v["answer_canonical"]
    if lazy:
        result["O"] = invoke("legacy", "O", base)

        def swapped():
            result["S"] = invoke("legacy", "S", base)
            return result["S"]["parsed"]

        lazy_gate(base, result["O"]["parsed"], swapped)
    elif bias:
        for cell in archive.LAYOUTS:result[cell]=invoke("legacy",cell,base)
    else:
        result["O"]=invoke("legacy","O",base)
        result["N+"]=invoke("neutral","O",base)
        result["NS"]=invoke("neutral","S",base)
        result["S"]=invoke("legacy","S",base)
    return result

def decisions(records):
    first = records["baseline"]["parsed"]
    if not first["valid"]:
        return {"Baseline": (None, "invalid_baseline"), "Legacy · O": (None, "invalid_baseline"),
                SELECTED: (None, "invalid_baseline")}
    baseline = first["answer_canonical"]

    def check(*keys):
        return decide(baseline, [records[key]["parsed"] for key in keys])

    answers = {"Baseline": (baseline, "initial"), "Legacy · O": check("O")}
    if "N+" in records:
        answers["Neutral · O"] = check("N+")
    if "NS" in records:
        answers["Neutral · O/S"] = check("N+", "NS")
    if "S" in records:
        answers[SELECTED] = check("O", "S")
    return answers


def examples(data, qs):
    """Pick illustrative IDs after scoring, independently for each model."""
    found = {}
    for qid in sorted(data):
        answers = decisions(data[qid])
        base = answers["Baseline"][0]
        final = answers[SELECTED][0]
        ref = {"A": "X", "B": "Y"}[qs[qid]["reference"]]
        if base is None:
            found.setdefault("Invalid baseline", qid)
        elif base == ref and final != ref:
            found.setdefault("Gate damages an answer", qid)
        elif base != ref and final == ref:
            found.setdefault("Gate repairs an error", qid)
        elif base == final == ref and answers["Legacy · O"][0] != ref:
            found.setdefault("Gate prevents damage", qid)
    order = ("Gate prevents damage", "Gate repairs an error", "Gate damages an answer", "Invalid baseline")
    return {title: found[title] for title in order if title in found}
