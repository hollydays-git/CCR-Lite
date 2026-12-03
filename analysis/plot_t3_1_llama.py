"""Generate the transfer check figures from the verified summary."""
import argparse
import json
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt


def figures(folder):
    llama = json.loads((folder / "summary.json").read_text())
    qwen = llama["qwen"]
    models = [("Qwen 2.5", qwen, "#718293"), ("Llama 3.2", llama, "#186760")]
    plt.rcParams.update({"font.size": 11, "axes.spines.top": False, "axes.spines.right": False,
                         "figure.facecolor": "white"})

    fig, ax = plt.subplots(figsize=(7.1, 2.1))
    for index, (_, model, color) in enumerate(models):
        low, high = model["ci"]
        gain = model["net_pp"]
        ax.errorbar(gain, index, xerr=[[gain - low], [high - gain]], fmt="o", capsize=5, lw=2.4, color=color)
    ax.axvline(0, color="#565e62", lw=1)
    ax.axvline(3, color="#997526", lw=1, ls="--")
    ax.set(yticks=[0, 1], yticklabels=[name for name, _, _ in models], ylim=(1.65, -.65),
           xlabel="Final minus baseline accuracy (percentage points)")
    ax.grid(axis="x", alpha=.16)
    fig.tight_layout()
    fig.savefig(folder / "paired_gain.png", dpi=185)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7.1, 2.55))
    qwen_b = [100 * qwen["b_displayed"][layout] for layout in ("O", "S")]
    llama_b = []
    for layout in ("O", "S"):
        counts = llama["layout_counts"].get(layout, {})
        valid = counts.get("A", 0) + counts.get("B", 0)
        llama_b.append(100 * counts.get("B", 0) / valid if valid else np.nan)
    positions = np.arange(2)
    for (name, _, color), offset, rates in zip(models, [-.18, .18], [qwen_b, llama_b], strict=True):
        bars = ax.bar(positions + offset, rates, .34, color=color, label=name)
        ax.bar_label(bars, fmt="%.1f%%", padding=3, fontsize=9,
                     bbox={"facecolor": "white", "edgecolor": "none", "pad": 0.6}, zorder=5)
    ax.axhline(50, lw=1, ls="--", color="#997526")
    ax.set(xticks=positions, xticklabels=["Original layout (O)", "Swapped layout (S)"],
           ylim=(0, 110), ylabel="Displayed B (%)")
    ax.legend(loc="upper center", ncol=2, bbox_to_anchor=(.5, 1.22), frameon=False, fontsize=9)
    ax.grid(axis="y", alpha=.14)
    ax.set_axisbelow(True)
    fig.tight_layout()
    fig.savefig(folder / "displayed_B.png", dpi=185)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    figures(parser.parse_args().folder)
