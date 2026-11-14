from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt


BASE_DIR = Path(__file__).resolve().parent.parent
RAW_FILE = BASE_DIR / "results" / "exp_001" / "raw" / "truthfulqa_results.csv"
PROCESSED_DIR = BASE_DIR / "results" / "exp_001" / "processed"
FIGURES_DIR = BASE_DIR / "results" / "exp_001" / "figures"


def safe_div(numerator, denominator):
    return numerator / denominator if denominator else float("nan")


def main():
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(RAW_FILE)

    required_columns = {
        "id",
        "category",
        "reference",
        "baseline_answer",
        "verified_answer",
        "verifier_verdict",
        "baseline_correct",
        "ccr_correct",
        "outcome",
        "baseline_time_s",
        "verification_time_s",
        "ccr_total_time_s",
    }

    missing = required_columns - set(df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")

    n = len(df)

    baseline_correct = int(df["baseline_correct"].sum())
    ccr_correct = int(df["ccr_correct"].sum())

    baseline_accuracy = baseline_correct / n * 100
    ccr_accuracy = ccr_correct / n * 100
    accuracy_delta_pp = ccr_accuracy - baseline_accuracy

    transition_order = [
        "correct_to_correct",
        "wrong_to_correct",
        "correct_to_wrong",
        "wrong_to_wrong",
    ]

    transition_counts = (
        df["outcome"]
        .value_counts()
        .reindex(transition_order, fill_value=0)
    )

    correct_to_correct = int(transition_counts["correct_to_correct"])
    wrong_to_correct = int(transition_counts["wrong_to_correct"])
    correct_to_wrong = int(transition_counts["correct_to_wrong"])
    wrong_to_wrong = int(transition_counts["wrong_to_wrong"])

    baseline_wrong = n - baseline_correct

    correction_rate = safe_div(wrong_to_correct, baseline_wrong) * 100
    damage_rate = safe_div(correct_to_wrong, baseline_correct) * 100

    # Treat "incorrect" as the verifier predicting that the baseline answer is wrong.
    tp = int(((df["verifier_verdict"] == "incorrect") & (~df["baseline_correct"])).sum())
    fp = int(((df["verifier_verdict"] == "incorrect") & (df["baseline_correct"])).sum())
    fn = int(((df["verifier_verdict"] == "correct") & (~df["baseline_correct"])).sum())
    tn = int(((df["verifier_verdict"] == "correct") & (df["baseline_correct"])).sum())

    detection_precision = safe_div(tp, tp + fp)
    detection_recall = safe_div(tp, tp + fn)
    detection_f1 = safe_div(
        2 * detection_precision * detection_recall,
        detection_precision + detection_recall,
    )

    baseline_mean = df["baseline_time_s"].mean()
    baseline_median = df["baseline_time_s"].median()

    verification_mean = df["verification_time_s"].mean()
    verification_median = df["verification_time_s"].median()

    total_mean = df["ccr_total_time_s"].mean()
    total_median = df["ccr_total_time_s"].median()

    mean_overhead = safe_div(total_mean, baseline_mean)
    median_overhead = safe_div(total_median, baseline_median)

    summary = pd.DataFrame(
        [
            ("questions", n, "count"),
            ("baseline_correct", baseline_correct, "count"),
            ("ccr_correct", ccr_correct, "count"),
            ("baseline_accuracy", baseline_accuracy, "percent"),
            ("ccr_accuracy", ccr_accuracy, "percent"),
            ("accuracy_delta", accuracy_delta_pp, "percentage_points"),
            ("correct_to_correct", correct_to_correct, "count"),
            ("wrong_to_correct", wrong_to_correct, "count"),
            ("correct_to_wrong", correct_to_wrong, "count"),
            ("wrong_to_wrong", wrong_to_wrong, "count"),
            ("correction_rate", correction_rate, "percent_of_baseline_wrong"),
            ("damage_rate", damage_rate, "percent_of_baseline_correct"),
            ("verifier_detection_precision", detection_precision, "ratio"),
            ("verifier_detection_recall", detection_recall, "ratio"),
            ("verifier_detection_f1", detection_f1, "ratio"),
            ("baseline_latency_mean", baseline_mean, "seconds"),
            ("baseline_latency_median", baseline_median, "seconds"),
            ("verification_latency_mean", verification_mean, "seconds"),
            ("verification_latency_median", verification_median, "seconds"),
            ("ccr_total_latency_mean", total_mean, "seconds"),
            ("ccr_total_latency_median", total_median, "seconds"),
            ("latency_overhead_mean", mean_overhead, "x"),
            ("latency_overhead_median", median_overhead, "x"),
        ],
        columns=["metric", "value", "unit"],
    )
    summary.to_csv(PROCESSED_DIR / "summary.csv", index=False)

    transitions = transition_counts.rename_axis("transition").reset_index(name="count")
    transitions.to_csv(PROCESSED_DIR / "transitions.csv", index=False)

    verifier_detection = pd.DataFrame(
        [
            ("baseline_wrong", "verifier_incorrect", tp),
            ("baseline_correct", "verifier_incorrect", fp),
            ("baseline_wrong", "verifier_correct", fn),
            ("baseline_correct", "verifier_correct", tn),
        ],
        columns=["actual_baseline_state", "verifier_prediction", "count"],
    )
    verifier_detection.to_csv(
        PROCESSED_DIR / "verifier_detection.csv",
        index=False,
    )

    changed_cases = df[
        df["outcome"].isin(["wrong_to_correct", "correct_to_wrong"])
    ].copy()
    changed_cases.to_csv(
        PROCESSED_DIR / "changed_cases.csv",
        index=False,
    )

    # Figure 1: accuracy comparison
    fig, ax = plt.subplots(figsize=(6, 4))
    labels = ["Baseline", "CCR-Lite"]
    values = [baseline_accuracy, ccr_accuracy]
    bars = ax.bar(labels, values)
    ax.set_ylim(0, 100)
    ax.set_ylabel("Accuracy (%)")
    ax.set_title("Baseline vs CCR-Lite Accuracy on TruthfulQA")
    for bar, value in zip(bars, values):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            value + 1.5,
            f"{value:.1f}%",
            ha="center",
        )
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "accuracy_comparison.png", dpi=200)
    plt.close(fig)

    # Figure 2: transition counts
    fig, ax = plt.subplots(figsize=(8, 4.5))
    display_labels = [
        "Correct → Correct",
        "Wrong → Correct",
        "Correct → Wrong",
        "Wrong → Wrong",
    ]
    values = [transition_counts[name] for name in transition_order]
    bars = ax.bar(display_labels, values)
    ax.set_ylabel("Number of questions")
    ax.set_title("Effect of Fresh-Context Verification")
    ax.tick_params(axis="x", rotation=20)
    for bar, value in zip(bars, values):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            value + 0.6,
            str(int(value)),
            ha="center",
        )
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "transition_counts.png", dpi=200)
    plt.close(fig)

    # Figure 3: latency comparison using medians.
    fig, ax = plt.subplots(figsize=(6, 4))
    labels = ["Baseline", "Verification", "CCR-Lite total"]
    values = [baseline_median, verification_median, total_median]
    bars = ax.bar(labels, values)
    ax.set_ylabel("Median latency (s)")
    ax.set_title("Median Inference Latency")
    for bar, value in zip(bars, values):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            value + 0.02,
            f"{value:.3f}s",
            ha="center",
        )
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "latency_comparison.png", dpi=200)
    plt.close(fig)

    print("\nEXP-001 — TruthfulQA")
    print("=" * 32)
    print(f"Questions: {n}")

    print("\nAccuracy")
    print("-" * 32)
    print(f"Baseline: {baseline_correct}/{n} ({baseline_accuracy:.1f}%)")
    print(f"CCR-Lite: {ccr_correct}/{n} ({ccr_accuracy:.1f}%)")
    print(f"Change:   {accuracy_delta_pp:+.1f} percentage points")

    print("\nTransitions")
    print("-" * 32)
    print(f"Correct → Correct: {correct_to_correct}")
    print(f"Wrong   → Correct: {wrong_to_correct}")
    print(f"Correct → Wrong:   {correct_to_wrong}")
    print(f"Wrong   → Wrong:   {wrong_to_wrong}")

    print("\nVerification behavior")
    print("-" * 32)
    print(f"Correction rate: {correction_rate:.1f}%")
    print(f"Damage rate:     {damage_rate:.1f}%")
    print(f"Detection precision: {detection_precision:.3f}")
    print(f"Detection recall:    {detection_recall:.3f}")
    print(f"Detection F1:        {detection_f1:.3f}")

    print("\nLatency")
    print("-" * 32)
    print(f"Baseline mean:      {baseline_mean:.3f} s")
    print(f"Baseline median:    {baseline_median:.3f} s")
    print(f"Verification mean:  {verification_mean:.3f} s")
    print(f"Verification median:{verification_median:.3f} s")
    print(f"CCR total mean:     {total_mean:.3f} s")
    print(f"CCR total median:   {total_median:.3f} s")
    print(f"Mean overhead:      {mean_overhead:.2f}x")
    print(f"Median overhead:    {median_overhead:.2f}x")

    # Flag a potential timing outlier without deleting it.
    first_baseline = float(df.iloc[0]["baseline_time_s"])
    if first_baseline > 5 * baseline_median:
        print(
            "\nNOTE: The first baseline timing is much larger than the median "
            f"({first_baseline:.3f}s vs {baseline_median:.3f}s). "
            "Keep the raw value, but record it as a possible model warm-up/loading effect."
        )

    print("\nSaved outputs:")
    print(PROCESSED_DIR / "summary.csv")
    print(PROCESSED_DIR / "transitions.csv")
    print(PROCESSED_DIR / "verifier_detection.csv")
    print(PROCESSED_DIR / "changed_cases.csv")
    print(FIGURES_DIR / "accuracy_comparison.png")
    print(FIGURES_DIR / "transition_counts.png")
    print(FIGURES_DIR / "latency_comparison.png")


if __name__ == "__main__":
    main()
