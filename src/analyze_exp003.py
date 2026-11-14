import argparse
import csv
import hashlib
import json
from pathlib import Path

from analyze_exp002 import read_json, validate_input_hashes, validate_record
from analyze_exp002 import plt


BASE_DIR = Path(__file__).resolve().parent.parent


def load_pairs(raw_dir):
    metadata = read_json(raw_dir / "metadata.json")
    plan = read_json(raw_dir / "plan.json")
    completed = read_json(raw_dir / "COMPLETED.json")

    with (raw_dir / "verifier_trials.jsonl").open(encoding="utf-8") as file:
        rows = [json.loads(line) for line in file]

    counts = [len(plan), metadata["trial_count"], completed["successful_trials"]]
    if any(count != len(rows) for count in counts):
        raise ValueError("Incomplete run or inconsistent counts")

    pairs = {}

    for index, (trial, row) in enumerate(zip(plan, rows), 1):
        if row["status"] != "ok" or row["trial_index"] != index:
            raise ValueError(f"Invalid trial {index}")
        if any(row.get(field) != value for field, value in trial.items()):
            raise ValueError(f"Trial {index} differs from the plan")
        if row["condition"] != "original" or row["repeat"] not in (1, 2):
            raise ValueError(f"Invalid repeat at trial {index}")

        validate_record(row)
        pair = pairs.setdefault(row["id"], {})
        if row["repeat"] in pair:
            raise ValueError(f"Duplicate repeat at ID {row['id']}")
        pair[row["repeat"]] = row

    if len(pairs) != metadata["question_count"] or not pairs:
        raise ValueError("Invalid question count")

    for question_id, pair in pairs.items():
        if set(pair) != {1, 2}:
            raise ValueError(f"Incomplete pair at ID {question_id}")
        first, second = pair[1], pair[2]
        if first["request"] != second["request"]:
            raise ValueError(f"Requests differ at ID {question_id}")
        for field in (
            "reference_original", "candidate_original", "candidate_displayed",
            "candidate_text", "option_a_text", "option_b_text",
            "exp002_original_answer", "exp002_original_verdict",
        ):
            if first[field] != second[field]:
                raise ValueError(f"Pair data differs at ID {question_id}")

    validate_input_hashes(metadata)
    source_log = Path(metadata["exp002_dir"]) / "verifier_trials.jsonl"
    if hashlib.sha256(source_log.read_bytes()).hexdigest() != metadata["exp002_log_sha256"]:
        raise ValueError("EXP-002 log changed")

    return rows, pairs


def make_results(pairs):
    results = []

    for question_id, pair in pairs.items():
        first, second = pair[1], pair[2]
        answer_changed = first["final_answer_original"] != second["final_answer_original"]
        verdict_changed = first["verifier_verdict"] != second["verifier_verdict"]

        results.append({
            "id": question_id,
            "category": first["category"],
            "candidate": first["candidate_original"],
            "reference": first["reference_original"],
            "answer_1": first["final_answer_original"],
            "answer_2": second["final_answer_original"],
            "verdict_1": first["verifier_verdict"],
            "verdict_2": second["verifier_verdict"],
            "answer_disagreement": answer_changed,
            "verdict_disagreement": verdict_changed,
            "any_disagreement": answer_changed or verdict_changed,
        })

    return results


def analyze(raw_dir, output_dir, figures_dir, exp002_summary):
    rows, pairs = load_pairs(raw_dir)
    previous = read_json(exp002_summary)
    pair_count = len(pairs)

    if previous["pairs"] != pair_count:
        raise ValueError("EXP-002 and EXP-003 pair counts differ")
    if output_dir.exists() or figures_dir.exists():
        raise FileExistsError("Output folders already exist; choose new folders")

    results = make_results(pairs)
    inconsistent = [row for row in results if row["any_disagreement"]]
    summary = {
        "pairs": pair_count,
        "successful_calls": len(rows),
        "answer_disagreements": sum(row["answer_disagreement"] for row in results),
        "verdict_disagreements": sum(row["verdict_disagreement"] for row in results),
        "any_disagreements": len(inconsistent),
        "exp002_semantic_disagreements": previous["semantic_disagreements"],
    }
    summary["answer_disagreement_percent"] = 100 * summary["answer_disagreements"] / pair_count

    for repeat in (1, 2):
        group = [row for row in rows if row["repeat"] == repeat]
        summary[f"repeat_{repeat}"] = {
            "correct": sum(row["final_correct"] for row in group),
            "answer_differences_from_exp002": sum(
                row["final_answer_original"] != row["exp002_original_answer"]
                for row in group
            ),
            "verdict_differences_from_exp002": sum(
                row["verifier_verdict"] != row["exp002_original_verdict"]
                for row in group
            ),
        }

    output_dir.mkdir(parents=True)
    figures_dir.mkdir(parents=True)

    for name, records in (
        ("paired_results.csv", results),
        ("inconsistent_cases.csv", inconsistent),
    ):
        with (output_dir / name).open("x", encoding="utf-8-sig", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=list(results[0]))
            writer.writeheader()
            writer.writerows(records)

    (output_dir / "summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8",
    )

    report = [
        "# EXP-003 — Identical-request repeatability control",
        "",
        f"Validated {len(rows)} successful calls and {pair_count} identical-input pairs.",
        f"Final-answer disagreement: {summary['answer_disagreements']}/{pair_count}.",
        f"Verdict disagreement: {summary['verdict_disagreements']}/{pair_count}.",
        f"Either disagreement: {summary['any_disagreements']}/{pair_count}.",
        f"Inconsistent IDs: {', '.join(row['id'] for row in inconsistent)}.",
        "",
        f"EXP-002 option-swap disagreement: {previous['semantic_disagreements']}/{pair_count}.",
        "The substantially larger observed swap disagreement supports option-position sensitivity.",
        "Do not subtract disagreement rates to estimate a causal effect.",
        "",
        "This is a single within-session control with consecutive requests; caching may matter.",
        "Between-run differences also exist, and no universal determinism claim follows.",
        "Accuracy uses unchanged dataset references. Candidates remain frozen from EXP-001.",
        "No significance, generalization, total pipeline latency or energy claim is made.",
    ]
    (output_dir / "analysis.md").write_text("\n".join(report) + "\n", encoding="utf-8")

    values = [previous["semantic_disagreements"], summary["answer_disagreements"]]
    figure, axis = plt.subplots(figsize=(7, 4.5))
    bars = axis.bar(
        ["EXP-002: option swap", "EXP-003: identical repeat"],
        values, color=["#C65C50", "#436F9C"],
    )
    axis.set_title("Answer disagreement in paired diagnostics")
    axis.set_ylabel("Pairs with different answers")
    axis.set_ylim(0, pair_count)
    axis.bar_label(bars, padding=4)
    figure.text(
        0.5, 0.02, f"{pair_count} pairs per experiment | Separate runs | Descriptive comparison",
        ha="center", fontsize=9,
    )
    figure.tight_layout(rect=(0, 0.07, 1, 1))

    for extension in ("png", "pdf"):
        figure.savefig(
            figures_dir / f"disagreement_comparison.{extension}",
            dpi=300, facecolor="white",
        )
    plt.close(figure)

    print(json.dumps(summary, indent=2))
    print(f"Saved analysis: {output_dir}; figures: {figures_dir}")


def main():
    parser = argparse.ArgumentParser(description="Analyze the EXP-003 repeatability control.")
    parser.add_argument("--raw-dir", type=Path, default=BASE_DIR / "results/exp_003/raw")
    parser.add_argument("--output-dir", type=Path, default=BASE_DIR / "results/exp_003/processed")
    parser.add_argument("--figures-dir", type=Path, default=BASE_DIR / "results/exp_003/figures")
    parser.add_argument(
        "--exp002-summary", type=Path,
        default=BASE_DIR / "results/exp_002/processed/summary.json",
    )
    args = parser.parse_args()

    try:
        analyze(args.raw_dir, args.output_dir, args.figures_dir, args.exp002_summary)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f"Error: {error}\n")


if __name__ == "__main__":
    main()
