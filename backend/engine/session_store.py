"""In-memory conversational session manager with full mathematical trace per turn."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from typing import Dict, List

from .active_learning import (
    ActiveLearningSelector,
    Policy,
    apply_query_answer,
)
from .dialogue_agent import build_final_summary, build_question_payload
from .intent_parser import extract_intent
from .knowledge_graph import KnowledgeCatalog
from .recommenders import Architecture, BeliefState, PedagogicalRecommender, init_belief_state


@dataclass
class Session:
    session_id: str
    policy: Policy
    architecture: Architecture
    max_turns: int
    initial_prompt: str
    state: BeliefState
    turn: int = 0
    done: bool = False
    stop_reason: str | None = None
    initial_entropy: float = 0.0
    pending_query: dict | None = None
    messages: List[dict] = field(default_factory=list)
    trace: List[dict] = field(default_factory=list)
    extraction_log: List[dict] = field(default_factory=list)


class SessionManager:
    def __init__(self, catalog: KnowledgeCatalog) -> None:
        self.catalog = catalog
        self.recommender = PedagogicalRecommender(catalog)
        self.selector = ActiveLearningSelector(catalog, self.recommender)
        self.sessions: Dict[str, Session] = {}

    def start_session(
        self,
        initial_prompt: str,
        policy: Policy = "al_peig",
        architecture: Architecture = "hybrid",
        max_turns: int = 6,
    ) -> dict:
        sid = str(uuid.uuid4())[:12]
        use_graph = architecture != "semantic"
        state = init_belief_state(self.catalog, "")
        state, extracted = extract_intent(self.catalog, initial_prompt, state, use_graph=use_graph)

        session = Session(
            session_id=sid,
            policy=policy,
            architecture=architecture,
            max_turns=max(0, min(max_turns, 10)),
            initial_prompt=initial_prompt,
            state=state,
        )
        unc0 = self.selector.quantify_uncertainty(state, architecture)
        session.initial_entropy = unc0["entropy_bits"]
        session.extraction_log.append({"turn": 0, "input": initial_prompt, "extracted": extracted})
        session.messages.append({"role": "user", "text": initial_prompt, "turn": 0})
        session.trace.append(
            {
                "turn": 0,
                "action": "intent_extraction",
                "detail": "Parsed initial prompt into belief state",
                "uncertainty": unc0,
                "top_course": self.recommender.rank_courses(state, architecture, top_k=1)[0]["title"],
                "candidates_preview": [],
            }
        )

        self.sessions[sid] = session
        return self._advance(session)

    def answer_turn(
        self,
        session_id: str,
        qid: str | None = None,
        answer: str | None = None,
        free_text: str | None = None,
        force_stop: bool = False,
    ) -> dict:
        session = self.sessions.get(session_id)
        if not session:
            raise KeyError(f"Unknown session_id: {session_id}")
        if session.done:
            return self.serialize_session(session)

        if force_stop:
            session.done = True
            session.pending_query = None
            session.stop_reason = "user_requested_stop"
            return self._finalize(session)

        session.turn += 1
        use_graph = session.architecture != "semantic"

        if qid and answer:
            session.state = apply_query_answer(
                self.catalog,
                session.state,
                qid=qid,
                answer=answer,
                architecture=session.architecture,
            )
            human_ans = self._humanize_answer(qid, answer)
            session.messages.append(
                {"role": "user", "text": human_ans, "turn": session.turn, "qid": qid, "answer": answer}
            )
            action_label = f"answer:{qid}={answer}"
        elif free_text:
            session.state, extracted = extract_intent(
                self.catalog, free_text, session.state, use_graph=use_graph
            )
            session.extraction_log.append({"turn": session.turn, "input": free_text, "extracted": extracted})
            session.messages.append({"role": "user", "text": free_text, "turn": session.turn})
            action_label = "free_text_update"
        else:
            raise ValueError("Provide either (qid, answer), free_text, or force_stop=True.")

        unc = self.selector.quantify_uncertainty(session.state, session.architecture)
        top1 = self.recommender.rank_courses(session.state, session.architecture, top_k=1)[0]
        session.trace.append(
            {
                "turn": session.turn,
                "action": action_label,
                "detail": f"Updated belief state; top candidate: {top1['title']}",
                "uncertainty": unc,
                "top_course": top1["title"],
                "candidates_preview": [],
            }
        )
        return self._advance(session)

    def _humanize_answer(self, qid: str, answer: str) -> str:
        if qid == "domain" and answer in self.catalog.domain_map:
            return f"Target track: {self.catalog.domain_map[answer]['label']}"
        if qid.startswith("attr:"):
            attr = qid.split(":", 1)[1].replace("_", " ").title()
            return f"{attr}: {answer.replace('_', ' ').title()}"
        if qid.startswith("concept:"):
            cid = qid.split(":", 1)[1]
            label = self.catalog.concept_map[cid]["label"]
            mapping = {
                "yes": f"Yes, I'm comfortable with {label}.",
                "basic": f"I have basic familiarity with {label}.",
                "no": f"No experience with {label} yet.",
            }
            return mapping.get(answer, f"{label}: {answer}")
        return answer

    def _advance(self, session: Session) -> dict:
        recs = self.recommender.rank_courses(session.state, session.architecture, top_k=8)
        chosen, reason, ranked_cands = self.selector.select_next_query(
            session.state,
            policy=session.policy,
            architecture=session.architecture,
            turn=session.turn,
            max_turns=session.max_turns,
            enforce_stopping=True,
        )

        # Attach candidate EIG ranking to the latest trace entry
        if session.trace and ranked_cands:
            session.trace[-1]["candidates_preview"] = [
                {
                    "qid": q.qid,
                    "kind": q.kind,
                    "label": (
                        "Target Domain"
                        if q.kind == "domain"
                        else q.target.replace("_", " ").title()
                        if q.kind == "attribute"
                        else self.catalog.concept_map[q.target]["label"]
                    ),
                    "eig": round(q.eig, 4),
                    "risk_bonus": round(q.risk_bonus, 4),
                    "score": round(q.score, 4),
                    "expected_entropy": round(q.expected_entropy, 4),
                }
                for q in ranked_cands[:6]
            ]

        if chosen is None:
            session.done = True
            session.pending_query = None
            session.stop_reason = reason
            return self._finalize(session)

        q_payload = build_question_payload(
            self.catalog, chosen, session.state, session.turn, recs
        )
        q_payload["selection_reason"] = reason
        session.pending_query = q_payload
        session.messages.append(
            {
                "role": "assistant",
                "turn": session.turn,
                "text": q_payload["text"],
                "question": q_payload,
            }
        )
        return self.serialize_session(session)

    def _finalize(self, session: Session) -> dict:
        recs = self.recommender.rank_courses(session.state, session.architecture, top_k=8)
        unc = self.selector.quantify_uncertainty(session.state, session.architecture)
        summary = build_final_summary(
            self.catalog,
            recs,
            session.stop_reason or "completed",
            session.initial_entropy,
            unc["entropy_bits"],
            session.turn,
        )
        session.messages.append(
            {
                "role": "assistant",
                "turn": session.turn,
                "text": summary,
                "is_final": True,
            }
        )
        return self.serialize_session(session)

    def serialize_session(self, session: Session) -> dict:
        recs = self.recommender.rank_courses(session.state, session.architecture, top_k=8)
        unc = self.selector.quantify_uncertainty(session.state, session.architecture)
        return {
            "session_id": session.session_id,
            "policy": session.policy,
            "architecture": session.architecture,
            "turn": session.turn,
            "max_turns": session.max_turns,
            "done": session.done,
            "stop_reason": session.stop_reason,
            "uncertainty": unc,
            "initial_entropy": round(session.initial_entropy, 4),
            "pending_query": session.pending_query,
            "messages": session.messages,
            "recommendations": recs,
            "belief_state": {
                "domain_probs": {
                    d: round(session.state.domain_probs.get(d, 0.0), 4)
                    for d in self.catalog.domain_ids
                },
                "attr_probs": {
                    a: {v: round(p, 4) for v, p in dist.items()}
                    for a, dist in session.state.attr_probs.items()
                },
                "confirmed_known": sorted(session.state.confirmed_known),
                "confirmed_unknown": sorted(session.state.confirmed_unknown),
                "mastery": {k: round(v, 3) for k, v in session.state.mastery.items()},
            },
            "trace": session.trace,
            "extraction_log": session.extraction_log,
        }
