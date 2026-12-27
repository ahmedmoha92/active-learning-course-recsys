import json
from pathlib import Path
import numpy as np
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

d = json.load(open(ROOT / "experiments" / "results" / "benchmark_results.json"))
pr = d["policy_results"]

print("=== MAIN TABLE (HYBRID, T=6, noise=0.05, N=150) ===")
for p in ["passive", "random", "static", "greedy_llm", "al_eig", "al_peig"]:
    s = pr[p]["summary"]
    lo, hi = s["ndcg5"]["ci_low"], s["ndcg5"]["ci_high"]
    print(
        f"{p:<11} NDCG@5={s['ndcg5']['mean']:.4f} [{lo:.4f},{hi:.4f}] "
        f"NDCG@10={s['ndcg10']['mean']:.4f} MRR={s['mrr']['mean']:.4f} "
        f"H@1={s['hit1']['mean']:.3f} H@3={s['hit3']['mean']:.3f} H@5={s['hit5']['mean']:.3f} "
        f"PVR@5={100*s['pvr5']['mean']:.1f}% U={s['utility_ratio']['mean']:.3f} H={s['entropy']['mean']:.3f}"
    )

print("\n=== TURN-BY-TURN AL-EIG vs STATIC vs GREEDY_LLM ===")
for t in range(7):
    a = pr["al_eig"]["curve"][t]
    st = pr["static"]["curve"][t]
    g = pr["greedy_llm"]["curve"][t]
    print(
        f"t={t} | AL-EIG NDCG5={a['ndcg5']:.4f} H={a['entropy']:.3f} | "
        f"Static NDCG5={st['ndcg5']:.4f} H={st['entropy']:.3f} | "
        f"Greedy NDCG5={g['ndcg5']:.4f} H={g['entropy']:.3f}"
    )

print("\n=== DYNAMIC STOPPING (T_max=8) ===")
for k, v in d["dynamic_stopping"].items():
    s = v["summary"]
    print(
        f"{k:<11} mean_turns={s['mean_turns']:.2f} NDCG@5={s['ndcg5']['mean']:.4f} "
        f"MRR={s['mrr']['mean']:.4f} PVR@5={100*s['pvr5']['mean']:.1f}% "
        f"reasons={v['stop_reasons']}"
    )

print("\n=== ARCH MATRIX (N=150, T=6, noise=0.05) ===")
for arch in ["semantic", "graph", "hybrid"]:
    for pol in ["passive", "static", "greedy_llm", "al_eig", "al_peig"]:
        s = d["architecture_matrix"][arch][pol]["summary"]
        print(
            f"{arch:<9} {pol:<11} NDCG@5={s['ndcg5']['mean']:.4f} "
            f"MRR={s['mrr']['mean']:.4f} H@3={s['hit3']['mean']:.3f} "
            f"PVR@5={100*s['pvr5']['mean']:.1f}%"
        )

print("\n=== LAMBDA SWEEP (N=100, T=6, noise=0.05) ===")
for row in json.load(open(ROOT / "experiments" / "results" / "lambda_sweep.json")):
    print(row)
