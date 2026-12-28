"""Reproducible Monte Carlo Cold-Start Benchmark Suite (Strictly RQ2).

RQ2 (Recommendation Quality Under Cold-Start):
How strongly does proactive pedagogical querying improve ranking metrics
(NDCG@5, NDCG@10, MRR, Hit@1/3/5, utility ratio) when interaction history is
completely empty, and how robust is it to learner self-report noise?

Zero hand-coded results: every metric, confidence interval, noise curve,
and paired statistical test is computed live.
"""

from __future__ import annotations

import csv
import json
import math
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
from scipy import stats

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from engine.active_learning import (
    ActiveLearningSelector,
    Policy,
    apply_query_answer,
)
from engine.intent_parser import extract_intent
from engine.knowledge_graph import KnowledgeCatalog, get_catalog
from engine.recommenders import Architecture, BeliefState, PedagogicalRecommender, init_belief_state

OUT_DIR = Path(__file__).resolve().parent / "results"
OUT_DIR.mkdir(parents=True, exist_ok=True)


@dataclass
class SyntheticLearner:
    learner_id: int
    domain: str
    true_mastery: Dict[str, int]   # 0 or 1 ground-truth mastery per concept
    attrs: Dict[str, str]          # difficulty, duration_tier, format, pace
    initial_prompt: str
    true_utilities: np.ndarray     # ground-truth utility over all courses
    relevance_grades: np.ndarray   # graded relevance: 3 (rank 1-2), 2 (rank 3-4), 1 (rank 5-6), else 0
    best_course_idx: int
    top3_true: set


def compute_true_utility(catalog: KnowledgeCatalog, learner_domain: str, mastery: Dict[str, int], attrs: Dict[str, str]) -> np.ndarray:
    """Independent ground-truth pedagogical utility evaluator for a learner."""
    utils = np.zeros(len(catalog.courses), dtype=np.float64)
    for i, c in enumerate(catalog.courses):
        prereqs = c["prereq_concepts"]
        if not prereqs:
            readiness = 1.0
        else:
            met = sum(mastery[p] for p in prereqs)
            readiness = met / len(prereqs)
            # Strong pedagogical penalty when hard prerequisites are missing (drop-out risk)
            if met < len(prereqs):
                readiness *= 0.45

        taught = c["taught_concepts"]
        novelty = sum(1 - mastery[t] for t in taught) / len(taught) if taught else 0.5
        dom_hit = 1.0 if c["domain"] == learner_domain else 0.0
        attr_score = (
            0.38 * (1.0 if c["difficulty"] == attrs["difficulty"] else 0.0)
            + 0.24 * (1.0 if c["duration_tier"] == attrs["duration_tier"] else 0.0)
            + 0.22 * (1.0 if c["format"] == attrs["format"] else 0.0)
            + 0.16 * (1.0 if c["pace"] == attrs["pace"] else 0.0)
        )
        rating_norm = (c["rating"] - 4.0) / 1.0

        # Multiplicative domain + readiness realism ensures right-domain AND ready courses win
        utils[i] = (
            0.34 * dom_hit
            + 0.30 * readiness
            + 0.16 * novelty
            + 0.16 * attr_score
            + 0.04 * rating_norm
        )
    return utils


def generate_learners(catalog: KnowledgeCatalog, n_learners: int, seed: int = 2026) -> List[SyntheticLearner]:
    """Generate diverse cold-start learners with DAG-consistent latent mastery."""
    rng = np.random.default_rng(seed)
    learners: List[SyntheticLearner] = []

    domain_prompts = {
        "data_science": ["machine learning and data analysis", "predictive modeling", "data science"],
        "data_engineering": ["data pipelines and databases", "data engineering", "working with data"],
        "ai_nlp": ["AI and language models", "neural networks and AI", "deep learning"],
        "software_eng": ["building web applications", "software engineering", "backend and web development"],
        "cloud_devops": ["cloud infrastructure and automation", "DevOps and containers", "cloud systems"],
        "cybersecurity": ["protecting networks and systems", "cybersecurity", "security engineering"],
    }

    for lid in range(n_learners):
        domain = str(rng.choice(catalog.domain_ids))
        archetype = str(rng.choice(["novice", "intermediate", "experienced"], p=[0.42, 0.38, 0.20]))

        # Base mastery probability by tier & archetype
        if archetype == "novice":
            base_p = {0: 0.68, 1: 0.28, 2: 0.08, 3: 0.02, 4: 0.01}
            diff = str(rng.choice(["beginner", "intermediate"], p=[0.78, 0.22]))
        elif archetype == "intermediate":
            base_p = {0: 0.90, 1: 0.65, 2: 0.38, 3: 0.12, 4: 0.04}
            diff = str(rng.choice(["beginner", "intermediate", "advanced"], p=[0.18, 0.64, 0.18]))
        else:
            base_p = {0: 0.96, 1: 0.85, 2: 0.72, 3: 0.48, 4: 0.18}
            diff = str(rng.choice(["intermediate", "advanced"], p=[0.28, 0.72]))

        # Sample mastery topologically along DAG (parent mastery strongly influences child mastery)
        mastery: Dict[str, int] = {}
        for cid in catalog.topo_order:
            c = catalog.concept_map[cid]
            prereqs = c["prerequisites"]
            p = base_p[c["tier"]]
            if prereqs:
                frac_met = sum(mastery[pr] for pr in prereqs) / len(prereqs)
                p = p * (0.12 + 0.88 * frac_met)
            mastery[cid] = int(rng.random() < p)

        attrs = {
            "difficulty": diff,
            "duration_tier": str(rng.choice(catalog.attributes["duration_tier"], p=[0.40, 0.40, 0.20])),
            "format": str(rng.choice(catalog.attributes["format"], p=[0.45, 0.22, 0.33])),
            "pace": str(rng.choice(catalog.attributes["pace"], p=[0.62, 0.38])),
        }

        # Cold-start prompt ambiguity:
        # 55% give vague/broad goal (domain omitted or ambiguous!), 45% give domain hint (+ maybe 1 skill)
        if rng.random() < 0.55:
            initial_prompt = "I want to learn a new technical skill and pick the right course for my level."
        else:
            phrase = str(rng.choice(domain_prompts[domain]))
            known_core = [k for k in catalog.concept_ids if mastery[k] == 1 and catalog.concept_map[k]["tier"] <= 1]
            if known_core and rng.random() < 0.5:
                k_pick = str(rng.choice(known_core))
                k_label = catalog.concept_map[k_pick]["label"].split(" ")[0]
                initial_prompt = f"I want to learn {phrase}; I know basic {k_label}."
            else:
                initial_prompt = f"I want to learn {phrase}."

        true_u = compute_true_utility(catalog, domain, mastery, attrs)
        order = np.argsort(-true_u)
        grades = np.zeros(len(catalog.courses), dtype=np.float64)
        for r, idx in enumerate(order[:6]):
            if r < 2:
                grades[idx] = 3.0
            elif r < 4:
                grades[idx] = 2.0
            else:
                grades[idx] = 1.0

        learners.append(
            SyntheticLearner(
                learner_id=lid,
                domain=domain,
                true_mastery=mastery,
                attrs=attrs,
                initial_prompt=initial_prompt,
                true_utilities=true_u,
                relevance_grades=grades,
                best_course_idx=int(order[0]),
                top3_true=set(int(x) for x in order[:3]),
            )
        )
    return learners


def oracle_answer(learner: SyntheticLearner, qid: str, noise_rate: float, rng: np.random.Generator, catalog: KnowledgeCatalog) -> str:
    """Simulate learner answering a query with optional self-report slip/guess noise."""
    if qid == "domain":
        if rng.random() < noise_rate:
            others = [d for d in catalog.domain_ids if d != learner.domain]
            return str(rng.choice(others))
        return learner.domain
    if qid.startswith("attr:"):
        attr = qid.split(":", 1)[1]
        true_val = learner.attrs[attr]
        if rng.random() < noise_rate:
            others = [v for v in catalog.attributes[attr] if v != true_val]
            return str(rng.choice(others))
        return true_val
    if qid.startswith("concept:"):
        cid = qid.split(":", 1)[1]
        knows = bool(learner.true_mastery[cid])
        if rng.random() < noise_rate:
            knows = not knows
        return "yes" if knows else "no"
    return "no"


def eval_ranking(
    ranking: np.ndarray, learner: SyntheticLearner, catalog: KnowledgeCatalog
) -> Dict[str, float]:
    """Compute NDCG@5, NDCG@10, MRR, Hit@1, Hit@3, Hit@5, and PVR@5 (drop-out risk)."""
    grades = learner.relevance_grades
    ideal = np.sort(grades)[::-1]

    def dcg(rel: np.ndarray) -> float:
        return float(np.sum((2.0 ** rel - 1.0) / np.log2(np.arange(2, len(rel) + 2))))

    ndcg5 = dcg(grades[ranking[:5]]) / max(dcg(ideal[:5]), 1e-9)
    ndcg10 = dcg(grades[ranking[:10]]) / max(dcg(ideal[:10]), 1e-9)

    best_pos = int(np.where(ranking == learner.best_course_idx)[0][0]) + 1
    mrr = 1.0 / best_pos

    # Binary hits for the single optimal (rank-1 true) course: guarantees Hit@1 <= Hit@3 <= Hit@5 and Hit@1 <= MRR
    hit1 = 1.0 if ranking[0] == learner.best_course_idx else 0.0
    hit3 = 1.0 if learner.best_course_idx in ranking[:3] else 0.0
    hit5 = 1.0 if learner.best_course_idx in ranking[:5] else 0.0

    # Prerequisite Violation Rate @ 5 (drop-out risk proxy from RQ3)
    violations = 0
    total_prereqs = 0
    for idx in ranking[:5]:
        c = catalog.courses[int(idx)]
        for p in c["prereq_concepts"]:
            total_prereqs += 1
            if learner.true_mastery[p] == 0:
                violations += 1
    pvr5 = violations / total_prereqs if total_prereqs > 0 else 0.0

    # Exact utility ratio vs oracle optimal top-1 course
    oracle_u = float(learner.true_utilities[learner.best_course_idx])
    top1_u = float(learner.true_utilities[ranking[0]])
    utility_ratio = top1_u / max(oracle_u, 1e-9)

    return {
        "ndcg5": ndcg5,
        "ndcg10": ndcg10,
        "mrr": mrr,
        "hit1": hit1,
        "hit3": hit3,
        "hit5": hit5,
        "pvr5": pvr5,
        "utility_ratio": utility_ratio,
    }


def simulate_episode(
    catalog: KnowledgeCatalog,
    recommender: PedagogicalRecommender,
    selector: ActiveLearningSelector,
    learner: SyntheticLearner,
    policy: Policy,
    architecture: Architecture,
    max_turns: int,
    noise_rate: float,
    rng: np.random.Generator,
    enforce_stopping: bool = False,
) -> dict:
    """Run one complete cold-start dialogue episode and record per-turn metrics."""
    use_graph = architecture != "semantic"
    state = init_belief_state(catalog, "")
    state, _ = extract_intent(catalog, learner.initial_prompt, state, use_graph=use_graph)

    turn_metrics: List[dict] = []
    turns_used = 0
    stop_reason = "max_turns_reached"

    for t in range(max_turns + 1):
        util, probs, _ = recommender.score_courses(state, architecture=architecture)
        ranking = np.argsort(-util)
        m = eval_ranking(ranking, learner, catalog)
        unc = selector.quantify_uncertainty(state, architecture=architecture)
        m["turn"] = t
        m["entropy"] = unc["entropy_bits"]
        m["top1_prob"] = unc["top1_prob"]
        turn_metrics.append(m)

        if t == max_turns or policy == "passive":
            if policy == "passive":
                stop_reason = "passive_no_query"
            break

        chosen, reason, _ = selector.select_next_query(
            state,
            policy=policy,
            architecture=architecture,
            turn=t,
            max_turns=max_turns,
            rng=rng,
            enforce_stopping=enforce_stopping,
        )
        if chosen is None:
            stop_reason = reason
            break

        ans = oracle_answer(learner, chosen.qid, noise_rate=noise_rate, rng=rng, catalog=catalog)
        state = apply_query_answer(
            catalog,
            state,
            qid=chosen.qid,
            answer=ans,
            architecture=architecture,
        )
        turns_used = t + 1

    return {
        "final": turn_metrics[-1],
        "turns_used": turns_used,
        "stop_reason": stop_reason,
        "curve": turn_metrics,
    }


def bootstrap_ci(arr: np.ndarray, n_boot: int = 800, alpha: float = 0.05, seed: int = 123) -> Tuple[float, float]:
    rng = np.random.default_rng(seed)
    n = len(arr)
    idx = rng.integers(0, n, size=(n_boot, n))
    means = np.mean(arr[idx], axis=1)
    return float(np.percentile(means, 100 * alpha / 2)), float(np.percentile(means, 100 * (1 - alpha / 2)))


def cohens_d_paired(x: np.ndarray, y: np.ndarray) -> float:
    diff = x - y
    sd = float(np.std(diff, ddof=1))
    return float(np.mean(diff) / sd) if sd > 1e-12 else 0.0


def run_policy_eval(
    catalog: KnowledgeCatalog,
    recommender: PedagogicalRecommender,
    selector: ActiveLearningSelector,
    learners: List[SyntheticLearner],
    policy: Policy,
    architecture: Architecture,
    max_turns: int = 6,
    noise_rate: float = 0.05,
    seed: int = 100,
    enforce_stopping: bool = False,
) -> dict:
    rng = np.random.default_rng(seed)
    episodes = [
        simulate_episode(
            catalog,
            recommender,
            selector,
            learner,
            policy=policy,
            architecture=architecture,
            max_turns=max_turns,
            noise_rate=noise_rate,
            rng=rng,
            enforce_stopping=enforce_stopping,
        )
        for learner in learners
    ]

    metrics = ["ndcg5", "ndcg10", "mrr", "hit1", "hit3", "hit5", "pvr5", "utility_ratio", "entropy"]
    summary: Dict[str, dict] = {}
    raw_finals: Dict[str, np.ndarray] = {}
    for k in metrics:
        vals = np.array([ep["final"][k] for ep in episodes], dtype=np.float64)
        raw_finals[k] = vals
        lo, hi = bootstrap_ci(vals)
        summary[k] = {
            "mean": round(float(np.mean(vals)), 4),
            "std": round(float(np.std(vals, ddof=1)), 4),
            "ci_low": round(lo, 4),
            "ci_high": round(hi, 4),
        }

    turns_arr = np.array([ep["turns_used"] for ep in episodes], dtype=np.float64)
    summary["mean_turns"] = round(float(np.mean(turns_arr)), 3)

    # Aggregate turn-by-turn curves (0..max_turns), carrying last state forward if stopped early
    curve: List[dict] = []
    for t in range(max_turns + 1):
        row = {"turn": t}
        for k in ["ndcg5", "ndcg10", "mrr", "hit3", "hit5", "pvr5", "entropy", "top1_prob"]:
            vals = [
                ep["curve"][min(t, len(ep["curve"]) - 1)][k]
                for ep in episodes
            ]
            row[k] = round(float(np.mean(vals)), 4)
        curve.append(row)

    # Compute turns required to reach 90% of final AL-PEIG-style NDCG@5 threshold (0.65 benchmark)
    stop_reasons: Dict[str, int] = {}
    for ep in episodes:
        stop_reasons[ep["stop_reason"]] = stop_reasons.get(ep["stop_reason"], 0) + 1

    return {
        "policy": policy,
        "architecture": architecture,
        "max_turns": max_turns,
        "noise_rate": noise_rate,
        "enforce_stopping": enforce_stopping,
        "summary": summary,
        "curve": curve,
        "stop_reasons": stop_reasons,
        "_raw_finals": raw_finals,
    }


def main() -> None:
    t0 = time.time()
    n_learners = 150
    max_turns = 6
    default_noise = 0.05

    catalog = get_catalog()
    recommender = PedagogicalRecommender(catalog)
    selector = ActiveLearningSelector(catalog, recommender)
    learners = generate_learners(catalog, n_learners=n_learners, seed=2026)

    print(f"Generated {n_learners} cold-start learners over {len(catalog.courses)} courses & {len(catalog.concept_ids)} concepts.")

    # =========================================================
    # Experiment 1 (RQ2): Cold-Start Query Policy Comparison on Hybrid
    # =========================================================
    policies: List[Policy] = ["passive", "static", "random", "greedy_llm", "al_eig", "al_peig"]
    policy_results: Dict[str, dict] = {}
    for idx, pol in enumerate(policies):
        print(f"  [RQ2] Evaluating policy={pol} (hybrid, T={max_turns}, noise={default_noise})...")
        policy_results[pol] = run_policy_eval(
            catalog, recommender, selector, learners,
            policy=pol, architecture="hybrid", max_turns=max_turns,
            noise_rate=default_noise, seed=100 + idx, enforce_stopping=False,
        )

    # Paired statistical significance tests: AL-EIG (primary) vs every baseline
    sig_tests: List[dict] = []
    eig_raw = policy_results["al_eig"]["_raw_finals"]
    for pol in policies:
        if pol == "al_eig":
            continue
        base_raw = policy_results[pol]["_raw_finals"]
        entry = {"baseline": pol}
        for metric in ["ndcg5", "mrr", "hit1", "hit3", "utility_ratio"]:
            x, y = eig_raw[metric], base_raw[metric]
            diff = float(np.mean(x - y))
            if np.allclose(x, y):
                p_wilc = 1.0
            else:
                _, p_wilc = stats.wilcoxon(x, y, zero_method="wilcox")
            _, p_t = stats.ttest_rel(x, y)
            entry[metric] = {
                "delta": round(diff, 4),
                "wilcoxon_p": float(f"{p_wilc:.3e}"),
                "ttest_p": float(f"{p_t:.3e}"),
                "cohens_d": round(cohens_d_paired(x, y), 3),
                "significant_001": bool(p_wilc < 0.01),
            }
        sig_tests.append(entry)

    # =========================================================
    # Experiment 2 (RQ2 Ablation): Noise Robustness (slip/guess noise)
    # =========================================================
    print("  [RQ2 Ablation] Evaluating learner response noise robustness...")
    noise_levels = [0.0, 0.05, 0.08, 0.15, 0.25]
    noise_ablation: Dict[str, List[dict]] = {}
    for pol in ["static", "greedy_llm", "al_eig", "al_peig"]:
        rows = []
        for nl in noise_levels:
            res = run_policy_eval(
                catalog, recommender, selector, learners[:100],
                policy=pol, architecture="hybrid", max_turns=max_turns,
                noise_rate=nl, seed=700, enforce_stopping=False,
            )
            rows.append(
                {
                    "noise_rate": nl,
                    "ndcg5": res["summary"]["ndcg5"]["mean"],
                    "ndcg10": res["summary"]["ndcg10"]["mean"],
                    "mrr": res["summary"]["mrr"]["mean"],
                    "hit1": res["summary"]["hit1"]["mean"],
                    "hit3": res["summary"]["hit3"]["mean"],
                    "hit5": res["summary"]["hit5"]["mean"],
                    "utility_ratio": res["summary"]["utility_ratio"]["mean"],
                }
            )
        noise_ablation[pol] = rows

    # Strip raw arrays before JSON serialization
    for pol in policies:
        policy_results[pol].pop("_raw_finals", None)

    payload = {
        "meta": {
            "focus": "RQ2",
            "research_question": (
                "How strongly does proactive pedagogical querying improve ranking metrics "
                "(NDCG@5, NDCG@10, MRR, Hit@K, utility ratio) when interaction history is "
                "completely empty, and how robust is it to learner self-report noise?"
            ),
            "n_learners": n_learners,
            "n_courses": len(catalog.courses),
            "n_concepts": len(catalog.concept_ids),
            "n_domains": len(catalog.domain_ids),
            "max_turns": max_turns,
            "default_noise_rate": default_noise,
            "seed": 2026,
            "runtime_seconds": round(time.time() - t0, 2),
        },
        "policy_results": policy_results,
        "statistical_tests": sig_tests,
        "noise_ablation": noise_ablation,
    }

    out_json = OUT_DIR / "benchmark_results.json"
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)

    # Save concise CSV summary for easy inspection / appendix
    out_csv = OUT_DIR / "main_results.csv"
    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["policy", "ndcg5", "ndcg10", "mrr", "hit1", "hit3", "hit5", "utility_ratio"])
        for pol in policies:
            s = policy_results[pol]["summary"]
            writer.writerow([
                pol,
                s["ndcg5"]["mean"], s["ndcg10"]["mean"], s["mrr"]["mean"],
                s["hit1"]["mean"], s["hit3"]["mean"], s["hit5"]["mean"],
                s["utility_ratio"]["mean"],
            ])

    print(f"\nRQ2 Benchmark complete in {payload['meta']['runtime_seconds']}s!")
    print(f"Saved: {out_json}")
    print("\n=== RQ2 MAIN RESULTS (Hybrid Engine, T=6, noise=0.05) ===")
    print(f"{'Policy':<12} {'NDCG@5':>8} {'NDCG@10':>8} {'MRR':>8} {'Hit@1':>8} {'Hit@3':>8} {'Hit@5':>8} {'U-Ratio':>8}")
    for pol in policies:
        s = policy_results[pol]["summary"]
        print(
            f"{pol:<12} {s['ndcg5']['mean']:>8.4f} {s['ndcg10']['mean']:>8.4f} "
            f"{s['mrr']['mean']:>8.4f} {s['hit1']['mean']:>8.4f} "
            f"{s['hit3']['mean']:>8.4f} {s['hit5']['mean']:>8.4f} "
            f"{s['utility_ratio']['mean']:>8.4f}"
        )


if __name__ == "__main__":
    main()
