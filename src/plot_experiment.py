"""Create four report figures from one paired CCR-Lite experiment CSV.

Accuracy and transitions are measured against the supplied reference.
No records or timing outliers are dropped. No significance claim is made.
Requires matplotlib; all other imports are from the standard library.
"""

import argparse
import csv
import math
import os
import tempfile
from collections import Counter
from pathlib import Path
from statistics import median

# Work on headless machines and avoid writing configuration into the repository.
os.environ.setdefault("MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "ccr-lite-matplotlib"))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator


OUTCOMES = ["correct_to_correct", "wrong_to_correct", "correct_to_wrong", "wrong_to_wrong"]
TIMES = ["baseline_time_s", "verification_time_s", "ccr_total_time_s"]
NAMES = ["accuracy_comparison", "transition_counts", "latency_comparison", "verifier_detection"]


def boolean(value, field, key):
    if value.strip().lower() not in {"true", "false"}:
        raise ValueError(f"ID {key}: {field} must be True or False")
    return value.strip().lower() == "true"


def read_results(path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        required = {"id", "reference", "baseline_answer", "verified_answer", "verifier_verdict",
                    "baseline_correct", "ccr_correct", "outcome", *TIMES}
        missing = required - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"Missing columns: {', '.join(sorted(missing))}")
        rows = list(reader)
    if not rows:
        raise ValueError("Results CSV is empty")
    seen = set()
    for row in rows:
        key = row["id"]
        if not key or key in seen:
            raise ValueError(f"Empty or duplicate ID: {key!r}. Use one paired result per question.")
        seen.add(key)
        ref, before, after = (row[f] for f in ("reference", "baseline_answer", "verified_answer"))
        if any(v not in {"A", "B"} for v in (ref, before, after)):
            raise ValueError(f"ID {key}: expected valid A/B reference and answers")
        for field, expected in (("baseline_correct", before == ref), ("ccr_correct", after == ref)):
            row[field] = boolean(row[field], field, key)
            if row[field] != expected:
                raise ValueError(f"ID {key}: {field} disagrees with the reference")
        expected_outcome = f"{'correct' if before == ref else 'wrong'}_to_{'correct' if after == ref else 'wrong'}"
        if row["outcome"] != expected_outcome:
            raise ValueError(f"ID {key}: inconsistent outcome")
        if row["verifier_verdict"] not in {"correct", "incorrect"}:
            raise ValueError(f"ID {key}: verdict must be correct or incorrect")
        for field in TIMES:
            row[field] = float(row[field])
            if not math.isfinite(row[field]) or row[field] < 0:
                raise ValueError(f"ID {key}: {field} must be finite and nonnegative")
    return rows


def metrics(rows):
    n = len(rows)
    baseline = sum(r["baseline_correct"] for r in rows)
    final = sum(r["ccr_correct"] for r in rows)
    counts = Counter(r["outcome"] for r in rows)
    # Rows = actual baseline state; columns = verifier verdict.
    matrix = [[sum(not r["baseline_correct"] and r["verifier_verdict"] == v for r in rows)
               for v in ("incorrect", "correct")],
              [sum(r["baseline_correct"] and r["verifier_verdict"] == v for r in rows)
               for v in ("incorrect", "correct")]]
    return {"n": n, "baseline": baseline, "final": final,
            "accuracy": [100 * baseline / n, 100 * final / n],
            "transitions": [counts[o] for o in OUTCOMES],
            "latency": [median(r[f] for r in rows) for f in TIMES], "matrix": matrix}


def make_figures(rows, output, experiment, dataset, overwrite=False):
    destinations = [output / f"{name}.{ext}" for name in NAMES for ext in ("png", "pdf")]
    existing = [str(p) for p in destinations if p.exists()]
    if existing and not overwrite:
        raise FileExistsError("Figures already exist. Use a new output directory or --overwrite: " + existing[0])
    data = metrics(rows)
    output.mkdir(parents=True, exist_ok=True)
    subtitle = f"{experiment} | {dataset} | n = {data['n']}"
    plt.rcParams.update({"font.size": 11, "axes.spines.top": False, "axes.spines.right": False})

    def save(fig, name):
        fig.text(0.5, 0.015, subtitle, ha="center", fontsize=9)
        fig.tight_layout(rect=(0, 0.055, 1, 1))
        for ext in ("png", "pdf"):
            fig.savefig(output / f"{name}.{ext}", dpi=300, facecolor="white")
        plt.close(fig)

    fig, ax = plt.subplots(figsize=(6.5, 4.8))
    bars = ax.bar(["Baseline", "CCR-Lite"], data["accuracy"], color=["#436F9C", "#248579"])
    ax.set(ylim=(0, 100), ylabel="Accuracy against reference (%)", title="Answer accuracy")
    for bar, value, count in zip(bars, data["accuracy"], (data["baseline"], data["final"])):
        ax.text(bar.get_x() + bar.get_width()/2, value - 7 if value >= 90 else value + 2,
                f"{value:.1f}% ({count}/{data['n']})", ha="center")
    save(fig, NAMES[0])

    fig, ax = plt.subplots(figsize=(8, 4.8))
    bars = ax.bar(["Correct → Correct", "Wrong → Correct", "Correct → Wrong", "Wrong → Wrong"],
                  data["transitions"], color=["#8E9BA8", "#248579", "#C65C50", "#8E9BA8"])
    ax.set(ylabel="Number of questions", title="Answer transitions against reference",
           ylim=(0, max(data["transitions"]) * 1.2 + 1))
    ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    ax.tick_params(axis="x", labelsize=10)
    ax.bar_label(bars, padding=4)
    save(fig, NAMES[1])

    fig, ax = plt.subplots(figsize=(7, 4.8))
    bars = ax.bar(["Baseline", "Verification call", "CCR-Lite total"], data["latency"],
                  color=["#436F9C", "#8E9BA8", "#248579"])
    ax.set(ylabel="Median latency (s)", title="Median response time",
           ylim=(0, max(data["latency"]) * 1.25 + 0.01))
    ax.bar_label(bars, labels=[f"{v:.3f} s" for v in data["latency"]], padding=4)
    # These are separate medians; their heights need not add up.
    save(fig, NAMES[2])

    fig, ax = plt.subplots(figsize=(7, 5.4))
    ax.imshow(data["matrix"], cmap="Blues", vmin=0, vmax=max(1, max(map(max, data["matrix"]))))
    ax.set(xticks=[0, 1], yticks=[0, 1],
           xticklabels=["Incorrect", "Correct"], yticklabels=["Wrong", "Correct"],
           xlabel="Verifier verdict", ylabel="Baseline state against reference",
           title="Verifier error detection")
    annotations = [["TP: error detected", "FN: error missed"], ["FP: false alarm", "TN: accepted"]]
    largest = max(1, max(map(max, data["matrix"])))
    for i in range(2):
        for j in range(2):
            value = data["matrix"][i][j]
            ax.text(j, i, f"{value}\n{annotations[i][j]}", ha="center", va="center",
                    color="white" if value > largest * 0.55 else "black", fontsize=11)
    save(fig, NAMES[3])
    print(f"{experiment}: {data['n']} questions; accuracy {data['accuracy'][0]:.1f}% → {data['accuracy'][1]:.1f}%")
    print(f"Transitions (CC, WC, CW, WW): {data['transitions']}")
    base, _, total = data["latency"]
    print(f"Median latency: {base:.3f} s → {total:.3f} s")
    print(f"Ratio of medians: {total / base:.2f}x" if base > 0 else "Ratio of medians: undefined (zero baseline median)")
    print(f"Saved 4 PNG and 4 PDF figures in {output}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, required=True, help="CSV with one paired result per question")
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--experiment", required=True, help="For example EXP-001")
    parser.add_argument("--dataset", required=True, help="Explicit dataset/task description for figure captions")
    parser.add_argument("--overwrite", action="store_true", help="Replace existing generated figures")
    args = parser.parse_args()
    try:
        rows = read_results(args.results)
        make_figures(rows, args.output_dir, args.experiment, args.dataset, args.overwrite)
    except (OSError, ValueError, TypeError) as exc:
        parser.exit(1, f"Error: {exc}\n")


if __name__ == "__main__":
    main()
