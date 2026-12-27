"""End-to-end smoke test for the EduAL-KG FastAPI server and closed-loop active learning."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from fastapi.testclient import TestClient
from api import app


def main() -> None:
    client = TestClient(app)
    assert client.get("/api/health").status_code == 200
    cat = client.get("/api/catalog").json()
    assert len(cat["courses"]) == 60
    assert len(cat["graph"]["nodes"]) == 42
    assert len(client.get("/api/personas").json()) == 6
    assert client.get("/api/results").status_code == 200

    # Test exact proposal prompt
    r0 = client.post(
        "/api/session/start",
        json={
            "initial_prompt": "I want to learn data engineering; I know basic Python, but no SQL.",
            "policy": "al_eig",
            "architecture": "hybrid",
            "max_turns": 5,
        },
    )
    assert r0.status_code == 200, r0.text
    s = r0.json()
    assert "python" in s["belief_state"]["confirmed_known"], s["belief_state"]
    assert "sql" in s["belief_state"]["confirmed_unknown"], s["belief_state"]
    print(
        f"Turn 0: H={s['uncertainty']['entropy_bits']:.3f} bits | "
        f"Pool={s['uncertainty']['effective_pool']:.1f} | "
        f"Next={s['pending_query']['qid']} (EIG={s['pending_query']['eig']:.3f}) | "
        f"Top1={s['recommendations'][0]['title']}"
    )

    # Answer 3 turns dynamically
    sid = s["session_id"]
    for _ in range(3):
        if s["done"] or not s["pending_query"]:
            break
        q = s["pending_query"]
        ans = q["options"][0]["value"]
        r = client.post(f"/api/session/{sid}/answer", json={"qid": q["qid"], "answer": ans})
        assert r.status_code == 200, r.text
        s = r.json()
        print(
            f"Turn {s['turn']}: H={s['uncertainty']['entropy_bits']:.3f} bits | "
            f"Top1={s['recommendations'][0]['title']} (Risk={s['recommendations'][0]['prereq_report']['risk_level']}) | "
            f"Done={s['done']}"
        )

    # Test free-text update & graph overlay
    g = client.get(f"/api/session/{sid}/graph")
    assert g.status_code == 200
    assert len(g.json()["nodes"]) == 42
    print("ALL API SMOKE TESTS PASSED!")


if __name__ == "__main__":
    main()
