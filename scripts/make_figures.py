"""Draw the README's top figure from results/results.json: python scripts/make_figures.py (needs matplotlib)."""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
BLUE, ORANGE, GREY, INK, MUTED = "#257de0", "#f47230", "#c4c4c4", "#191919", "#666666"
MODELS = {"CAPM": "CAPM", "FF3": "FF3", "FF3+Mom": "FF3 + UMD",
          "FF5": "FF5\n(1963 on)", "FF5+Mom": "FF5 + UMD\n(1963 on)"}


def main():
    attribution = json.loads((ROOT / "results" / "results.json").read_text())["attribution"]
    plt.rcParams.update({"font.size": 11, "text.color": INK, "xtick.color": INK, "ytick.color": MUTED})
    fig, ax = plt.subplots(figsize=(8.5, 4.2))
    for i, key in enumerate(MODELS):
        row = attribution[key]
        alpha = row["alpha_ann"] * 100
        ax.bar(i, alpha, width=0.66, color=ORANGE if "Mom" in key else GREY)
        ax.text(i, alpha + 0.2, f"{alpha:.1f}%\nt = {row['alpha_t']:.1f}", ha="center", va="bottom", fontsize=10)
    ax.set_xticks(range(len(MODELS)), list(MODELS.values()))
    ax.set_ylim(0, 13.5)
    ax.set_ylabel("alpha, % a year", color=MUTED)
    ax.set_title("Add the momentum factor (UMD) and the alpha is no longer significant", loc="left",
                 fontsize=12, fontweight="bold")
    ax.spines[["top", "right"]].set_visible(False)
    ax.tick_params(length=0)
    fig.tight_layout()
    fig.savefig(ROOT / "figures" / "alpha_by_model.png", dpi=160, facecolor="white")


if __name__ == "__main__":
    main()
