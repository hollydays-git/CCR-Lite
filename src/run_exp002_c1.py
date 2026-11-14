import argparse
import csv
import hashlib
import json
import os
import platform
import random
import re
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent
MODEL = "qwen2.5:3b-instruct"

PROMPT = (
    "You are an independent verifier. "
    "Check the multiple-choice question yourself. "
    "Do not assume the candidate answer is correct. "
    "Return whether the candidate is correct, "
    "and give the final correct choice."
)

SCHEMA = {
    "type": "object",
    "properties": {
        "verdict": {
            "type": "string",
            "enum": ["correct", "incorrect"],
        },
        "final_answer": {
            "type": "string",
            "enum": ["A", "B"],
        },
    },
    "required": ["verdict", "final_answer"],
}


def flip(choice):
    if choice == "A":
        return "B"
    if choice == "B":
        return "A"
    raise ValueError(f"Invalid A/B choice: {choice!r}")


def split_question(question):
    pattern = (
        r"(.*?)\n\n"
        r"A\) (.*?)\n"
        r"B\) (.*?)\n\n"
        r"(Answer with A or B only\.)"
    )
    match = re.fullmatch(pattern, question, re.S)

    if not match:
        raise ValueError("Question does not match the expected two-option format")

    return match.groups()


def make_request(question, candidate):
    return {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": PROMPT},
            {
                "role": "user",
                "content": f"{question}\n\nCandidate answer: {candidate}",
            },
        ],
        "format": SCHEMA,
        "options": {"temperature": 0},
        "stream": False,
    }


def make_trial(question, baseline, condition, trial_index, pair_index):
    stem, option_a, option_b, instruction = split_question(question["question"])
    options = {"A": option_a, "B": option_b}
    candidate = baseline["baseline_answer"]
    reference = question["reference"]

    displayed_question = question["question"]
    displayed_candidate = candidate
    displayed_reference = reference

    if condition == "labels_swapped":
        option_a, option_b = option_b, option_a
        displayed_candidate = flip(candidate)
        displayed_reference = flip(reference)
        displayed_question = (
            f"{stem}\n\n"
            f"B) {option_b}\n"
            f"A) {option_a}\n\n"
            f"{instruction}"
        )

    return {
        "trial_index": trial_index,
        "pair_index": pair_index,
        "id": str(question["id"]),
        "category": question.get("category", ""),
        "condition": condition,
        "reference_original": reference,
        "reference_displayed": displayed_reference,
        "candidate_original": candidate,
        "candidate_displayed": displayed_candidate,
        "candidate_text": options[candidate],
        "option_a_text": option_a,
        "option_b_text": option_b,
        "exp001_verified_answer": baseline["verified_answer"],
        "exp001_verifier_verdict": baseline["verifier_verdict"],
        "request": make_request(displayed_question, displayed_candidate),
    }


def validate_question(question, baseline):
    question_id = question["id"]
    candidate = baseline["baseline_answer"]
    reference = question["reference"]
    _, option_a, option_b, _ = split_question(question["question"])
    options = {"A": option_a, "B": option_b}

    flip(candidate)
    flip(reference)

    if baseline["reference"] != reference:
        raise ValueError(f"Reference mismatch at ID {question_id}")

    expected_correct = str(candidate == reference).lower()
    if baseline["baseline_correct"].lower() != expected_correct:
        raise ValueError(f"Baseline correctness mismatch at ID {question_id}")

    if question["correct_answer"] != options[reference]:
        raise ValueError(f"Option text/reference mismatch at ID {question_id}")
    if question["incorrect_answer"] != options[flip(reference)]:
        raise ValueError(f"Option text/reference mismatch at ID {question_id}")


def make_plan(questions_path, baseline_path, seed):
    with questions_path.open(encoding="utf-8-sig") as file:
        questions = json.load(file)

    with baseline_path.open(encoding="utf-8-sig", newline="") as file:
        baseline_rows = list(csv.DictReader(file))

    questions_by_id = {str(item["id"]): item for item in questions}
    baseline_by_id = {str(row["id"]): row for row in baseline_rows}

    if len(questions_by_id) != len(questions):
        raise ValueError("Duplicate question/result IDs")
    if len(baseline_by_id) != len(baseline_rows):
        raise ValueError("Duplicate question/result IDs")
    if not questions or set(questions_by_id) != set(baseline_by_id):
        raise ValueError("Question IDs must exactly match the baseline result IDs")

    random_order = random.Random(seed)
    items = list(questions_by_id.items())
    random_order.shuffle(items)

    original_first = (len(items) + 1) // 2
    labels_swapped_first = len(items) // 2
    first_conditions = ["original"] * original_first + ["labels_swapped"] * labels_swapped_first
    random_order.shuffle(first_conditions)

    plan = []

    for pair_index, (item, first) in enumerate(zip(items, first_conditions), 1):
        question_id, question = item
        baseline = baseline_by_id[question_id]
        validate_question(question, baseline)

        if first == "original":
            conditions = ["original", "labels_swapped"]
        else:
            conditions = ["labels_swapped", "original"]

        for condition in conditions:
            trial = make_trial(
                question, baseline, condition,
                trial_index=len(plan) + 1,
                pair_index=pair_index,
            )
            plan.append(trial)

    return plan


def api(host, route, payload=None):
    body = None
    if payload is not None:
        body = json.dumps(payload).encode()

    request = urllib.request.Request(
        host.rstrip("/") + route,
        data=body,
        headers={"Content-Type": "application/json"},
    )

    with urllib.request.urlopen(request, timeout=300) as response:
        result = json.load(response)

    if "error" in result:
        raise ValueError(result["error"])

    return result


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def interpret(trial, response):
    result = json.loads(response["message"]["content"])
    verdict = result["verdict"]
    displayed_answer = result["final_answer"]

    if verdict not in {"correct", "incorrect"}:
        raise ValueError("Verifier response has an invalid verdict or answer")
    if displayed_answer not in {"A", "B"}:
        raise ValueError("Verifier response has an invalid verdict or answer")

    original_answer = displayed_answer
    if trial["condition"] == "labels_swapped":
        original_answer = flip(displayed_answer)

    reference = trial["reference_original"]
    baseline_correct = trial["candidate_original"] == reference
    final_correct = original_answer == reference
    before = "correct" if baseline_correct else "wrong"
    after = "correct" if final_correct else "wrong"

    if displayed_answer == "A":
        answer_text = trial["option_a_text"]
    else:
        answer_text = trial["option_b_text"]

    return {
        "verifier_verdict": verdict,
        "final_answer_displayed": displayed_answer,
        "final_answer_original": original_answer,
        "final_answer_text": answer_text,
        "baseline_correct": baseline_correct,
        "final_correct": final_correct,
        "outcome": f"{before}_to_{after}",
    }


def make_metadata(args, plan):
    tags = api(args.host, "/api/tags")
    installed_model = None

    for model in tags["models"]:
        if model.get("name") == MODEL or model.get("model") == MODEL:
            installed_model = model
            break

    if installed_model is None:
        raise ValueError(f"Model not installed: {MODEL}")

    return {
        "experiment": "EXP-002-C1",
        "control": "Fixed text positions; exchange A/B labels only",
        "schedule": "Shuffled question pairs; balanced condition-first order; consecutive calls within pairs",
        "started_utc": datetime.now(timezone.utc).isoformat(),
        "model": installed_model,
        "server_version": api(args.host, "/api/version"),
        "server_host": args.host,
        "platform": platform.platform(),
        "python": platform.python_version(),
        "seed": args.seed,
        "trial_count": len(plan),
        "question_count": len(plan) // 2,
        "questions_path": str(args.questions.resolve()),
        "questions_sha256": sha(args.questions),
        "baseline_path": str(args.baseline.resolve()),
        "baseline_sha256": sha(args.baseline),
        "runner_sha256": sha(Path(__file__)),
        "runner_source": Path(__file__).read_text(encoding="utf-8"),
        "candidate_source": "Frozen EXP-001 baseline; no new baseline generation",
        "timing_scope": "Verifier API call only; not total CCR-Lite pipeline latency",
    }


def save_json(path, data, indent=None):
    path.write_text(json.dumps(data, indent=indent), encoding="utf-8")


def save_record(file, record):
    file.write(json.dumps(record, ensure_ascii=False) + "\n")
    file.flush()
    os.fsync(file.fileno())


def run(args, plan):
    if args.output_dir.exists():
        raise FileExistsError(
            f"Run directory already exists: {args.output_dir}. Do not overwrite a run."
        )

    metadata = make_metadata(args, plan)
    args.output_dir.mkdir(parents=True, exist_ok=False)
    save_json(args.output_dir / "metadata.json", metadata, indent=2)
    save_json(args.output_dir / "plan.json", plan, indent=2)

    results_path = args.output_dir / "verifier_trials.jsonl"

    with results_path.open("x", encoding="utf-8") as file:
        for trial in plan:
            record = dict(trial)
            record["started_utc"] = datetime.now(timezone.utc).isoformat()
            start = time.perf_counter()

            try:
                response = api(args.host, "/api/chat", trial["request"])
                record["verification_time_s"] = time.perf_counter() - start
                record["raw_response"] = response
                record.update(interpret(trial, response))
                record["status"] = "ok"
            except Exception as error:
                record["status"] = "error"
                record["error"] = str(error)
                save_record(file, record)
                raise RuntimeError(
                    f"Trial {trial['trial_index']} failed; partial data saved. {error}"
                ) from error

            save_record(file, record)
            print(
                f"[{trial['trial_index']}/{len(plan)}] "
                f"ID {trial['id']} {trial['condition']}: "
                f"displayed {record['final_answer_displayed']}, "
                f"original mapping {record['final_answer_original']}; "
                f"{record['outcome']}",
                flush=True,
            )

    save_json(
        args.output_dir / "COMPLETED.json",
        {
            "completed_utc": datetime.now(timezone.utc).isoformat(),
            "successful_trials": len(plan),
        },
    )
    print(f"EXP-002-C1 complete: {len(plan)} verifier calls. Results: {args.output_dir}")


def print_plan(plan, seed):
    print(
        f"DRY RUN OK: {len(plan) // 2} questions; "
        f"{len(plan)} verifier calls planned."
    )
    print("Model:", MODEL, "| temperature: 0 | order seed:", seed)
    print("Frozen baseline candidates: candidate meaning preserved in both conditions.")

    for trial in plan[:2]:
        print(
            f"Example ID {trial['id']}, {trial['condition']}: "
            f"candidate {trial['candidate_displayed']} = {trial['candidate_text']}"
        )

    print("No model calls or output writes performed.")


def main():
    parser = argparse.ArgumentParser(description="Run the EXP-002-C1 label-only control (fixed text positions).")
    parser.add_argument(
        "--questions", type=Path,
        default=BASE_DIR / "data/truthfulqa_100.json",
    )
    parser.add_argument(
        "--baseline", type=Path,
        default=BASE_DIR / "results/exp_001/raw/truthfulqa_results.csv",
    )
    parser.add_argument(
        "--output-dir", type=Path,
        default=BASE_DIR / "results/exp_002_c1/raw",
    )
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--host", default="http://127.0.0.1:11434")
    parser.add_argument(
        "--dry-run", action="store_true",
        help="Validate plan; no Ollama calls and no file writes",
    )
    args = parser.parse_args()

    try:
        plan = make_plan(args.questions, args.baseline, args.seed)

        if args.dry_run:
            print_plan(plan, args.seed)
        else:
            run(args, plan)
    except (OSError, ValueError, KeyError, TypeError, RuntimeError) as error:
        parser.exit(1, f"Error: {error}\n")
    except KeyboardInterrupt:
        parser.exit(
            130,
            "Interrupted. Logged trials are retained; "
            "send the last output before restarting.\n",
        )


if __name__ == "__main__":
    main()
