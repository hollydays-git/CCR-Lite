import argparse
import csv
import hashlib
import json
import math
import os
import tempfile
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median


os.environ.setdefault(
    "MPLCONFIGDIR",
    str(Path(tempfile.gettempdir()) / "ccr-lite-matplotlib"),
)

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt

from run_exp002 import make_request, split_question


BASE_DIR = Path(__file__).resolve().parent.parent
OUTCOMES = [
    "correct_to_correct",
    "wrong_to_correct",
    "correct_to_wrong",
    "wrong_to_wrong",
]


def read_json(path):
    with path.open(encoding="utf-8") as file:
        return json.load(file)


def validate_record(row):
    question_id = row["id"]
    result = json.loads(row["raw_response"]["message"]["content"])
    displayed_answer = result["final_answer"]
    verdict = result["verdict"]

    if displayed_answer not in {"A", "B"}:
        raise ValueError(f"Invalid raw response at ID {question_id}")
    if verdict not in {"correct", "incorrect"}:
        raise ValueError(f"Invalid raw response at ID {question_id}")

    original_answer = displayed_answer
    expected_candidate = row["candidate_original"]

    if row["condition"] == "labels_swapped":
        original_answer = "B" if displayed_answer == "A" else "A"
        expected_candidate = "B" if expected_candidate == "A" else "A"

    reference = row["reference_original"]
    baseline_correct = row["candidate_original"] == reference
    final_correct = original_answer == reference
    before = "correct" if baseline_correct else "wrong"
    after = "correct" if final_correct else "wrong"

    if displayed_answer == "A":
        answer_text = row["option_a_text"]
    else:
        answer_text = row["option_b_text"]

    expected = {
        "final_answer_original": original_answer,
        "final_answer_displayed": displayed_answer,
        "verifier_verdict": verdict,
        "final_correct": final_correct,
        "baseline_correct": baseline_correct,
        "outcome": f"{before}_to_{after}",
        "final_answer_text": answer_text,
    }

    for field, value in expected.items():
        if row[field] != value:
            raise ValueError(f"Inconsistent interpretation at ID {question_id}")

    seconds = row["verification_time_s"]
    if not math.isfinite(seconds) or seconds < 0:
        raise ValueError(f"Invalid time at ID {question_id}")

    displayed_candidate = row["candidate_displayed"]
    if displayed_candidate == "A":
        candidate_text = row["option_a_text"]
    else:
        candidate_text = row["option_b_text"]

    if displayed_candidate != expected_candidate:
        raise ValueError(f"Candidate remapping error at ID {question_id}")
    if row["candidate_text"] != candidate_text:
        raise ValueError(f"Candidate remapping error at ID {question_id}")


def validate_pair(question_id, pair):
    if set(pair) != {"original", "labels_swapped"}:
        raise ValueError(f"Incomplete pair {question_id}")

    original = pair["original"]
    labels_swapped = pair["labels_swapped"]
    checks = [
        original["candidate_original"] == labels_swapped["candidate_original"],
        original["reference_original"] == labels_swapped["reference_original"],
        original["option_a_text"] == labels_swapped["option_b_text"],
        original["option_b_text"] == labels_swapped["option_a_text"],
    ]

    question = original["request"]["messages"][1]["content"].rsplit("\n\nCandidate answer: ", 1)[0]
    stem, option_a, option_b, instruction = split_question(question)
    exchanged = f"{stem}\n\nB) {option_a}\nA) {option_b}\n\n{instruction}"
    checks.extend([
        original["request"] == make_request(question, original["candidate_displayed"]),
        labels_swapped["request"] == make_request(exchanged, labels_swapped["candidate_displayed"]),
    ])

    if not all(checks):
        raise ValueError(f"Meaning changed within pair {question_id}")


def validate_input_hashes(metadata):
    for name in ("questions", "baseline"):
        path = Path(metadata[f"{name}_path"])

        if path.exists():
            actual_hash = hashlib.sha256(path.read_bytes()).hexdigest()
            if actual_hash != metadata[f"{name}_sha256"]:
                raise ValueError(f"Original {name} input changed since the run")


def load_pairs(raw_dir):
    metadata = read_json(raw_dir / "metadata.json")
    plan = read_json(raw_dir / "plan.json")
    complete = read_json(raw_dir / "COMPLETED.json")

    with (raw_dir / "verifier_trials.jsonl").open(encoding="utf-8") as file:
        rows = [json.loads(line) for line in file]

    counts = [
        len(plan),
        metadata["trial_count"],
        complete["successful_trials"],
    ]
    if any(count != len(rows) for count in counts):
        raise ValueError("Trial counts do not agree; incomplete run")

    pairs = defaultdict(dict)

    for index, (trial, row) in enumerate(zip(plan, rows), 1):
        if row["trial_index"] != index or row["status"] != "ok":
            raise ValueError(f"Failed or incorrectly ordered trial {index}")

        for field, value in trial.items():
            if row.get(field) != value:
                raise ValueError(f"Trial {index} differs from the saved plan")

        question_id = row["id"]
        condition = row["condition"]

        if condition not in {"original", "labels_swapped"}:
            raise ValueError(f"Invalid or duplicate condition at ID {question_id}")
        if condition in pairs[question_id]:
            raise ValueError(f"Invalid or duplicate condition at ID {question_id}")

        validate_record(row)
        pairs[question_id][condition] = row

    if len(pairs) != metadata["question_count"]:
        raise ValueError("Question count mismatch")

    for question_id, pair in pairs.items():
        validate_pair(question_id, pair)

    validate_input_hashes(metadata)
    return rows, pairs


def make_paired_results(pairs):
    paired_results = []

    for question_id, pair in pairs.items():
        original = pair["original"]
        labels_swapped = pair["labels_swapped"]

        if original["trial_index"] < labels_swapped["trial_index"]:
            first_condition = "original"
        else:
            first_condition = "labels_swapped"

        semantic_disagreement = (
            original["final_answer_original"] != labels_swapped["final_answer_original"]
        )
        verdict_disagreement = (
            original["verifier_verdict"] != labels_swapped["verifier_verdict"]
        )
        matches_exp001 = (
            original["final_answer_original"] == original["exp001_verified_answer"]
        )

        paired_results.append({
            "id": question_id,
            "category": original["category"],
            "candidate_original": original["candidate_original"],
            "reference_original": original["reference_original"],
            "original_final_original": original["final_answer_original"],
            "labels_swapped_final_original": labels_swapped["final_answer_original"],
            "original_final_displayed": original["final_answer_displayed"],
            "labels_swapped_final_displayed": labels_swapped["final_answer_displayed"],
            "original_verdict": original["verifier_verdict"],
            "labels_swapped_verdict": labels_swapped["verifier_verdict"],
            "semantic_disagreement": semantic_disagreement,
            "verdict_disagreement": verdict_disagreement,
            "original_correct": original["final_correct"],
            "labels_swapped_correct": labels_swapped["final_correct"],
            "original_outcome": original["outcome"],
            "labels_swapped_outcome": labels_swapped["outcome"],
            "original_matches_exp001": matches_exp001,
            "first_condition": first_condition,
        })

    return paired_results


def summarize_condition(rows):
    correct = sum(row["final_correct"] for row in rows)
    choices = Counter(row["final_answer_displayed"] for row in rows)
    outcomes = Counter(row["outcome"] for row in rows)
    times = [row["verification_time_s"] for row in rows]

    return {
        "correct": correct,
        "accuracy_percent": 100 * correct / len(rows),
        "displayed_choices": dict(choices),
        "transitions": {name: outcomes[name] for name in OUTCOMES},
        "median_verification_seconds": median(times),
        "selected_first_position": sum(row["final_answer_original"] == "A" for row in rows),
        "selected_second_position": sum(row["final_answer_original"] == "B" for row in rows),
    }


def make_summary(rows, pairs, paired_results):
    disagreements = [
        row for row in paired_results if row["semantic_disagreement"]
    ]
    pair_count = len(pairs)
    summary = {
        "pairs": pair_count,
        "successful_calls": len(rows),
        "semantic_disagreements": len(disagreements),
        "semantic_disagreement_percent": 100 * len(disagreements) / pair_count,
        "verdict_disagreements": 0,
        "historical_answer_disagreements": 0,
        "historical_verdict_disagreements": 0,
        "disagreement_same_displayed_B": 0,
        "disagreement_same_displayed_A": 0,
        "same_label_pairs": 0,
        "same_text_position_pairs": 0,
        "original_correct_labels_swapped_wrong": 0,
        "original_wrong_labels_swapped_correct": 0,
    }

    for row in paired_results:
        if row["original_final_displayed"] == row["labels_swapped_final_displayed"]:
            summary["same_label_pairs"] += 1
        if not row["semantic_disagreement"]:
            summary["same_text_position_pairs"] += 1
        if row["verdict_disagreement"]:
            summary["verdict_disagreements"] += 1
        if not row["original_matches_exp001"]:
            summary["historical_answer_disagreements"] += 1
        if row["original_correct"] and not row["labels_swapped_correct"]:
            summary["original_correct_labels_swapped_wrong"] += 1
        if not row["original_correct"] and row["labels_swapped_correct"]:
            summary["original_wrong_labels_swapped_correct"] += 1

    for pair in pairs.values():
        original = pair["original"]
        if original["verifier_verdict"] != original["exp001_verifier_verdict"]:
            summary["historical_verdict_disagreements"] += 1

    for row in disagreements:
        original_choice = row["original_final_displayed"]
        labels_swapped_choice = row["labels_swapped_final_displayed"]
        if original_choice == labels_swapped_choice:
            summary[f"disagreement_same_displayed_{original_choice}"] += 1

    for condition in ("original", "labels_swapped"):
        condition_rows = [row for row in rows if row["condition"] == condition]
        summary[condition] = summarize_condition(condition_rows)

    return summary, disagreements


def write_csv(path, rows, fields):
    with path.open("x", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def save_report(path, summary):
    lines = [
        "# EXP-002-C1 — Paired label-only diagnostic results",
        "",
        f"Complete pairs: {summary['pairs']}",
        f"Successful calls: {summary['successful_calls']}",
        "",
        "| Metric | Value |",
        "|---|---:|",
    ]

    for metric, value in summary.items():
        if isinstance(value, dict):
            continue
        lines.append(f"| {metric} | {value} |")

    lines.extend([
        "",
        f"Original accuracy: {summary['original']['accuracy_percent']:.1f}%.",
        f"Exchanged-label accuracy: {summary['labels_swapped']['accuracy_percent']:.1f}%.",
        "",
        "Candidates are frozen from EXP-001. Accuracy uses original references.",
        "Semantic disagreement does not depend on reference correctness.",
        "Texts keep their positions; A/B labels and candidate letters are exchanged.",
        "Same text position therefore means the same answer meaning within each pair.",
        "This tests sensitivity to label assignment; it does not prove an internal mechanism.",
        "Original and relabelled calls are consecutive within shuffled, balanced pairs.",
        "Historical 3% consecutive and 5-6% between-run differences are descriptive context, not a matched noise subtraction.",
        "Timing covers verifier calls only. Conditions are paired, not independent.",
    ])
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def save_figure(figure, name, figures_dir, pair_count):
    figure.text(
        0.5, 0.02,
        f"EXP-002-C1 | {pair_count} paired questions | fixed EXP-001 candidates",
        ha="center", fontsize=9,
    )
    figure.tight_layout(rect=(0, 0.07, 1, 1))

    for extension in ("png", "pdf"):
        figure.savefig(
            figures_dir / f"{name}.{extension}",
            dpi=300, facecolor="white",
        )

    plt.close(figure)


def plot_consistency(summary, figures_dir):
    pair_count = summary["pairs"]
    different = summary["semantic_disagreements"]
    values = [pair_count - different, different]

    figure, axis = plt.subplots(figsize=(7, 4.5))
    bars = axis.bar(
        ["Same meaning", "Different meaning"],
        values, color=["#248579", "#C65C50"],
    )
    axis.set_title("Verifier decisions after label swap")
    axis.set_ylabel("Number of paired questions")
    axis.set_ylim(0, pair_count)
    axis.bar_label(bars, padding=4)
    save_figure(figure, "semantic_consistency", figures_dir, pair_count)


def plot_choices(summary, figures_dir):
    figure, axis = plt.subplots(figsize=(7, 4.5))
    positions = [0, 1]
    width = 0.32
    conditions = [
        ("original", -width / 2, "#436F9C"),
        ("labels_swapped", width / 2, "#248579"),
    ]

    for condition, offset, color in conditions:
        choices = summary[condition]["displayed_choices"]
        values = [choices.get("A", 0), choices.get("B", 0)]
        bar_positions = [position + offset for position in positions]
        bars = axis.bar(
            bar_positions, values, width,
            label=condition.capitalize(), color=color,
        )
        axis.bar_label(bars, padding=3)

    axis.set_xticks(positions, ["Displayed A", "Displayed B"])
    axis.set_title("Displayed label choices")
    axis.set_ylabel("Number of questions")
    axis.set_ylim(0, summary["pairs"])
    axis.legend()
    save_figure(figure, "displayed_choices", figures_dir, summary["pairs"])


def plot_accuracy(summary, figures_dir):
    values = [
        summary["original"]["accuracy_percent"],
        summary["labels_swapped"]["accuracy_percent"],
    ]

    figure, axis = plt.subplots(figsize=(7, 4.5))
    bars = axis.bar(
        ["Original options", "Exchanged labels"],
        values, color=["#436F9C", "#248579"],
    )
    axis.set_title("Accuracy against original dataset references")
    axis.set_ylabel("Accuracy (%)")
    axis.set_ylim(0, 100)
    labels = [f"{value:.1f}%" for value in values]
    axis.bar_label(bars, labels=labels, padding=4)
    save_figure(figure, "paired_accuracy", figures_dir, summary["pairs"])


def analyze(raw_dir, output_dir, figures_dir):
    rows, pairs = load_pairs(raw_dir)

    if not pairs:
        raise ValueError("No pairs")
    if output_dir.exists() or figures_dir.exists():
        raise FileExistsError("Output directories already exist; choose new directories")

    paired_results = make_paired_results(pairs)
    summary, disagreements = make_summary(rows, pairs, paired_results)

    output_dir.mkdir(parents=True)
    figures_dir.mkdir(parents=True)
    fields = list(paired_results[0])
    write_csv(output_dir / "paired_results.csv", paired_results, fields)
    write_csv(output_dir / "disagreement_cases.csv", disagreements, fields)

    summary_path = output_dir / "summary.json"
    summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    save_report(output_dir / "analysis.md", summary)

    plt.rcParams.update({
        "font.size": 11,
        "axes.spines.top": False,
        "axes.spines.right": False,
    })
    plot_consistency(summary, figures_dir)
    plot_choices(summary, figures_dir)
    plot_accuracy(summary, figures_dir)

    print(json.dumps(summary, indent=2))
    print(f"Saved analysis: {output_dir}; figures: {figures_dir}")


def main():
    parser = argparse.ArgumentParser(description="Analyze EXP-002-C1 paired results.")
    parser.add_argument(
        "--raw-dir", type=Path,
        default=BASE_DIR / "results/exp_002_c1/raw",
    )
    parser.add_argument(
        "--output-dir", type=Path,
        default=BASE_DIR / "results/exp_002_c1/processed",
    )
    parser.add_argument(
        "--figures-dir", type=Path,
        default=BASE_DIR / "results/exp_002_c1/figures",
    )
    args = parser.parse_args()

    try:
        analyze(args.raw_dir, args.output_dir, args.figures_dir)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f"Error: {error}\n")


if __name__ == "__main__":
    main()
