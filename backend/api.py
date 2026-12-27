"""FastAPI backend for EduAL-KG: Active Learning Conversational Educational Recommender."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from engine.active_learning import Policy
from engine.knowledge_graph import get_catalog
from engine.recommenders import Architecture
from engine.session_store import SessionManager

DATA_DIR = Path(__file__).resolve().parent / "data"
RESULTS_PATH = Path(__file__).resolve().parent / "experiments" / "results" / "benchmark_results.json"
PERSONAS_PATH = DATA_DIR / "learner_personas.json"

app = FastAPI(
    title="EduAL-KG Research API",
    description="Active Learning for Conversational Educational Recommender Systems (Cold-Start Benchmark & Live Loop)",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

catalog = get_catalog()
session_manager = SessionManager(catalog)


class StartSessionRequest(BaseModel):
    initial_prompt: str = Field(..., min_length=2, max_length=1000)
    policy: Policy = "al_peig"
    architecture: Architecture = "hybrid"
    max_turns: int = Field(default=6, ge=0, le=10)


class AnswerTurnRequest(BaseModel):
    qid: Optional[str] = None
    answer: Optional[str] = None
    free_text: Optional[str] = None
    force_stop: bool = False


@app.get("/api/health")
def health() -> dict:
    return {
        "status": "ok",
        "courses": len(catalog.courses),
        "concepts": len(catalog.concept_ids),
        "domains": len(catalog.domain_ids),
        "benchmark_ready": RESULTS_PATH.exists(),
    }


@app.get("/api/catalog")
def get_catalog_data() -> dict:
    return {
        "metadata": catalog.metadata,
        "domains": catalog.domains,
        "attributes": catalog.attributes,
        "courses": catalog.courses,
        "graph": catalog.export_graph_payload(),
    }


@app.get("/api/personas")
def get_personas() -> list:
    if not PERSONAS_PATH.exists():
        return []
    with open(PERSONAS_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


@app.post("/api/session/start")
def start_session(req: StartSessionRequest) -> dict:
    return session_manager.start_session(
        initial_prompt=req.initial_prompt,
        policy=req.policy,
        architecture=req.architecture,
        max_turns=req.max_turns,
    )


@app.post("/api/session/{session_id}/answer")
def answer_turn(session_id: str, req: AnswerTurnRequest) -> dict:
    try:
        return session_manager.answer_turn(
            session_id=session_id,
            qid=req.qid,
            answer=req.answer,
            free_text=req.free_text,
            force_stop=req.force_stop,
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/session/{session_id}")
def get_session(session_id: str) -> dict:
    session = session_manager.sessions.get(session_id)
    if not session:
        raise HTTPException(status_code=404, detail=f"Unknown session_id: {session_id}")
    return session_manager.serialize_session(session)


@app.get("/api/session/{session_id}/graph")
def get_session_graph(session_id: str) -> dict:
    session = session_manager.sessions.get(session_id)
    if not session:
        raise HTTPException(status_code=404, detail=f"Unknown session_id: {session_id}")
    return catalog.export_graph_payload(mastery=session.state.mastery)


@app.get("/api/results")
def get_benchmark_results() -> dict:
    if not RESULTS_PATH.exists():
        raise HTTPException(
            status_code=404,
            detail="Benchmark results not generated yet. Run backend/experiments/run_benchmark.py first.",
        )
    with open(RESULTS_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("api:app", host="127.0.0.1", port=8000, reload=False)
