"""Rebuild paired scores from sealed requests and raw replies without running Ollama."""
import argparse
import csv
import json
import math
import re
from collections import Counter
from pathlib import Path
from statistics import median

import run_development_v1 as archive
from ccr_lite.method import decide, score
from evaluate import interval
from run_t3_1_llama import order, trial_for, warmup


def check(ok, message):
    if not ok:
        raise ValueError(message)


def verify_placement(snapshot, config):
    model, = [m for m in snapshot["models"] if m["digest"] == config["digest"]]
    check(model["size"] == model["size_vram"] > 0, "GPU placement")
    check(model["context_length"] == config["options"]["num_ctx"], "Context length")


def read_response(pairs, trial, **labels):
    start, end = next(pairs)
    check(start["event"] == "start" and end["event"] == "received", "Request log")
    check(start["request"] == trial["request"], "Request body")
    check(all(start.get(k) == end.get(k) == v for k, v in labels.items()), "Request identity")
    parsed = archive.decode_response(trial, end["raw"])
    check(parsed == end["parsed"], "Response validation")
    check(math.isfinite(end["elapsed"]) and end["elapsed"] >= 0, "Response timing")
    return parsed, end


def read_question(question, pairs, config):
    qid = question["id"]
    trial = trial_for(question, "baseline", None, config)
    baseline, receipt = read_response(pairs, trial, id=qid, stage="baseline")
    candidate = baseline.get("answer_canonical")
    final, decision = candidate, "invalid_baseline"
    punctuation_only = False
    if baseline.get("reason") == "baseline_not_exact_letter":
        answer = json.loads(receipt["raw"])["message"]["content"].strip()
        punctuation_only = re.fullmatch(r"[AB][.)]", answer) is not None

    row = dict(id=qid, group_id=question["group_id"], baseline_displayed=baseline.get("answer_displayed"),
               baseline=candidate, baseline_valid=baseline["valid"], baseline_reason=baseline.get("reason"),
               baseline_s=receipt["elapsed"])
    checks = []
    for layout in ("O", "S"):
        response, elapsed = {}, 0.0
        if baseline["valid"]:
            trial = trial_for(question, layout, candidate, config)
            response, receipt = read_response(pairs, trial, id=qid, stage=layout)
            checks.append(response)
            elapsed = receipt["elapsed"]
        for field in ("valid", "reason", "answer_displayed", "answer_canonical", "verdict", "coherent"):
            row[f"{layout}_{field}"] = response.get(field)
        row[f"{layout}_s"] = elapsed
    if checks:
        final, decision = decide(candidate, checks)
    reference = {"A": "X", "B": "Y"}[question["reference"]]
    verifier_time = row["O_s"] + row["S_s"]
    row.update(final=final, reference=reference, decision=decision, baseline_correct=candidate == reference,
               final_correct=final == reference, verifier_s=verifier_time, total_s=row["baseline_s"] + verifier_time)
    return row, punctuation_only


def qwen_reference(root, questions):
    freeze = root / "experiments/EXP-006/four_arm_sha256.txt"
    for line in freeze.read_text().splitlines():
        digest, name = line.split("  ", 1)
        check(archive.sha(root / name) == digest, "Qwen freeze mismatch: " + name)
    metrics = archive.read_json(root / "results/exp_006/metrics.json")
    legacy = next(c for c in metrics["configurations"] if c["name"] == "legacy2")
    candidates, _ = archive.frozen_candidates(root / "results/base_dev_v1/dev_v1_002", questions)
    return dict(**legacy, baseline_B=sum(a == "B" for a in candidates.values()))


def summarize(root, out, family="llama"):
    run = root / f"results/t3_1_{family}/run_001"
    seal = archive.read_json(run / "completed.json")
    before = archive.read_json(run / "before.json")
    config = before["config"]
    for names, base in [(seal["hashes"], run), (before["sha256"], root), (before["input_hashes"], root)]:
        for name, digest in names.items():
            check(archive.sha(base / name) == digest, "Hash differs: " + name)
    questions, _, _ = archive.load_inputs(root)
    ids = order(questions, config)
    check(ids == before["order"] and len(ids) == seal["questions"] == 300, "Question schedule")
    gpu = archive.load_events(run / "placement.jsonl")
    check([g["id"] for g in gpu] == ids, "GPU coverage")
    verify_placement(archive.read_json(run / "after_warmup.json"), config)
    for record in gpu:
        verify_placement(record["snapshot"], config)
    verify_placement(seal["runtime"]["placement"], config)

    events = archive.load_events(run / "calls.jsonl")
    pairs = iter(zip(events[::2], events[1::2], strict=True))
    parsed, warmup_receipt = read_response(pairs, warmup(config), stage="warmup")
    check(parsed["valid"] and seal["warmups"] == 1, "Warm-up")
    rows = []
    punctuation_count = 0
    for qid in ids:
        row, punctuation = read_question(questions[qid], pairs, config)
        rows.append(row)
        punctuation_count += int(punctuation)
    check(next(pairs, None) is None, "Extra calls")

    valid_rows = [r for r in rows if r["baseline_valid"]]
    count = len(rows) + 2 * len(valid_rows)
    check(count == seal["scored"] and 2 * (count + 1) == len(events), "Wrong log count")
    by_layout = {k: Counter(r[f"{k}_answer_displayed"] or "invalid" for r in valid_rows) for k in ("O", "S")}
    pair_counts = Counter(r["O_answer_displayed"] + r["S_answer_displayed"] for r in valid_rows
                          if r["O_valid"] and r["S_valid"])
    scored = [(r["baseline"], r["final"], r["reference"]) for r in rows]
    groups = [r["group_id"] for r in rows]
    result = score(scored)
    result.update(
        ci=interval(scored, groups), model=config["model"], digest=config["digest"], gpu=before["runtime"]["gpu"],
        groups=len(set(groups)), baseline_valid=len(valid_rows), invalid_punctuation_only=punctuation_count,
        baseline_B=sum(r["baseline_displayed"] == "B" for r in rows), final_B=sum(r["final"] == "Y" for r in rows),
        calls=count, warmup_s=warmup_receipt["elapsed"], layout_counts=by_layout, displayed_pairs=pair_counts,
        decisions=Counter(r["decision"] for r in rows),
        time_s={k: sum(r[k] for r in rows) for k in ("baseline_s", "O_s", "S_s", "verifier_s", "total_s")},
        median_item_s=median(r["total_s"] for r in rows),
        screen_pass=result["net_pp"] >= 3 and (result["precision"] or 0) > .6,
        qwen=qwen_reference(root, questions), raw_sha256=seal["hashes"]["calls.jsonl"],
    )
    out.mkdir(exist_ok=True, parents=True)
    with (out / "per_question.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    (out / "summary.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    print("Validated baseline, final, repairs and damages:",
          result["baseline"], result["correct"], result["repairs"], result["damages"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--family", choices=("llama", "gemma"), default="llama")
    args = parser.parse_args()
    summarize(args.project, args.output, args.family)
