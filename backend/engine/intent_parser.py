"""Intent extraction & natural-language state parser (deterministic NLP + optional LLM adapter)."""

from __future__ import annotations

import json
import os
import re
from typing import Dict, List, Tuple

import httpx

from .knowledge_graph import KnowledgeCatalog
from .recommenders import BeliefState

# Rich synonym lexicon mapping free text to canonical concept/domain/attribute IDs
DOMAIN_KEYWORDS: Dict[str, List[str]] = {
    "data_engineering": ["data engineering", "data engineer", "etl", "elt", "airflow", "pipeline", "data warehouse", "dbt", "spark", "pyspark", "kafka", "streaming", "lakehouse", "big data"],
    "data_science": ["data science", "data scientist", "machine learning", "ml ", "scikit", "recommender", "recommendation", "recsys", "causal", "tabular", "xgboost", "analytics", "statistics", "predictive"],
    "ai_nlp": ["deep learning", "neural network", "pytorch", "nlp", "natural language", "llm", "llms", "rag", "agent", "agentic", "transformer", "hugging face", "generative ai", "computer vision", "gpt", "ai "],
    "software_eng": ["software engineering", "software engineer", "web dev", "web development", "full-stack", "fullstack", "frontend", "react", "typescript", "backend", "api", "fastapi", "node", "microservice", "system design"],
    "cloud_devops": ["cloud", "devops", "aws", "gcp", "azure", "kubernetes", "k8s", "docker", "container", "terraform", "ci/cd", "cicd", "mlops", "sre", "gitops", "platform engineering"],
    "cybersecurity": ["cybersecurity", "cyber security", "security", "hacking", "ethical hacking", "pentest", "penetration", "owasp", "soc", "siem", "firewall", "cryptography", "infosec", "zero trust", "red team", "incident response"],
}

CONCEPT_KEYWORDS: Dict[str, List[str]] = {
    "math_basics": ["math", "maths", "mathematics", "algebra", "quantitative"],
    "discrete_math": ["discrete math", "logic", "combinatorics", "graph theory"],
    "programming_basics": ["coding", "programming", "programmer", "developer"],
    "linux_cli": ["linux", "bash", "shell", "command line", "cli", "ubuntu"],
    "networking_basics": ["networking", "tcp/ip", "dns", "routing", "network basics"],
    "computer_arch": ["computer architecture", "operating system", "os internals", "cpu", "memory"],
    "python": ["python", "py "],
    "javascript": ["javascript", "js ", "typescript", "ts ", "es6", "node.js", "nodejs"],
    "sql": ["sql", "postgres", "postgresql", "mysql", "relational query", "joins"],
    "linear_algebra": ["linear algebra", "matrices", "matrix", "eigenvalue", "svd", "vectors"],
    "probability_stats": ["probability", "statistics", "stats", "bayes", "statistical", "distributions"],
    "calculus": ["calculus", "derivative", "gradient", "chain rule", "multivariable"],
    "data_structures": ["data structures", "algorithms", "dsa", "leetcode", "big-o", "hash map"],
    "git_vcs": ["git", "github", "version control"],
    "http_web": ["http", "rest", "web protocol", "cors", "tls"],
    "pandas_numpy": ["pandas", "numpy", "dataframe", "data wrangling"],
    "data_viz": ["data visualization", "matplotlib", "seaborn", "plotly", "dashboard"],
    "databases_design": ["database design", "normalization", "er model", "acid", "nosql"],
    "etl_pipelines": ["etl", "airflow", "data pipeline"],
    "ml_fundamentals": ["machine learning", "ml fundamentals", "scikit-learn", "regression", "classification", "random forest"],
    "optimization": ["optimization", "convex", "gradient descent"],
    "react_frontend": ["react", "frontend framework", "next.js", "hooks"],
    "backend_apis": ["backend", "rest api", "fastapi", "graphql", "api development", "django", "flask"],
    "docker": ["docker", "container", "dockerfile"],
    "os_security": ["os security", "hardening", "selinux", "endpoint security"],
    "cryptography": ["cryptography", "encryption", "aes", "rsa", "pki"],
    "deep_learning": ["deep learning", "pytorch", "tensorflow", "cnn", "rnn", "transformer", "neural net"],
    "nlp": ["nlp", "natural language processing", "bert", "tokenization", "embeddings"],
    "recsys": ["recommender system", "recommendation system", "collaborative filtering", "recsys"],
    "data_warehousing": ["data warehouse", "data warehousing", "snowflake", "bigquery", "dbt", "star schema"],
    "distributed_systems": ["spark", "pyspark", "distributed computing", "mapreduce", "hadoop"],
    "kubernetes": ["kubernetes", "k8s", "helm", "pods"],
    "cloud_aws": ["aws", "gcp", "azure", "cloud architecture", "vpc", "iam"],
    "ci_cd": ["ci/cd", "cicd", "terraform", "github actions", "iac"],
    "network_defense": ["firewall", "ids", "ips", "vpn", "network defense"],
    "ethical_hacking": ["ethical hacking", "pentesting", "penetration testing", "owasp", "burp suite"],
    "system_design": ["system design", "sharding", "load balancing", "cap theorem"],
    "testing_qa": ["tdd", "unit testing", "automated testing", "pytest", "observability"],
    "llms_agents": ["llm", "rag", "agentic", "langchain", "fine-tuning"],
    "mlops": ["mlops", "mlflow", "model deployment", "feature store"],
    "streaming_kafka": ["kafka", "flink", "streaming", "event-driven"],
    "security_ops": ["siem", "soc", "incident response", "splunk", "mitre"],
}

ATTR_KEYWORDS: Dict[str, Dict[str, List[str]]] = {
    "difficulty": {
        "beginner": ["beginner", "starter", "from scratch", "zero experience", "intro", "foundations", "entry level", "new to", "basic"],
        "intermediate": ["intermediate", "mid-level", "practical", "applied", "next step"],
        "advanced": ["advanced", "expert", "deep dive", "production", "master", "research", "specialize", "senior"],
    },
    "duration_tier": {
        "short": ["short", "quick", "fast", "brief", "under 15", "weekend", "crash course", "rapid"],
        "medium": ["medium", "moderate", "few weeks", "balanced length", "20-30"],
        "long": ["long", "comprehensive", "bootcamp", "in-depth", "complete track", "thorough"],
    },
    "format": {
        "project_based": ["project", "hands-on", "hands on", "practical", "build", "lab", "portfolio", "coding"],
        "theory_focused": ["theory", "theoretical", "math", "rigorous", "proof", "academic", "formal", "deep dive"],
        "balanced": ["balanced", "mix of", "both theory and practice"],
    },
    "pace": {
        "self_paced": ["self-paced", "self paced", "flexible", "own pace", "async", "asynchronous"],
        "cohort_guided": ["cohort", "guided", "structured", "mentored", "deadlines", "schedule", "live"],
    },
}

NEGATION_PATTERNS = [
    r"\bno\s+",
    r"\bnot\s+",
    r"\bdon'?t\s+know\s+",
    r"\bdo\s+not\s+know\s+",
    r"\bnever\s+(?:used|learned|studied)\s+",
    r"\bzero\s+",
    r"\bwithout\s+",
    r"\blittle\s+to\s+no\s+",
    r"\bno\s+experience\s+(?:with|in)\s+",
    r"\bunfamiliar\s+with\s+",
    r"\bweak\s+(?:in|at)\s+",
]

STRONG_PATTERNS = [
    r"\bstrong\s+",
    r"\bexperienced\s+(?:in|with)\s+",
    r"\bgood\s+(?:at|with|in)\s+",
    r"\bproficient\s+(?:in|with)\s+",
    r"\bcomfortable\s+(?:with|in)\s+",
    r"\badvanced\s+",
    r"\bfluent\s+(?:in|with)\s+",
    r"\bwell\b",
]

BASIC_PATTERNS = [
    r"\bbasic\s+",
    r"\bsome\s+",
    r"\bbeginner\s+",
    r"\blittle\s+",
    r"\ba\s+bit\s+of\s+",
    r"\bintroductory\s+",
    r"\bfamiliar\s+with\s+",
]


def _check_polarity(text: str, start: int, end: int) -> str:
    """Detect whether a skill mention is negated, basic, strong, or neutral/positive."""
    # Look primarily at the clause window immediately preceding the mention
    left_full = text[max(0, start - 48) : start]
    # Split on clause boundaries so "I know Python, but no SQL" isolates SQL cleanly
    clauses = re.split(r"[,;.]|\bbut\b|\bhowever\b|\byet\b|\band\b", left_full)
    clause = clauses[-1] if clauses else left_full
    right = text[end : min(len(text), end + 20)]

    for pat in NEGATION_PATTERNS:
        if re.search(pat, clause):
            return "no"
    for pat in STRONG_PATTERNS:
        if re.search(pat, clause) or re.search(r"^\s*(?:well|fluently|solidly)\b", right):
            return "strong"
    for pat in BASIC_PATTERNS:
        if re.search(pat, clause):
            return "basic"
    # If preceded by "want to learn/build/master", it's a GOAL, not a known skill!
    if re.search(r"\b(?:want|would like|looking|hoping|learn|study|build|master|into|move into|specialize in)\b", clause):
        return "goal"
    if re.search(r"\b(?:know|use|used|worked with|have|studied|familiar)\b", clause):
        return "yes"
    return "goal"


def extract_intent(
    catalog: KnowledgeCatalog,
    text: str,
    state: BeliefState,
    use_graph: bool = True,
) -> Tuple[BeliefState, dict]:
    """Parse free-text learner input into structured belief updates + extraction audit."""
    nxt = state.copy()
    low = f" {text.lower()} "
    nxt.query_text = f"{nxt.query_text} {text}".strip()

    extracted = {
        "domains": [],
        "known_concepts": [],
        "unknown_concepts": [],
        "goal_concepts": [],
        "attributes": {},
        "parser_mode": "deterministic_nlp",
    }

    # 1. Domain extraction (soft distribution sharpening rather than blind hard lock when ambiguous)
    domain_hits: Dict[str, int] = {}
    for dom_id, kws in DOMAIN_KEYWORDS.items():
        hits = sum(1 for kw in kws if kw in low)
        if hits > 0:
            domain_hits[dom_id] = hits

    if domain_hits:
        extracted["domains"] = sorted(domain_hits.keys(), key=lambda d: -domain_hits[d])
        if len(domain_hits) == 1:
            top_dom = extracted["domains"][0]
            nxt.confirmed_domain = top_dom
            n = len(catalog.domain_ids)
            conf = 0.80 if max(domain_hits.values()) >= 1 else 0.65
            rem = (1.0 - conf) / max(n - 1, 1)
            nxt.domain_probs = {d: (conf if d == top_dom else rem) for d in catalog.domain_ids}
        else:
            # Ambiguous multi-domain mention! Split probability mass among mentioned domains
            total = sum(domain_hits.values())
            mass = 0.84
            n_other = max(len(catalog.domain_ids) - len(domain_hits), 1)
            nxt.domain_probs = {
                d: (mass * (domain_hits[d] / total) if d in domain_hits else (1.0 - mass) / n_other)
                for d in catalog.domain_ids
            }

    # 2. Concept mastery / gap extraction with clause-level negation & goal detection
    for cid, kws in CONCEPT_KEYWORDS.items():
        for kw in kws:
            m = re.search(rf"(?<![a-z0-9]){re.escape(kw.strip())}(?![a-z0-9])", low)
            if not m:
                continue
            pol = _check_polarity(low, m.start(), m.end())
            if pol == "no":
                nxt.confirmed_unknown.add(cid)
                nxt.asked_queries.add(f"concept:{cid}")
                nxt.mastery = catalog.propagate_mastery(
                    nxt.mastery, cid, knows=False, confidence=0.92, use_graph=use_graph
                )
                extracted["unknown_concepts"].append(cid)
            elif pol == "strong":
                nxt.confirmed_known.add(cid)
                nxt.asked_queries.add(f"concept:{cid}")
                nxt.mastery = catalog.propagate_mastery(
                    nxt.mastery, cid, knows=True, confidence=0.93, use_graph=use_graph
                )
                extracted["known_concepts"].append(cid)
            elif pol == "yes":
                nxt.confirmed_known.add(cid)
                nxt.asked_queries.add(f"concept:{cid}")
                nxt.mastery = catalog.propagate_mastery(
                    nxt.mastery, cid, knows=True, confidence=0.84, use_graph=use_graph
                )
                extracted["known_concepts"].append(cid)
            elif pol == "basic":
                nxt.confirmed_known.add(cid)
                nxt.asked_queries.add(f"concept:{cid}")
                nxt.mastery = catalog.propagate_mastery(
                    nxt.mastery, cid, knows=True, confidence=0.66, use_graph=use_graph
                )
                extracted["known_concepts"].append(f"{cid} (basic)")
            else:
                extracted["goal_concepts"].append(cid)
                # Slightly raise domain affinity associated with goal concepts
                for course in catalog.courses:
                    if cid in course["taught_concepts"]:
                        dom = course["domain"]
                        nxt.domain_probs[dom] = nxt.domain_probs.get(dom, 0.0) + 0.06
            break

    # Renormalize domain probabilities
    d_sum = sum(nxt.domain_probs.values())
    if d_sum > 0:
        nxt.domain_probs = {d: v / d_sum for d, v in nxt.domain_probs.items()}

    # 3. Attribute constraint extraction (skip difficulty if only tied to "basic python")
    for attr, val_map in ATTR_KEYWORDS.items():
        for val, kws in val_map.items():
            matched = False
            for kw in kws:
                if attr == "difficulty" and kw == "basic":
                    # Avoid falsely locking course difficulty when learner says "basic Python"
                    continue
                if kw in low:
                    matched = True
                    break
            if matched:
                nxt.confirmed_attrs[attr] = val
                vals = catalog.attributes[attr]
                conf = 0.86
                rem = (1.0 - conf) / max(len(vals) - 1, 1)
                nxt.attr_probs[attr] = {v: (conf if v == val else rem) for v in vals}
                extracted["attributes"][attr] = val
                break

    return nxt, extracted


async def maybe_llm_parse_intent(text: str, catalog: KnowledgeCatalog) -> dict | None:
    """Optional Gemini REST API hook when GEMINI_API_KEY is configured in environment."""
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        return None
    prompt = (
        "Extract structured educational profile fields as STRICT JSON with keys: "
        "domain (one of " + ", ".join(catalog.domain_ids) + " or null), "
        "known_concepts (list from " + ", ".join(catalog.concept_ids) + "), "
        "unknown_concepts (list), "
        "difficulty (beginner|intermediate|advanced|null), "
        "duration_tier (short|medium|long|null), "
        "format (project_based|theory_focused|balanced|null), "
        "pace (self_paced|cohort_guided|null).\n"
        f"Learner utterance: {text}"
    )
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={api_key}"
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.post(
                url,
                json={
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {"responseMimeType": "application/json", "temperature": 0.1},
                },
            )
            resp.raise_for_status()
            data = resp.json()
            raw_json = data["candidates"][0]["content"]["parts"][0]["text"]
            return json.loads(raw_json)
    except Exception:
        return None
