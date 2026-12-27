"""Belief state representation and 3 pedagogical recommendation architectures (RQ3).

Architectures:
1. semantic: TF-IDF dense/vector similarity retrieval over syllabi + weak attribute match (DAG-blind).
2. graph:    Prerequisite Knowledge Graph utility (DAG readiness + ZPD novelty + domain/attr match).
3. hybrid:   Combined KG readiness + ZPD novelty + Semantic similarity + Multi-criteria + Quality prior.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Dict, List, Literal, Set, Tuple

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .knowledge_graph import KnowledgeCatalog

Architecture = Literal["semantic", "graph", "hybrid"]


@dataclass
class BeliefState:
    """Structured probabilistic learner state updated at every conversational turn."""

    mastery: Dict[str, float]
    domain_probs: Dict[str, float]
    attr_probs: Dict[str, Dict[str, float]]
    query_text: str = ""
    asked_queries: Set[str] = field(default_factory=set)
    confirmed_known: Set[str] = field(default_factory=set)
    confirmed_unknown: Set[str] = field(default_factory=set)
    confirmed_domain: str | None = None
    confirmed_attrs: Dict[str, str] = field(default_factory=dict)

    def copy(self) -> "BeliefState":
        return BeliefState(
            mastery=dict(self.mastery),
            domain_probs=dict(self.domain_probs),
            attr_probs={a: dict(d) for a, d in self.attr_probs.items()},
            query_text=self.query_text,
            asked_queries=set(self.asked_queries),
            confirmed_known=set(self.confirmed_known),
            confirmed_unknown=set(self.confirmed_unknown),
            confirmed_domain=self.confirmed_domain,
            confirmed_attrs=dict(self.confirmed_attrs),
        )


def init_belief_state(catalog: KnowledgeCatalog, initial_text: str = "") -> BeliefState:
    n_dom = len(catalog.domain_ids)
    domain_probs = {d: 1.0 / n_dom for d in catalog.domain_ids}
    attr_probs = {
        attr: {val: 1.0 / len(vals) for val in vals}
        for attr, vals in catalog.attributes.items()
    }
    return BeliefState(
        mastery=catalog.prior_mastery(),
        domain_probs=domain_probs,
        attr_probs=attr_probs,
        query_text=initial_text.strip(),
    )


class PedagogicalRecommender:
    """Scores courses under semantic, graph, or hybrid architecture and produces a Boltzmann posterior."""

    def __init__(self, catalog: KnowledgeCatalog) -> None:
        self.catalog = catalog
        self.courses = catalog.courses
        self.n_courses = len(self.courses)

        # Build TF-IDF index over course documents (title + domain + concepts + syllabus + attributes)
        docs: List[str] = []
        for c in self.courses:
            dom_info = catalog.domain_map[c["domain"]]
            prereq_txt = " ".join(catalog.concept_map[k]["label"] for k in c["prereq_concepts"])
            taught_txt = " ".join(catalog.concept_map[k]["label"] for k in c["taught_concepts"])
            doc = (
                f"{c['title']} {c['title']} {dom_info['label']} {dom_info['description']} "
                f"{c['difficulty']} {c['duration_tier']} {c['format'].replace('_', ' ')} "
                f"{c['pace'].replace('_', ' ')} {taught_txt} {taught_txt} {prereq_txt} {c['syllabus']}"
            )
            docs.append(doc)

        self.vectorizer = TfidfVectorizer(
            stop_words="english",
            ngram_range=(1, 2),
            sublinear_tf=True,
            min_df=1,
        )
        self.tfidf_matrix = self.vectorizer.fit_transform(docs)
        self.tfidf_dense = self.tfidf_matrix.toarray().astype(np.float64)
        self._sem_cache: Dict[str, np.ndarray] = {}

        # Precompute normalized index maps for ultra-fast vectorized EIG lookahead
        self.concept_idx = {cid: i for i, cid in enumerate(catalog.concept_ids)}
        self.n_concepts = len(catalog.concept_ids)
        self.domain_idx = {did: i for i, did in enumerate(catalog.domain_ids)}
        self.course_domain_idx = np.array([self.domain_idx[c["domain"]] for c in self.courses], dtype=np.int32)
        self.course_prereq_idx: List[np.ndarray] = [
            np.array([self.concept_idx[p] for p in c["prereq_concepts"]], dtype=np.int32)
            for c in self.courses
        ]
        self.course_taught_idx: List[np.ndarray] = [
            np.array([self.concept_idx[t] for t in c["taught_concepts"]], dtype=np.int32)
            for c in self.courses
        ]
        # Precompute concept -> course mean matrices for novelty
        self.taught_mat = np.zeros((self.n_courses, self.n_concepts), dtype=np.float64)
        for i, arr in enumerate(self.course_taught_idx):
            if len(arr) > 0:
                self.taught_mat[i, arr] = 1.0 / len(arr)
        self.prereq_mat = np.zeros((self.n_courses, self.n_concepts), dtype=np.float64)
        self.has_prereq = np.zeros(self.n_courses, dtype=bool)
        for i, arr in enumerate(self.course_prereq_idx):
            if len(arr) > 0:
                self.prereq_mat[i, arr] = 1.0 / len(arr)
                self.has_prereq[i] = True
        self.prereq_mask_pairs = [
            (i, arr) for i, arr in enumerate(self.course_prereq_idx) if len(arr) > 0
        ]
        self.max_prereqs = max((len(arr) for arr in self.course_prereq_idx), default=1)
        # Padded index matrix using column n_concepts (= sentinel 1.0) so min works purely in C
        self.prereq_pad = np.full((self.n_courses, self.max_prereqs), self.n_concepts, dtype=np.int32)
        for i, arr in enumerate(self.course_prereq_idx):
            if len(arr) > 0:
                self.prereq_pad[i, : len(arr)] = arr

        # Precompute per-attribute course indicator matrices
        self.attr_weights = {"difficulty": 0.38, "duration_tier": 0.24, "format": 0.22, "pace": 0.16}
        self.course_attr_val = {
            attr: [c[attr] for c in self.courses] for attr in self.attr_weights
        }
        self.attr_idx_maps = {
            attr: {v: j for j, v in enumerate(vals)} for attr, vals in catalog.attributes.items()
        }
        self.course_attr_idx = {
            attr: np.array([self.attr_idx_maps[attr][c[attr]] for c in self.courses], dtype=np.int32)
            for attr in self.attr_weights
        }

        # Quality prior normalized to [0, 1]
        max_log_pop = max(math.log1p(c["enrollment_count"]) for c in self.courses)
        self.quality_prior = np.array(
            [
                0.65 * ((c["rating"] - 4.0) / 1.0)
                + 0.35 * (math.log1p(c["enrollment_count"]) / max_log_pop)
                for c in self.courses
            ],
            dtype=np.float64,
        )

    def _semantic_scores(self, state: BeliefState) -> np.ndarray:
        """Cosine similarity between augmented learner text and course TF-IDF vectors."""
        # Augment text with confirmed known/unknown concept signals (semantic engine lacks DAG!)
        parts = [state.query_text]
        if state.confirmed_domain:
            dom = self.catalog.domain_map[state.confirmed_domain]
            parts.extend([dom["label"], dom["label"], dom["description"]])
        for attr, val in state.confirmed_attrs.items():
            parts.append(val.replace("_", " "))
        for cid in state.confirmed_known:
            parts.append(self.catalog.concept_map[cid]["label"])
        query_str = " ".join(p for p in parts if p).strip()
        if not query_str:
            return np.full(self.n_courses, 0.25, dtype=np.float64)

        cached = self._sem_cache.get(query_str)
        if cached is not None:
            return cached

        q_vec = self.vectorizer.transform([query_str])
        sims = np.clip(cosine_similarity(q_vec, self.tfidf_matrix)[0] * 2.2, 0.0, 1.0)
        if len(self._sem_cache) < 8192:
            self._sem_cache[query_str] = sims
        return sims

    def _component_scores(
        self, state: BeliefState
    ) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        """Compute vectorized component utilities across all courses:
        - readiness: prerequisite mastery satisfaction [0, 1] (with steep gap penalty)
        - novelty:   ZPD learning gain over taught concepts not yet mastered [0, 1]
        - dom_match: expected domain interest alignment [0, 1]
        - attr_match: expected multi-criteria attribute alignment [0, 1]
        - sem_sim:   TF-IDF cosine similarity [0, 1]
        """
        readiness = np.zeros(self.n_courses, dtype=np.float64)
        novelty = np.zeros(self.n_courses, dtype=np.float64)
        dom_match = np.zeros(self.n_courses, dtype=np.float64)
        attr_match = np.zeros(self.n_courses, dtype=np.float64)

        m = state.mastery
        d_probs = state.domain_probs
        a_probs = state.attr_probs

        for i, c in enumerate(self.courses):
            # Prerequisite readiness (penalize severe unmet prerequisites strongly)
            prereqs = c["prereq_concepts"]
            if not prereqs:
                readiness[i] = 1.0
            else:
                vals = [m.get(p, 0.25) for p in prereqs]
                mean_r = sum(vals) / len(vals)
                min_r = min(vals)
                # Geometric-blended penalty catches critical missing bottlenecks (e.g. missing SQL)
                readiness[i] = 0.60 * mean_r + 0.40 * min_r

            # ZPD Novelty: avoid recommending courses whose taught skills learner already mastered
            taught = c["taught_concepts"]
            if not taught:
                novelty[i] = 0.5
            else:
                novelty[i] = sum(1.0 - m.get(t, 0.25) for t in taught) / len(taught)

            # Domain match
            dom_match[i] = d_probs.get(c["domain"], 0.0)

            # Attribute match (difficulty weighted highest among ITM-Rec contextual criteria)
            attr_match[i] = (
                0.38 * a_probs["difficulty"].get(c["difficulty"], 0.33)
                + 0.24 * a_probs["duration_tier"].get(c["duration_tier"], 0.33)
                + 0.22 * a_probs["format"].get(c["format"], 0.33)
                + 0.16 * a_probs["pace"].get(c["pace"], 0.50)
            )

        sem_sim = self._semantic_scores(state)
        return readiness, novelty, dom_match, attr_match, sem_sim

    def fast_entropy_with_state(
        self,
        state: BeliefState,
        architecture: Architecture = "hybrid",
        temperature: float = 0.14,
        cached_sem: np.ndarray | None = None,
    ) -> float:
        """Ultra-fast pure-NumPy entropy computation used inside EIG lookahead."""
        m_ext = np.empty(self.n_concepts + 1, dtype=np.float64)
        m_ext[:-1] = [state.mastery[k] for k in self.catalog.concept_ids]
        m_ext[-1] = 1.0
        m_vec = m_ext[:-1]
        mean_r = self.prereq_mat @ m_vec
        min_r = np.min(m_ext[self.prereq_pad], axis=1)
        readiness = np.where(self.has_prereq, 0.60 * mean_r + 0.40 * min_r, 1.0)

        novelty = 1.0 - (self.taught_mat @ m_vec)
        d_vec = np.array([state.domain_probs[d] for d in self.catalog.domain_ids], dtype=np.float64)
        dom_match = d_vec[self.course_domain_idx]

        attr_match = np.zeros(self.n_courses, dtype=np.float64)
        for attr, w in self.attr_weights.items():
            ap = state.attr_probs[attr]
            v_arr = np.array([ap[v] for v in self.catalog.attributes[attr]], dtype=np.float64)
            attr_match += w * v_arr[self.course_attr_idx[attr]]

        if architecture == "graph":
            utility = 0.34 * readiness + 0.18 * novelty + 0.28 * dom_match + 0.16 * attr_match + 0.04 * self.quality_prior
            eff_temp = temperature
        else:
            sem_sim = cached_sem if cached_sem is not None else self._semantic_scores(state)
            if architecture == "semantic":
                utility = 0.60 * sem_sim + 0.20 * dom_match + 0.12 * attr_match + 0.08 * self.quality_prior
                eff_temp = temperature * 0.90
            else:
                utility = 0.30 * readiness + 0.16 * novelty + 0.24 * dom_match + 0.14 * attr_match + 0.12 * sem_sim + 0.04 * self.quality_prior
                eff_temp = temperature

        logits = (utility - np.max(utility)) / max(eff_temp, 1e-4)
        exp_l = np.exp(logits)
        probs = exp_l / np.sum(exp_l)
        p = probs[probs > 1e-12]
        return float(-np.sum(p * np.log2(p)))

    def score_courses(
        self,
        state: BeliefState,
        architecture: Architecture = "hybrid",
        temperature: float = 0.14,
    ) -> Tuple[np.ndarray, np.ndarray, Dict[str, np.ndarray]]:
        """Return (raw_utilities, posterior_probs, component_dict)."""
        readiness, novelty, dom_match, attr_match, sem_sim = self._component_scores(state)

        if architecture == "semantic":
            # Semantic vector retrieval baseline: strong reliance on text similarity + weak attr/dom
            utility = (
                0.60 * sem_sim
                + 0.20 * dom_match
                + 0.12 * attr_match
                + 0.08 * self.quality_prior
            )
            eff_temp = temperature * 0.90
        elif architecture == "graph":
            # Pure Knowledge Graph pedagogical engine: DAG readiness + ZPD novelty + domain/attr
            utility = (
                0.34 * readiness
                + 0.18 * novelty
                + 0.28 * dom_match
                + 0.16 * attr_match
                + 0.04 * self.quality_prior
            )
            eff_temp = temperature
        else:  # hybrid (proposed)
            utility = (
                0.30 * readiness
                + 0.16 * novelty
                + 0.24 * dom_match
                + 0.14 * attr_match
                + 0.12 * sem_sim
                + 0.04 * self.quality_prior
            )
            eff_temp = temperature

        # Numerically stable Boltzmann softmax
        logits = (utility - np.max(utility)) / max(eff_temp, 1e-4)
        exp_l = np.exp(logits)
        probs = exp_l / np.sum(exp_l)

        components = {
            "readiness": readiness,
            "novelty": novelty,
            "domain_match": dom_match,
            "attr_match": attr_match,
            "semantic_sim": sem_sim,
            "quality_prior": self.quality_prior,
        }
        return utility, probs, components

    def rank_courses(
        self,
        state: BeliefState,
        architecture: Architecture = "hybrid",
        top_k: int = 8,
        temperature: float = 0.14,
    ) -> List[dict]:
        """Return detailed top-K ranked course recommendations with prerequisite diagnostics."""
        utility, probs, comp = self.score_courses(state, architecture, temperature)
        top_idx = np.argsort(-utility)[:top_k]

        recs: List[dict] = []
        for rank, idx in enumerate(top_idx, start=1):
            c = self.courses[int(idx)]
            gap_report = self.catalog.prerequisite_gap_report(c["id"], state.mastery)
            recs.append(
                {
                    "rank": rank,
                    "id": c["id"],
                    "title": c["title"],
                    "domain": c["domain"],
                    "domain_label": self.catalog.domain_map[c["domain"]]["label"],
                    "difficulty": c["difficulty"],
                    "duration_tier": c["duration_tier"],
                    "estimated_hours": c["estimated_hours"],
                    "format": c["format"],
                    "pace": c["pace"],
                    "platform": c["platform"],
                    "rating": c["rating"],
                    "enrollment_count": c["enrollment_count"],
                    "has_certificate": c["has_certificate"],
                    "syllabus": c["syllabus"],
                    "taught_concepts": [
                        {"id": k, "label": self.catalog.concept_map[k]["label"]}
                        for k in c["taught_concepts"]
                    ],
                    "utility": round(float(utility[idx]), 4),
                    "posterior_prob": round(float(probs[idx]), 4),
                    "scores": {
                        "readiness": round(float(comp["readiness"][idx]), 3),
                        "novelty": round(float(comp["novelty"][idx]), 3),
                        "domain_match": round(float(comp["domain_match"][idx]), 3),
                        "attr_match": round(float(comp["attr_match"][idx]), 3),
                        "semantic_sim": round(float(comp["semantic_sim"][idx]), 3),
                    },
                    "prereq_report": gap_report,
                }
            )
        return recs
