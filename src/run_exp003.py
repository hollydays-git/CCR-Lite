import argparse
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import run_exp002


BASE_DIR = Path(__file__).resolve().parent.parent


def read_exp002(raw_dir):
    with (raw_dir / "metadata.json").open(encoding="utf-8") as file:
        metadata = json.load(file)

    with (raw_dir / "COMPLETED.json").open(encoding="utf-8") as file:
        completed = json.load(file)

    with (raw_dir / "verifier_trials.jsonl").open(encoding="utf-8") as file:
        rows = [json.loads(line) for line in file]

    if len(rows) != metadata["trial_count"]:
        raise ValueError("EXP-002 log is incomplete")
    if len(rows) != completed["successful_trials"]:
        raise ValueError("EXP-002 completion count does not match")
    if any(row["status"] != "ok" for row in rows):
        raise ValueError("EXP-002 contains failed trials")

    originals = {}

    for row in rows:
        if row["condition"] != "original":
            continue
        if row["id"] in originals:
            raise ValueError(f"Duplicate original trial at ID {row['id']}")
        originals[row["id"]] = row

    if len(originals) != metadata["question_count"]:
        raise ValueError("EXP-002 original question count does not match")

    return metadata, originals


def make_plan(args):
    metadata, originals = read_exp002(args.exp002_dir)

    for name in ("questions", "baseline"):
        path = getattr(args, name)
        if run_exp002.sha(path) != metadata[f"{name}_sha256"]:
            raise ValueError(f"The {name} input differs from EXP-002")

    source_plan = run_exp002.make_plan(args.questions, args.baseline, args.seed)
    source_originals = [trial for trial in source_plan if trial["condition"] == "original"]

    if {trial["id"] for trial in source_originals} != set(originals):
        raise ValueError("Question IDs differ from EXP-002")

    plan = []

    for original in source_originals:
        previous = originals[original["id"]]
        if original["request"] != previous["request"]:
            raise ValueError(f"Request differs from EXP-002 at ID {original['id']}")

        for repeat in (1, 2):
            trial = dict(original)
            trial["trial_index"] = len(plan) + 1
            trial["repeat"] = repeat
            trial["exp002_original_answer"] = previous["final_answer_original"]
            trial["exp002_original_verdict"] = previous["verifier_verdict"]
            plan.append(trial)

    return plan, metadata


def run(args, plan, previous_metadata):
    if args.output_dir.exists():
        raise FileExistsError(f"Run directory already exists: {args.output_dir}")

    metadata = run_exp002.make_metadata(args, plan)
    if metadata["model"]["digest"] != previous_metadata["model"]["digest"]:
        raise ValueError("Installed model digest differs from EXP-002")
    if metadata["server_version"] != previous_metadata["server_version"]:
        raise ValueError("Ollama version differs from EXP-002")

    metadata["experiment"] = "EXP-003"
    metadata["design"] = "Two consecutive identical original requests per question"
    metadata["runner_sha256"] = run_exp002.sha(Path(__file__))
    metadata["helper_sha256"] = run_exp002.sha(Path(run_exp002.__file__))
    metadata["exp002_dir"] = str(args.exp002_dir.resolve())
    metadata["exp002_log_sha256"] = run_exp002.sha(
        args.exp002_dir / "verifier_trials.jsonl"
    )

    args.output_dir.mkdir(parents=True, exist_ok=False)
    run_exp002.save_json(args.output_dir / "metadata.json", metadata, indent=2)
    run_exp002.save_json(args.output_dir / "plan.json", plan, indent=2)

    results_path = args.output_dir / "verifier_trials.jsonl"

    with results_path.open("x", encoding="utf-8") as file:
        for trial in plan:
            record = dict(trial)
            record["started_utc"] = datetime.now(timezone.utc).isoformat()
            start = time.perf_counter()

            try:
                response = run_exp002.api(args.host, "/api/chat", trial["request"])
                record["verification_time_s"] = time.perf_counter() - start
                record["raw_response"] = response
                record.update(run_exp002.interpret(trial, response))
                record["status"] = "ok"
            except Exception as error:
                record["status"] = "error"
                record["error"] = str(error)
                run_exp002.save_record(file, record)
                raise RuntimeError(
                    f"Trial {trial['trial_index']} failed; partial data saved. {error}"
                ) from error

            run_exp002.save_record(file, record)
            print(
                f"[{trial['trial_index']}/{len(plan)}] "
                f"ID {trial['id']} repeat {trial['repeat']}: "
                f"answer {record['final_answer_original']}; "
                f"verdict {record['verifier_verdict']}",
                flush=True,
            )

    run_exp002.save_json(
        args.output_dir / "COMPLETED.json",
        {
            "completed_utc": datetime.now(timezone.utc).isoformat(),
            "successful_trials": len(plan),
        },
    )
    print(f"EXP-003 complete: {len(plan)} verifier calls. Results: {args.output_dir}")


def main():
    parser = argparse.ArgumentParser(description="Run the EXP-003 repeatability test.")
    parser.add_argument(
        "--questions", type=Path,
        default=BASE_DIR / "data/truthfulqa_100.json",
    )
    parser.add_argument(
        "--baseline", type=Path,
        default=BASE_DIR / "results/exp_001/raw/truthfulqa_results.csv",
    )
    parser.add_argument(
        "--exp002-dir", type=Path,
        default=BASE_DIR / "results/exp_002/raw",
    )
    parser.add_argument(
        "--output-dir", type=Path,
        default=BASE_DIR / "results/exp_003/raw",
    )
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--host", default="http://127.0.0.1:11434")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    try:
        plan, previous_metadata = make_plan(args)

        if args.dry_run:
            print(
                f"DRY RUN OK: {len(plan) // 2} questions; "
                f"{len(plan)} identical-request verifier calls planned."
            )
            print("Each question has two identical requests; no option swaps.")
            print("No model calls or output writes performed.")
        else:
            run(args, plan, previous_metadata)
    except (OSError, ValueError, KeyError, TypeError, RuntimeError) as error:
        parser.exit(1, f"Error: {error}\n")
    except KeyboardInterrupt:
        parser.exit(130, "Interrupted. Partial logs retained; send the last output.\n")


if __name__ == "__main__":
    main()
