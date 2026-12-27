"""Prerequisite Knowledge Graph (DAG) utilities and belief propagation."""

from __future__ import annotations

import json
from collections import deque
from pathlib import Path
from typing import Dict, List, Set, Tuple


CATALOG_PATH = Path(__file__).resolve().parent.parent / "data" / "catalog.json"


class KnowledgeCatalog:
    """Loads and indexes the course catalog and prerequisite concept DAG."""

    def __init__(self, path: Path | str = CATALOG_PATH) -> None:
        with open(path, "r", encoding="utf-8") as f:
            raw = json.load(f)

        self.metadata: dict = raw["metadata"]
        self.domains: List[dict] = raw["domains"]
        self.domain_ids: List[str] = [d["id"] for d in self.domains]
        self.domain_map: Dict[str, dict] = {d["id"]: d for d in self.domains}

        self.concepts: List[dict] = raw["concepts"]
        self.concept_ids: List[str] = [c["id"] for c in self.concepts]
        self.concept_map: Dict[str, dict] = {c["id"]: c for c in self.concepts}

        self.attributes: Dict[str, List[str]] = raw["attributes"]
        self.courses: List[dict] = raw["courses"]
        self.course_map: Dict[str, dict] = {c["id"]: c for c in self.courses}

        # Build adjacency lists
        self.prereqs: Dict[str, List[str]] = {
            c["id"]: list(c["prerequisites"]) for c in self.concepts
        }
        self.dependents: Dict[str, List[str]] = {c["id"]: [] for c in self.concepts}
        for cid, plist in self.prereqs.items():
            for p in plist:
                self.dependents[p].append(cid)

        # Verify DAG acyclicity via Kahn's topological sort
        self.topo_order: List[str] = self._compute_topo_order()

        # Precompute transitive closures (ancestors & descendants)
        self.ancestors: Dict[str, Set[str]] = {}
        self.descendants: Dict[str, Set[str]] = {}
        for cid in self.concept_ids:
            self.ancestors[cid] = self._bfs(cid, self.prereqs)
            self.descendants[cid] = self._bfs(cid, self.dependents)

        # Normalized structural centrality (how many downstream concepts + courses depend on it)
        self.concept_course_freq: Dict[str, int] = {cid: 0 for cid in self.concept_ids}
        for course in self.courses:
            for p in course["prereq_concepts"]:
                self.concept_course_freq[p] = self.concept_course_freq.get(p, 0) + 1

        max_desc = max((len(v) for v in self.descendants.values()), default=1)
        max_freq = max(self.concept_course_freq.values(), default=1)
        self.concept_centrality: Dict[str, float] = {
            cid: 0.6 * (len(self.descendants[cid]) / max_desc)
            + 0.4 * (self.concept_course_freq[cid] / max_freq)
            for cid in self.concept_ids
        }

        # Precompute course transitive prerequisites (direct + indirect)
        self.course_full_prereqs: Dict[str, Set[str]] = {}
        for course in self.courses:
            full: Set[str] = set()
            for p in course["prereq_concepts"]:
                full.add(p)
                full.update(self.ancestors[p])
            self.course_full_prereqs[course["id"]] = full

        # Precompute graph distances for soft belief propagation
        self.ancestor_dist: Dict[str, Dict[str, int]] = {
            cid: self._bfs_dist(cid, self.prereqs) for cid in self.concept_ids
        }
        self.descendant_dist: Dict[str, Dict[str, int]] = {
            cid: self._bfs_dist(cid, self.dependents) for cid in self.concept_ids
        }

    def _compute_topo_order(self) -> List[str]:
        indeg = {cid: len(self.prereqs[cid]) for cid in self.concept_ids}
        q = deque(cid for cid, d in indeg.items() if d == 0)
        order: List[str] = []
        while q:
            u = q.popleft()
            order.append(u)
            for v in self.dependents[u]:
                indeg[v] -= 1
                if indeg[v] == 0:
                    q.append(v)
        if len(order) != len(self.concept_ids):
            raise ValueError("Prerequisite concept graph contains a cycle!")
        return order

    @staticmethod
    def _bfs(start: str, adj: Dict[str, List[str]]) -> Set[str]:
        visited: Set[str] = set()
        q = deque(adj[start])
        while q:
            node = q.popleft()
            if node not in visited:
                visited.add(node)
                q.extend(adj[node])
        return visited

    @staticmethod
    def _bfs_dist(start: str, adj: Dict[str, List[str]]) -> Dict[str, int]:
        dists: Dict[str, int] = {}
        q: deque[Tuple[str, int]] = deque((n, 1) for n in adj[start])
        while q:
            node, d = q.popleft()
            if node not in dists or d < dists[node]:
                dists[node] = d
                for nxt in adj[node]:
                    q.append((nxt, d + 1))
        return dists

    def propagate_mastery(
        self,
        mastery: Dict[str, float],
        concept_id: str,
        knows: bool,
        confidence: float = 0.90,
        decay: float = 0.78,
        use_graph: bool = True,
    ) -> Dict[str, float]:
        """Update concept mastery probabilities with soft Bayesian-like DAG propagation.

        - If learner KNOWS concept_id: boost concept_id and softly boost its prerequisite ancestors.
        - If learner DOES NOT KNOW concept_id: lower concept_id and softly lower its downstream descendants.
        """
        updated = dict(mastery)
        if knows:
            updated[concept_id] = max(updated[concept_id], confidence)
            if use_graph:
                for anc, dist in self.ancestor_dist[concept_id].items():
                    implied = 0.5 + (confidence - 0.5) * (decay ** dist)
                    # Blend toward implied mastery only if it raises confidence
                    if implied > updated[anc]:
                        updated[anc] = min(0.98, 0.25 * updated[anc] + 0.75 * implied)
        else:
            low_val = 1.0 - confidence
            updated[concept_id] = min(updated[concept_id], low_val)
            if use_graph:
                for desc, dist in self.descendant_dist[concept_id].items():
                    implied = 0.5 - (0.5 - low_val) * (decay ** dist)
                    if implied < updated[desc]:
                        updated[desc] = max(0.02, 0.25 * updated[desc] + 0.75 * implied)
        return updated

    def prior_mastery(self) -> Dict[str, float]:
        """Reasonable cold-start prior mastery decreasing by prerequisite depth tier."""
        tier_priors = {0: 0.55, 1: 0.38, 2: 0.24, 3: 0.14, 4: 0.08}
        return {
            c["id"]: tier_priors.get(c["tier"], 0.25)
            for c in self.concepts
        }

    def prerequisite_gap_report(
        self, course_id: str, mastery: Dict[str, float], threshold: float = 0.5
    ) -> dict:
        """Compute direct & transitive prerequisite gaps and drop-out risk."""
        course = self.course_map[course_id]
        direct = course["prereq_concepts"]
        met = [c for c in direct if mastery.get(c, 0.0) >= threshold]
        missing = [c for c in direct if mastery.get(c, 0.0) < threshold]
        readiness = (
            1.0
            if not direct
            else sum(mastery.get(c, 0.0) for c in direct) / len(direct)
        )
        violation_rate = 0.0 if not direct else len(missing) / len(direct)

        # Recommend immediate bridge courses for missing prerequisites
        bridge_courses: List[dict] = []
        if missing:
            missing_set = set(missing)
            scored_bridges = []
            for cand in self.courses:
                if cand["id"] == course_id:
                    continue
                covered = set(cand["taught_concepts"]) & missing_set
                if not covered:
                    continue
                b_readiness = (
                    1.0
                    if not cand["prereq_concepts"]
                    else sum(mastery.get(p, 0.0) for p in cand["prereq_concepts"])
                    / len(cand["prereq_concepts"])
                )
                scored_bridges.append((len(covered) + b_readiness, cand, sorted(covered)))
            scored_bridges.sort(key=lambda x: x[0], reverse=True)
            for _, cand, covered in scored_bridges[:2]:
                bridge_courses.append(
                    {
                        "id": cand["id"],
                        "title": cand["title"],
                        "covers": [self.concept_map[k]["label"] for k in covered],
                        "estimated_hours": cand["estimated_hours"],
                    }
                )

        return {
            "direct_prereqs": [
                {
                    "id": k,
                    "label": self.concept_map[k]["label"],
                    "mastery": round(mastery.get(k, 0.0), 3),
                    "status": "met" if mastery.get(k, 0.0) >= threshold else "gap",
                }
                for k in direct
            ],
            "met_count": len(met),
            "missing_count": len(missing),
            "readiness": round(readiness, 3),
            "dropout_risk": round(violation_rate, 3),
            "risk_level": (
                "low" if violation_rate == 0 else "medium" if violation_rate <= 0.5 else "high"
            ),
            "bridge_courses": bridge_courses,
        }

    def export_graph_payload(self, mastery: Dict[str, float] | None = None) -> dict:
        """Serialize DAG nodes & edges for frontend visualization."""
        nodes = []
        for c in self.concepts:
            cid = c["id"]
            nodes.append(
                {
                    "id": cid,
                    "label": c["label"],
                    "tier": c["tier"],
                    "category": c["category"],
                    "description": c["description"],
                    "centrality": round(self.concept_centrality[cid], 3),
                    "descendant_count": len(self.descendants[cid]),
                    "course_prereq_count": self.concept_course_freq[cid],
                    "mastery": round(mastery.get(cid, 0.25), 3) if mastery else None,
                }
            )
        edges = [
            {"source": p, "target": cid}
            for cid, plist in self.prereqs.items()
            for p in plist
        ]
        return {"nodes": nodes, "edges": edges}


_CATALOG_SINGLETON: KnowledgeCatalog | None = None


def get_catalog() -> KnowledgeCatalog:
    global _CATALOG_SINGLETON
    if _CATALOG_SINGLETON is None:
        _CATALOG_SINGLETON = KnowledgeCatalog()
    return _CATALOG_SINGLETON
