# Project Summary Report — EduAL-KG (RQ2 Focus)

**Authors:** Mohati Ahmed & En-naqadi Anas  
**Affiliation:** Cadi Ayyad University, Marrakech, Morocco  
**Repository:** https://github.com/ahmedmoha92/active-learning-course-recsys  
**Scope:** Strictly **Research Question 2 (RQ2)** — *How strongly does proactive pedagogical querying improve ranking metrics (`NDCG@5`, `NDCG@10`, `MRR`, `Hit@K`, `Utility Ratio`) when interaction history is completely empty, and how robust is it to learner self-report noise?*  
*(Note: The earlier multi-RQ version covering RQ1, RQ2, and RQ3 is preserved locally in `backup_all_rqs/`.)*

---

## 1. Interactive Web Application

**EduAL-KG** is a full-stack conversational educational recommender built to run **100% locally with zero external API keys**. It decouples natural-language orchestration from a deterministic Bayesian and information-theoretic scoring engine.

### Architecture
- **Backend (`FastAPI` + `NumPy` + `scikit-learn`):**
  - Endpoints: `/api/session/start`, `/api/session/{id}/answer`, `/api/catalog`, `/api/personas`, `/api/results`.
  - Implements clause-aware intent & negation extraction, asymmetric prerequisite-DAG belief propagation, hybrid utility scoring, Boltzmann posterior probabilities, and vectorized exact **Expected Information Gain (EIG)** lookahead (executes in milliseconds per turn).
  - Supports an optional Gemini phrasing adapter while preserving deterministic reproducibility offline.
- **Frontend (`React` + `TypeScript` + `Vite` + `Recharts`):**
  1. **Live Recommender:** Enter a cold-start prompt or pick a persona; inspect live **Shannon entropy**, effective pool size, per-turn **EIG candidate rankings**, prerequisite gap badges, and automatic **bridge-course** suggestions.
  2. **Prerequisite DAG Explorer:** Interactive visualization of all **42 curriculum concepts** across **5 depth tiers** (71 edges), color-coded by live learner mastery beliefs.
  3. **RQ2 Evaluation Lab:** Renders live Monte Carlo benchmark charts, noise robustness curves, and paired Wilcoxon tests directly from `backend/experiments/results/benchmark_results.json`.
  4. **Methodology View:** Concise summary of all core equations and prior-work positioning.

### How to Run
```powershell
.\start_app.ps1
```
Then open `http://localhost:5173`.

---

## 2. Research Article (IEEE TLT Journal Template)

- **File:** `article/main.pdf` (7 pages, compiled cleanly from `article/main.tex` & `references.bib`).
- **Target Journal Format:** *IEEE Transactions on Learning Technologies* (`\documentclass[journal]{IEEEtran}`).
- **Structure (aligned with professor's guidelines):**
  1. **Title, Authors & Affiliations** — Centered `Mohati Ahmed and En-naqadi Anas`, Cadi Ayyad University footnote.
  2. **Abstract & Keywords** — Strictly RQ2.
  3. **I. Introduction** — Context, problem statement, RQ2 objective, contributions, and paper organization.
  4. **II. Related Work** — Conversational RecSys, active learning / Bayesian querying, educational knowledge graphs + positioning table.
  5. **III. Proposed Approach (Methodology)** — Belief state, intent extraction, DAG belief propagation, hybrid scorer, exact EIG / PEIG, Algorithm 1, and experimental protocol.
  6. **IV. Evaluation, Results, and Discussion** — Main RQ2 evaluation, paired Wilcoxon tests, query-budget curves, noise robustness ablation (`0%–25%`), and structured comparison against cited state-of-the-art works (CRM, EAR/CPR, QSBPS, Zero-Shot LLM).
  7. **V. Implementation** — System architecture + 3 embedded screenshots (`Live Recommender`, `Prerequisite DAG Explorer`, `RQ2 Evaluation Lab`).
  8. **VI. Conclusion and Perspectives** — Key findings, limitations, and future work (MOOCCubeX scale, asymmetric overconfidence noise / micro-quizzes, human user study).
  9. **References** — 15 verified IEEE bibliography entries.
  10. **Appendix** — Complete reproducibility & hyperparameter table.

---

## 3. Key Empirical Results (RQ2)

**Benchmark:** `EduPath-KG` (modeled on MOOCCubeX prerequisite DAG topology & ITM-Rec multi-criteria attributes) — **60 courses**, **42 concepts**, **6 domains**, **N = 150** cold-start learners (seed `2026`), budget **T = 6** turns, default self-report noise **5%**.

### Main Policy Comparison (Hybrid Engine, T = 6, 5% Noise)
| Policy | NDCG@5 | NDCG@10 | MRR | Hit@1 | Hit@3 | Hit@5 | U-Ratio |
|---|---:|---:|---:|---:|---:|---:|---:|
| Passive (0 turns) | 0.3456 | 0.4237 | 0.2784 | 0.120 | 0.313 | 0.460 | 0.656 |
| Random | 0.4571 | 0.5319 | 0.3610 | 0.173 | 0.467 | 0.607 | 0.752 |
| Static Onboarding | 0.7627 | 0.8306 | 0.5535 | 0.327 | 0.740 | **0.893** | 0.890 |
| Greedy LLM Heuristic | 0.7159 | 0.8041 | 0.5873 | 0.420 | 0.693 | 0.833 | 0.913 |
| **AL-EIG (Ours, λ = 0)** | **0.7642** | **0.8414** | **0.6443** | **0.467** | **0.800** | 0.860 | **0.924** |
| AL-PEIG (λ = 0.32) | 0.6998 | 0.7932 | 0.5666 | 0.373 | 0.693 | 0.807 | 0.908 |

### Headline Findings
- **Vs. Passive:** `NDCG@5` **+121.1%** ($p = 5.1 \times 10^{-21}$, $d = 1.205$), `NDCG@10` **+98.6%**, `MRR` **+131.4%** ($p = 2.7 \times 10^{-15}$), strict `Hit@1` **0.120 → 0.467**, `U-Ratio` **0.656 → 0.924**.
- **Vs. Active Baselines (Targeted Gains):** Against Static Onboarding (which matches `NDCG@5`, $p = 0.822$, and has higher `Hit@5`), AL-EIG wins significantly on strict `Hit@1` (`+14.0 pp`, $p = 0.0092$) and `U-Ratio` (`+0.0342`, $p = 0.0020$). Against Greedy LLM, AL-EIG improves `NDCG@5` (`+0.0483`, $p = 0.0260$), with smaller non-significant edges on `MRR` and `Hit@1`.
- **AL-PEIG finding:** Over-weighting risk ($\lambda = 0.32$) hurts ranking quality (`−0.0644` NDCG@5 vs. AL-EIG) because it probes concepts before disambiguating the learner's target domain.
- **Noise robustness (`N = 100`, `T = 6`):** AL-EIG leads from **0%** noise (`NDCG@5 = 0.813`, `MRR = 0.697`, `Hit@1 = 0.520`) through **15%** noise (`NDCG@5 = 0.693`, `MRR = 0.606`, `Hit@1 = 0.440`), while Static slightly edges `NDCG@5` at extreme **25%** noise (`0.615` vs. `0.608`).

---

## 4. Reproducibility & Deliverables
- **Benchmark:** `backend\experiments\run_benchmark.py` (runtime ~126s)
- **Figures:** `backend\experiments\generate_figures.py` → `article\figures\*.pdf/.png`
- **Article:** `article\main.pdf` (7 pages, 1.67 MB)
- **Presentation:** `presentation\slides_10min.md` (12 slides, 10-min script)
- **GitHub:** https://github.com/ahmedmoha92/active-learning-course-recsys
