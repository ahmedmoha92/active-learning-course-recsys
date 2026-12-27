"""Generate publication-grade PDF and PNG figures strictly for RQ2 from benchmark_results.json."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

RESULTS_PATH = Path(__file__).resolve().parent / "results" / "benchmark_results.json"
OUT_DIRS = [
    Path(__file__).resolve().parent / "results" / "figures",
    Path(__file__).resolve().parent.parent.parent / "article" / "figures",
]
for d in OUT_DIRS:
    d.mkdir(parents=True, exist_ok=True)

STYLE = {
    "passive":    {"label": "Passive (0 turns)",         "color": "#64748b", "ls": ":",  "marker": "s"},
    "random":     {"label": "Random Querying",           "color": "#94a3b8", "ls": "--", "marker": "v"},
    "static":     {"label": "Static Onboarding",         "color": "#d97706", "ls": "-.", "marker": "^"},
    "greedy_llm": {"label": "Greedy LLM Heuristic",      "color": "#dc2626", "ls": "--", "marker": "D"},
    "al_eig":     {"label": "AL-EIG (Ours, $\\lambda=0$)", "color": "#2563eb", "ls": "-",  "marker": "o"},
    "al_peig":    {"label": "AL-PEIG ($\\lambda=0.32$)",  "color": "#059669", "ls": "-",  "marker": "P"},
}

plt.rcParams.update({
    "font.family": "serif",
    "font.size": 10,
    "axes.titlesize": 11,
    "axes.titleweight": "bold",
    "axes.labelsize": 10,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.alpha": 0.25,
    "grid.linestyle": "--",
    "legend.frameon": True,
    "legend.facecolor": "white",
    "legend.framealpha": 0.92,
    "legend.edgecolor": "#e2e8f0",
    "savefig.bbox": "tight",
    "savefig.dpi": 240,
})


def save_fig(fig: plt.Figure, name: str) -> None:
    for d in OUT_DIRS:
        fig.savefig(d / f"{name}.pdf")
        fig.savefig(d / f"{name}.png")
    plt.close(fig)


def main() -> None:
    with open(RESULTS_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)

    pr = data["policy_results"]
    policies = ["passive", "random", "static", "greedy_llm", "al_eig", "al_peig"]

    # 1. Final Cold-Start Ranking Quality Bar Chart with 95% Bootstrap CIs (RQ2)
    fig, ax = plt.subplots(figsize=(9.6, 3.9))
    metrics = [
        ("ndcg5", "NDCG@5"),
        ("ndcg10", "NDCG@10"),
        ("mrr", "MRR"),
        ("hit1", "Hit@1"),
        ("hit3", "Hit@3"),
        ("utility_ratio", "Utility Ratio"),
    ]
    x = np.arange(len(metrics))
    w = 0.13
    for i, pol in enumerate(policies):
        means = [pr[pol]["summary"][m]["mean"] for m, _ in metrics]
        err_lo = [pr[pol]["summary"][m]["mean"] - pr[pol]["summary"][m]["ci_low"] for m, _ in metrics]
        err_hi = [pr[pol]["summary"][m]["ci_high"] - pr[pol]["summary"][m]["mean"] for m, _ in metrics]
        offset = (i - (len(policies) - 1) / 2) * w
        ax.bar(
            x + offset, means, width=w, label=STYLE[pol]["label"],
            color=STYLE[pol]["color"], alpha=0.92, yerr=[err_lo, err_hi],
            capsize=2, error_kw={"lw": 0.9},
        )

    ax.set_xticks(x)
    ax.set_xticklabels([lbl for _, lbl in metrics])
    ax.set_ylabel("Score (with 95% Bootstrap CI)")
    ax.set_ylim(0, 1.06)
    ax.set_title("RQ2: Cold-Start Recommendation Quality by Query Policy (Hybrid Engine, $T=6$)", pad=12)
    handles, labels = ax.get_legend_handles_labels()
    fig.legend(handles, labels, ncol=3, loc="upper center", bbox_to_anchor=(0.5, 1.02), fontsize=8.5)
    plt.tight_layout(rect=[0, 0, 1, 0.87])
    save_fig(fig, "fig1_rq2_final_metrics")

    # 2. RQ2 Ranking Quality Growth Across Turns (NDCG@5 & MRR)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.2, 3.8))
    for pol in policies:
        curve = pr[pol]["curve"]
        turns = [r["turn"] for r in curve]
        ndcg = [r["ndcg5"] for r in curve]
        mrr = [r["mrr"] for r in curve]
        st = STYLE[pol]
        lw = 2.4 if pol in ("al_eig", "al_peig") else 1.7
        ax1.plot(turns, ndcg, label=st["label"], color=st["color"], linestyle=st["ls"], marker=st["marker"], lw=lw, ms=5.2)
        ax2.plot(turns, mrr, label=st["label"], color=st["color"], linestyle=st["ls"], marker=st["marker"], lw=lw, ms=5.2)

    ax1.set_title("(a) Cold-Start NDCG@5 vs. Query Budget")
    ax1.set_xlabel("Conversational Turn $t$")
    ax1.set_ylabel("Mean NDCG@5")
    ax1.set_xticks(range(0, 7))
    ax1.set_ylim(0.20, 0.90)

    ax2.set_title("(b) Mean Reciprocal Rank (MRR) vs. Query Budget")
    ax2.set_xlabel("Conversational Turn $t$")
    ax2.set_ylabel("Mean MRR")
    ax2.set_xticks(range(0, 7))
    ax2.set_ylim(0.20, 0.76)

    handles, labels = ax1.get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 1.08), ncol=3, fontsize=8.8)
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    save_fig(fig, "fig2_rq2_ranking_curves")

    # 3. RQ2 Self-Report Noise Robustness (NDCG@5 & MRR)
    na = data["noise_ablation"]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.0, 3.7))
    for pol in ["static", "greedy_llm", "al_eig", "al_peig"]:
        rows = na[pol]
        xs = [100 * r["noise_rate"] for r in rows]
        ndcgs = [r["ndcg5"] for r in rows]
        mrrs = [r["mrr"] for r in rows]
        st = STYLE[pol]
        ax1.plot(xs, ndcgs, label=st["label"], color=st["color"], linestyle=st["ls"], marker=st["marker"], lw=2.1, ms=5.5)
        ax2.plot(xs, mrrs, label=st["label"], color=st["color"], linestyle=st["ls"], marker=st["marker"], lw=2.1, ms=5.5)

    ax1.set_title("(a) NDCG@5 Under Self-Report Noise")
    ax1.set_xlabel("Learner Slip / Guess Noise (%)")
    ax1.set_ylabel("Final NDCG@5 ($T=6$)")
    ax1.set_ylim(0.50, 0.88)

    ax2.set_title("(b) MRR Under Self-Report Noise")
    ax2.set_xlabel("Learner Slip / Guess Noise (%)")
    ax2.set_ylabel("Final MRR ($T=6$)")
    ax2.set_ylim(0.40, 0.75)

    handles, labels = ax1.get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 1.08), ncol=4, fontsize=8.8)
    plt.tight_layout(rect=[0, 0, 1, 0.93])
    save_fig(fig, "fig3_rq2_noise_robustness")

    print("Generated all RQ2 publication figures (PDF + PNG) in:", OUT_DIRS[1])


if __name__ == "__main__":
    main()
