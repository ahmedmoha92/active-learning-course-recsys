"""Uncertainty quantification and Active Learning query selection policies (RQ1, RQ2, RQ3)."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, List, Literal, Tuple

import numpy as np

from .knowledge_graph import KnowledgeCatalog
from .recommenders import Architecture, BeliefState, PedagogicalRecommender

Policy = Literal["passive", "static", "random", "greedy_llm", "al_eig", "al_peig"]


@dataclass
class CandidateQuery:
    """Represents a single missing attribute, domain, or prerequisite concept query."""

    qid: str               # e.g., "domain", "attr:difficulty", "concept:sql"
    kind: Literal["domain", "attribute", "concept"]
    target: str            # e.g., "domain", "difficulty", "sql"
    options: List[str]     # possible discrete responses
    eig: float = 0.0
    risk_bonus: float = 0.0
    score: float = 0.0
    expected_entropy: float = 0.0


def shannon_entropy(probs: np.ndarray) -> float:
    """Shannon entropy H(P) in bits."""
    p = probs[probs > 1e-12]
    return float(-np.sum(p * np.log2(p)))


def effective_pool_size(probs: np.ndarray) -> float:
    """Perplexity 2^H(P): effective number of uncertain candidate courses."""
    return float(2.0 ** shannon_entropy(probs))


def apply_query_answer(
    catalog: KnowledgeCatalog,
    state: BeliefState,
    qid: str,
    answer: str,
    architecture: Architecture = "hybrid",
    confidence: float = 0.92,
) -> BeliefState:
    """Apply a learner's answer to a query and return an updated BeliefState copy."""
    nxt = state.copy()
    nxt.asked_queries.add(qid)
    use_graph = architecture != "semantic"

    if qid == "domain":
        if answer in catalog.domain_ids:
            nxt.confirmed_domain = answer
            n = len(catalog.domain_ids)
            rem = (1.0 - confidence) / max(n - 1, 1)
            nxt.domain_probs = {
                d: (confidence if d == answer else rem) for d in catalog.domain_ids
            }
            dom_label = catalog.domain_map[answer]["label"]
            nxt.query_text = f"{nxt.query_text} {dom_label}".strip()
        elif answer == "unsure":
            # Softly flatten nothing; keep current belief
            pass

    elif qid.startswith("attr:"):
        attr = qid.split(":", 1)[1]
        vals = catalog.attributes[attr]
        if answer in vals:
            nxt.confirmed_attrs[attr] = answer
            rem = (1.0 - confidence) / max(len(vals) - 1, 1)
            nxt.attr_probs[attr] = {
                v: (confidence if v == answer else rem) for v in vals
            }
            nxt.query_text = f"{nxt.query_text} {answer.replace('_', ' ')}".strip()

    elif qid.startswith("concept:"):
        cid = qid.split(":", 1)[1]
        is_yes = answer in ("yes", "familiar", "known", "true", "1")
        is_no = answer in ("no", "none", "unknown", "false", "0")
        is_partial = answer in ("basic", "partial", "somewhat")

        if is_yes:
            nxt.confirmed_known.add(cid)
            nxt.mastery = catalog.propagate_mastery(
                nxt.mastery, cid, knows=True, confidence=confidence, use_graph=use_graph
            )
            nxt.query_text = f"{nxt.query_text} {catalog.concept_map[cid]['label']}".strip()
        elif is_partial:
            nxt.confirmed_known.add(cid)
            nxt.mastery = catalog.propagate_mastery(
                nxt.mastery, cid, knows=True, confidence=0.68, use_graph=use_graph
            )
            nxt.query_text = f"{nxt.query_text} basic {catalog.concept_map[cid]['label']}".strip()
        elif is_no:
            nxt.confirmed_unknown.add(cid)
            nxt.mastery = catalog.propagate_mastery(
                nxt.mastery, cid, knows=False, confidence=confidence, use_graph=use_graph
            )

    return nxt


class ActiveLearningSelector:
    """Computes uncertainty metrics and selects optimal next pedagogical query."""

    STATIC_ORDER = [
        "domain",
        "attr:difficulty",
        "attr:duration_tier",
        "attr:format",
        "attr:pace",
        "concept:python",
        "concept:sql",
        "concept:math_basics",
        "concept:linux_cli",
        "concept:javascript",
        "concept:probability_stats",
        "concept:linear_algebra",
        "concept:ml_fundamentals",
    ]

    def __init__(
        self,
        catalog: KnowledgeCatalog,
        recommender: PedagogicalRecommender,
        risk_lambda: float = 0.32,
        entropy_threshold: float = 0.56,
        top1_threshold: float = 0.32,
        min_eig_threshold: float = 0.025,
    ) -> None:
        self.catalog = catalog
        self.recommender = recommender
        self.risk_lambda = risk_lambda
        self.entropy_threshold = entropy_threshold
        self.top1_threshold = top1_threshold
        self.min_eig_threshold = min_eig_threshold
        self.max_entropy = math.log2(len(catalog.courses))

    def quantify_uncertainty(
        self, state: BeliefState, architecture: Architecture = "hybrid", temperature: float = 0.14
    ) -> dict:
        _, probs, _ = self.recommender.score_courses(state, architecture, temperature)
        h = shannon_entropy(probs)
        top_sorted = np.sort(probs)[::-1]
        return {
            "entropy_bits": round(h, 4),
            "max_entropy_bits": round(self.max_entropy, 4),
            "normalized_entropy": round(h / self.max_entropy, 4),
            "effective_pool": round(2.0 ** h, 2),
            "top1_prob": round(float(top_sorted[0]), 4),
            "top3_mass": round(float(np.sum(top_sorted[:3])), 4),
            "top5_mass": round(float(np.sum(top_sorted[:5])), 4),
            "variance": round(float(np.var(probs)), 6),
        }

    def candidate_queries(self, state: BeliefState, probs: np.ndarray) -> List[CandidateQuery]:
        """Build the pool of currently unasked high-relevance candidate queries."""
        cands: List[CandidateQuery] = []

        # 1. Target domain query (if not yet confirmed with high confidence)
        if "domain" not in state.asked_queries and max(state.domain_probs.values()) < 0.75:
            cands.append(
                CandidateQuery(
                    qid="domain",
                    kind="domain",
                    target="domain",
                    options=list(self.catalog.domain_ids),
                )
            )

        # 2. Multi-criteria attribute queries
        for attr, vals in self.catalog.attributes.items():
            qid = f"attr:{attr}"
            if qid not in state.asked_queries and max(state.attr_probs[attr].values()) < 0.75:
                cands.append(
                    CandidateQuery(qid=qid, kind="attribute", target=attr, options=list(vals))
                )

        # 3. Prerequisite concept queries — consider concepts that appear in prerequisites or
        #    taught sets of top candidate courses (to stay fast & pedagogically relevant)
        relevant_concepts: Dict[str, float] = {}
        top_idx = np.argsort(-probs)[:20]
        for idx in top_idx:
            p_c = float(probs[idx])
            course = self.catalog.courses[int(idx)]
            for k in course["prereq_concepts"]:
                relevant_concepts[k] = relevant_concepts.get(k, 0.0) + p_c
            for k in course["taught_concepts"]:
                relevant_concepts[k] = relevant_concepts.get(k, 0.0) + 0.35 * p_c

        # Always allow probing core root/tier-1 concepts when uncertainty is broad
        for k in ["python", "sql", "math_basics", "linux_cli", "javascript", "networking_basics",
                  "linear_algebra", "probability_stats", "ml_fundamentals", "docker", "backend_apis"]:
            relevant_concepts.setdefault(k, 0.05)

        for cid, _ in sorted(relevant_concepts.items(), key=lambda x: (-round(x[1], 12), x[0])):
            qid = f"concept:{cid}"
            if qid in state.asked_queries:
                continue
            m = state.mastery.get(cid, 0.25)
            # Skip concepts we already are very sure about (unless zero other candidates)
            if m >= 0.86 or m <= 0.10:
                continue
            cands.append(
                CandidateQuery(qid=qid, kind="concept", target=cid, options=["yes", "no"])
            )

        return cands[:16]

    def _outcome_probs(self, state: BeliefState, q: CandidateQuery) -> List[Tuple[str, float]]:
        if q.kind == "domain":
            return [(d, float(state.domain_probs.get(d, 0.0))) for d in q.options]
        if q.kind == "attribute":
            ap = state.attr_probs[q.target]
            return [(v, float(ap.get(v, 0.0))) for v in q.options]
        m = float(np.clip(state.mastery.get(q.target, 0.25), 0.05, 0.95))
        return [("yes", m), ("no", 1.0 - m)]

    def _pedagogical_risk_bonus(
        self, state: BeliefState, probs: np.ndarray, q: CandidateQuery
    ) -> float:
        """Compute expected prerequisite drop-out risk reduction bonus for concept queries.

        Peaks when:
        - concept mastery is maximally uncertain (4*m*(1-m) = 1 at m = 0.5)
        - high-probability candidate courses depend directly on this concept
        - concept unlocks a deep downstream prerequisite subgraph (centrality)
        """
        if q.kind != "concept":
            return 0.0
        cid = q.target
        m = state.mastery.get(cid, 0.25)
        mastery_uncertainty = 4.0 * m * (1.0 - m)
        gated_mass = 0.0
        for i, c in enumerate(self.catalog.courses):
            if cid in c["prereq_concepts"]:
                gated_mass += float(probs[i])
        centrality = self.catalog.concept_centrality.get(cid, 0.0)
        return float(mastery_uncertainty * (0.70 * gated_mass + 0.30 * centrality))

    def score_candidates(
        self,
        state: BeliefState,
        architecture: Architecture = "hybrid",
        temperature: float = 0.14,
    ) -> Tuple[float, List[CandidateQuery]]:
        """Score all candidate queries by exact Expected Information Gain (EIG) and PEIG."""
        _, probs, comp = self.recommender.score_courses(state, architecture, temperature)
        h_now = shannon_entropy(probs)
        cands = self.candidate_queries(state, probs)
        base_sem = comp["semantic_sim"]

        for q in cands:
            outcomes = self._outcome_probs(state, q)
            exp_h = 0.0
            for ans, p_ans in outcomes:
                if p_ans <= 1e-6:
                    continue
                nxt = apply_query_answer(
                    self.catalog, state, q.qid, ans, architecture=architecture
                )
                # Use cached semantic vector inside inner lookahead for speed (exact semantic
                # re-scoring still runs after every real user turn update)
                sem_hint = base_sem
                exp_h += p_ans * self.recommender.fast_entropy_with_state(
                    nxt, architecture=architecture, temperature=temperature, cached_sem=sem_hint
                )

            q.expected_entropy = exp_h
            q.eig = max(0.0, h_now - exp_h)
            q.risk_bonus = self._pedagogical_risk_bonus(state, probs, q)
            q.score = q.eig + (self.risk_lambda * q.risk_bonus if architecture != "semantic" else 0.0)

        cands.sort(key=lambda x: x.score, reverse=True)
        return h_now, cands

    def select_next_query(
        self,
        state: BeliefState,
        policy: Policy,
        architecture: Architecture = "hybrid",
        turn: int = 0,
        max_turns: int = 6,
        rng: np.random.Generator | None = None,
        temperature: float = 0.14,
        enforce_stopping: bool = True,
    ) -> Tuple[CandidateQuery | None, str, List[CandidateQuery]]:
        """Select the next query according to `policy` (or None to stop & recommend)."""
        if policy == "passive" or turn >= max_turns:
            reason = "passive_no_query" if policy == "passive" else "max_turns_reached"
            return None, reason, []

        _, probs, _ = self.recommender.score_courses(state, architecture, temperature)
        h_now = shannon_entropy(probs)
        norm_h = h_now / self.max_entropy
        top1_p = float(np.max(probs))

        if enforce_stopping and policy in ("al_eig", "al_peig") and turn >= 2:
            if norm_h <= self.entropy_threshold and top1_p >= self.top1_threshold:
                return None, "confidence_threshold_met", []

        cands = self.candidate_queries(state, probs)
        if not cands:
            return None, "no_candidates_remaining", []

        if policy == "static":
            cand_map = {q.qid: q for q in cands}
            for qid in self.STATIC_ORDER:
                if qid in cand_map:
                    chosen = cand_map[qid]
                    return chosen, "static_onboarding_order", cands
            return cands[0], "static_fallback", cands

        if policy == "random":
            if rng is None:
                rng = np.random.default_rng(42)
            chosen = cands[int(rng.integers(0, len(cands)))]
            return chosen, "random_selection", cands

        if policy == "greedy_llm":
            # Models greedy ungrounded LLM prompting: asks domain first, then highest-frequency
            # unasked concept among the top-3 courses, then arbitrary missing attribute —
            # without EIG lookahead or DAG centrality reasoning.
            cand_map = {q.qid: q for q in cands}
            if "domain" in cand_map:
                return cand_map["domain"], "greedy_ask_domain", cands
            top3 = np.argsort(-probs)[:3]
            freq: Dict[str, int] = {}
            for idx in top3:
                for k in self.catalog.courses[int(idx)]["prereq_concepts"]:
                    freq[k] = freq.get(k, 0) + 1
            for k, _ in sorted(freq.items(), key=lambda x: (-x[1], x[0])):
                qid = f"concept:{k}"
                if qid in cand_map:
                    return cand_map[qid], "greedy_top_course_prereq", cands
            for attr in ("difficulty", "format", "duration_tier", "pace"):
                qid = f"attr:{attr}"
                if qid in cand_map:
                    return cand_map[qid], "greedy_attribute", cands
            return cands[0], "greedy_fallback", cands

        # Active Learning policies: compute exact EIG & PEIG
        _, scored = self.score_candidates(state, architecture=architecture, temperature=temperature)
        if not scored:
            return None, "no_candidates_remaining", []

        if policy == "al_eig":
            ranked = sorted(scored, key=lambda x: (-round(x.eig, 12), x.qid))
            chosen = ranked[0]
            if enforce_stopping and turn >= 2 and chosen.eig < self.min_eig_threshold:
                return None, "diminishing_information_gain", ranked
            return chosen, "max_expected_information_gain", ranked

        # al_peig (Risk-weighted Pedagogical EIG variant)
        chosen = scored[0]
        if enforce_stopping and turn >= 2 and chosen.eig < self.min_eig_threshold and chosen.risk_bonus < 0.08:
            return None, "diminishing_pedagogical_gain", scored
        return chosen, "max_pedagogical_eig", scored
