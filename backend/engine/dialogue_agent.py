"""Agentic translation layer: converts mathematically selected active-learning targets
into context-aware, pedagogically sound natural-language questions and explanations."""

from __future__ import annotations

import os
from typing import Dict, List

import httpx

from .active_learning import CandidateQuery
from .knowledge_graph import KnowledgeCatalog
from .recommenders import BeliefState

ATTR_LABELS: Dict[str, str] = {
    "difficulty": "target difficulty level",
    "duration_tier": "available time commitment",
    "format": "preferred learning style",
    "pace": "preferred pacing",
}

OPTION_LABELS: Dict[str, Dict[str, str]] = {
    "difficulty": {
        "beginner": "Beginner (foundations & core concepts)",
        "intermediate": "Intermediate (applied & hands-on)",
        "advanced": "Advanced (specialization & scale)",
    },
    "duration_tier": {
        "short": "Short (≤ 15 hours)",
        "medium": "Medium (16–35 hours)",
        "long": "Long (36+ hours comprehensive track)",
    },
    "format": {
        "project_based": "Project-based (hands-on labs & building)",
        "theory_focused": "Theory-focused (math, internals & rigor)",
        "balanced": "Balanced (concepts + practical projects)",
    },
    "pace": {
        "self_paced": "Self-paced (flexible schedule)",
        "cohort_guided": "Cohort-guided (structured deadlines)",
    },
}


def build_question_payload(
    catalog: KnowledgeCatalog,
    query: CandidateQuery,
    state: BeliefState,
    turn: int,
    top_courses: List[dict],
) -> dict:
    """Create a pedagogically framed question + interactive UI answer options + rationale."""
    top_titles = ", ".join(c["title"] for c in top_courses[:2]) if top_courses else "candidate courses"

    if query.kind == "domain":
        options = [
            {
                "value": d["id"],
                "label": d["label"],
                "description": d["description"],
            }
            for d in catalog.domains
        ]
        # Order options by current posterior domain probability
        options.sort(key=lambda o: -state.domain_probs.get(o["value"], 0.0))
        text = (
            "Which primary learning track best matches your goal right now? "
            f"Narrowing the target domain eliminates the largest share of uncertainty across our {len(catalog.courses)}-course catalog."
        )
        rationale = (
            f"Domain query maximizes Expected Information Gain (EIG = {query.eig:.3f} bits), "
            f"partitioning the posterior over {len(catalog.domains)} tracks."
        )
        return {
            "qid": query.qid,
            "kind": query.kind,
            "target": query.target,
            "target_label": "Target Domain",
            "text": text,
            "rationale": rationale,
            "eig": round(query.eig, 4),
            "risk_bonus": round(query.risk_bonus, 4),
            "score": round(query.score, 4),
            "options": options,
        }

    if query.kind == "attribute":
        attr = query.target
        label = ATTR_LABELS.get(attr, attr)
        options = [
            {
                "value": v,
                "label": OPTION_LABELS.get(attr, {}).get(v, v.replace("_", " ").title()),
                "description": "",
            }
            for v in query.options
        ]
        prompts = {
            "difficulty": f"Between options like {top_titles}, what {label} feels most realistic for your current stage?",
            "duration_tier": "How much total time can you comfortably dedicate to this course?",
            "format": "Do you learn best by building hands-on projects, studying theoretical foundations, or a balanced mix?",
            "pace": "Would you prefer a flexible self-paced course or a structured cohort-guided schedule?",
        }
        text = prompts.get(attr, f"What is your preference for {label}?")
        rationale = (
            f"Resolving '{attr}' yields EIG = {query.eig:.3f} bits and directly separates "
            f"top competing recommendations."
        )
        return {
            "qid": query.qid,
            "kind": query.kind,
            "target": query.target,
            "target_label": label.title(),
            "text": text,
            "rationale": rationale,
            "eig": round(query.eig, 4),
            "risk_bonus": round(query.risk_bonus, 4),
            "score": round(query.score, 4),
            "options": options,
        }

    # Prerequisite / Skill concept probe
    cid = query.target
    concept = catalog.concept_map[cid]
    gated = [
        c["title"]
        for c in top_courses[:5]
        if cid in catalog.course_map[c["id"]]["prereq_concepts"]
    ]
    desc_count = len(catalog.descendants[cid])
    if gated:
        gate_phrase = f"It is a direct prerequisite for {gated[0]}" + (
            f" and {len(gated)-1} other top candidate(s)" if len(gated) > 1 else ""
        )
    else:
        gate_phrase = f"It connects to {desc_count} downstream concepts in the curriculum graph"

    text = (
        f"Before I lock in your learning path, how comfortable are you with "
        f"**{concept['label']}** ({concept['description']})? {gate_phrase}."
    )
    rationale = (
        f"Selected via PEIG = {query.score:.3f} (EIG = {query.eig:.3f} bits, "
        f"prereq risk-reduction bonus = {query.risk_bonus:.3f}); "
        f"probing this concept propagates mastery across {len(catalog.ancestors[cid])} ancestors "
        f"and {desc_count} downstream nodes."
    )
    return {
        "qid": query.qid,
        "kind": query.kind,
        "target": query.target,
        "target_label": concept["label"],
        "text": text,
        "rationale": rationale,
        "eig": round(query.eig, 4),
        "risk_bonus": round(query.risk_bonus, 4),
        "score": round(query.score, 4),
        "options": [
            {"value": "yes", "label": "Yes, comfortable", "description": "I can apply this independently."},
            {"value": "basic", "label": "Basic / Partial", "description": "I know the basics but need a refresher."},
            {"value": "no", "label": "No experience yet", "description": "I should build this foundation first."},
        ],
    }


def build_final_summary(
    catalog: KnowledgeCatalog,
    recs: List[dict],
    stop_reason: str,
    initial_entropy: float,
    final_entropy: float,
    turns_taken: int,
) -> str:
    """Synthesize a transparent pedagogical recommendation summary."""
    if not recs:
        return "I couldn't find matching courses for the current state."
    top = recs[0]
    pct_drop = (
        100.0 * (initial_entropy - final_entropy) / max(initial_entropy, 1e-6)
        if initial_entropy > 0
        else 0.0
    )
    reason_map = {
        "confidence_threshold_met": "sufficient posterior confidence was reached",
        "diminishing_information_gain": "additional questions yielded diminishing information gain",
        "diminishing_pedagogical_gain": "additional questions yielded minimal entropy or risk reduction",
        "max_turns_reached": "the turn budget was completed",
        "passive_no_query": "no clarifying questions were asked (passive cold-start baseline)",
        "no_candidates_remaining": "all relevant attributes and prerequisites were resolved",
        "user_requested_stop": "you requested immediate recommendations",
    }
    why_stop = reason_map.get(stop_reason, stop_reason.replace("_", " "))
    gap = top["prereq_report"]
    if gap["missing_count"] == 0:
        readiness_note = "You appear ready for all direct prerequisites of the top recommendation."
    else:
        missing_names = ", ".join(p["label"] for p in gap["direct_prereqs"] if p["status"] == "gap")
        readiness_note = (
            f"Note a prerequisite gap in **{missing_names}** "
            f"(drop-out risk: **{gap['risk_level']}**); see the recommended bridge course(s) below."
        )

    return (
        f"After **{turns_taken} proactive turn(s)** ({why_stop}), uncertainty dropped by "
        f"**{pct_drop:.1f}%** (entropy {initial_entropy:.2f} → {final_entropy:.2f} bits). "
        f"My top recommendation is **{top['title']}** ({top['domain_label']}, "
        f"{top['difficulty']}, ~{top['estimated_hours']}h). {readiness_note}"
    )


async def maybe_llm_rephrase_question(question_text: str, user_prompt: str) -> str:
    """Optional Gemini phrasing polish if GEMINI_API_KEY is present; always falls back cleanly."""
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        return question_text
    prompt = (
        "Rewrite the following adaptive educational recommender question into one concise, "
        "warm, pedagogically clear sentence. Preserve the exact concept/attribute being asked "
        "and do NOT suggest specific course names not mentioned.\n"
        f"Learner initial goal: {user_prompt}\n"
        f"Draft question: {question_text}"
    )
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={api_key}"
    try:
        async with httpx.AsyncClient(timeout=6.0) as client:
            resp = await client.post(
                url,
                json={"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": 0.3}},
            )
            resp.raise_for_status()
            data = resp.json()
            out = data["candidates"][0]["content"]["parts"][0]["text"].strip()
            return out or question_text
    except Exception:
        return question_text
