# EduAL-KG (RQ2) — 10-Minute Presentation Script & Slide Deck

**Authors:** Mohati Ahmed & En-naqadi Anas  
**Institution:** Cadi Ayyad University, Marrakech, Morocco  
**Target Duration:** 10 minutes (12 slides, ~40–60 sec/slide) + Q&A  
**Focus:** Strictly **RQ2** — Cold-start recommendation quality & robustness to learner self-report noise  

---

## Run-of-Show Timing

| Slide | Title | Time | Duration | Speaker |
|---|---|---:|---:|---|
| 1 | Title & Team | 0:00–0:30 | 0:30 | Mohati Ahmed |
| 2 | Context & The Cold-Start Problem | 0:30–1:20 | 0:50 | Mohati Ahmed |
| 3 | Research Question (RQ2) & Objectives | 1:20–2:00 | 0:40 | Mohati Ahmed |
| 4 | Positioning vs. Related Work | 2:00–2:50 | 0:50 | Mohati Ahmed |
| 5 | EduAL-KG Architecture (4-Stage Loop) | 2:50–3:50 | 1:00 | Mohati Ahmed |
| 6 | Core Math: Hybrid Score & Exact EIG | 3:50–4:50 | 1:00 | En-naqadi Anas |
| 7 | Experimental Setup (EduPath-KG) | 4:50–5:35 | 0:45 | En-naqadi Anas |
| 8 | RQ2 Main Results (Table & Bar Chart) | 5:35–6:45 | 1:10 | En-naqadi Anas |
| 9 | Query Budget Curves & AL-PEIG Lesson | 6:45–7:35 | 0:50 | En-naqadi Anas |
| 10 | Self-Report Noise Robustness (0–25%) | 7:35–8:30 | 0:55 | En-naqadi Anas |
| 11 | Live Web App Demo / Screenshots | 8:30–9:25 | 0:55 | Mohati Ahmed |
| 12 | Conclusion, Limitations & Perspectives | 9:25–10:00 | 0:35 | Both |

---

## Slide 1 — Title & Team (`0:00–0:30`)
**On Slide:**
- **Proactive Pedagogical Querying for Cold-Start Educational Recommendation**
- *Ranking Quality and Robustness to Self-Report Noise (RQ2)*
- **EduAL-KG** · Recommender Systems Module
- **Mohati Ahmed** & **En-naqadi Anas** — Cadi Ayyad University, Marrakech
- GitHub: `github.com/ahmedmoha92/active-learning-course-recsys`

**Speaker Notes:**
> Good morning/afternoon everyone. I'm Mohati Ahmed, presenting with En-naqadi Anas. Our project, **EduAL-KG**, studies how proactive active-learning questioning solves the complete cold-start problem in educational course recommendation — strictly focused on **RQ2**: ranking quality and robustness to learner self-report noise.

---

## Slide 2 — Context & The Cold-Start Problem (`0:30–1:20`)
**On Slide:**
- Digital education bottleneck: **curriculum navigation**, not content scarcity
- Unlike e-commerce, courses have **strict prerequisites**
  - Recommending *Spark* or *LLM Alignment* without SQL/Python causes drop-out
- **Complete cold-start** = zero history, ambiguous opening prompt:
  - *"I want to learn data engineering; I know basic Python, but no SQL."*
- Two failing paradigms:
  - **Passive RecSys:** guesses blindly from sparse initial text
  - **Zero-Shot LLM:** fluent chat, but **no formal criterion** for *what* to ask

**Speaker Notes:**
> On MOOC platforms, the problem isn't finding courses — it's picking the right one for a learner's actual level. Unlike movies, education has hard prerequisite chains. When a new learner arrives with zero history and a vague prompt, passive recommenders guess blindly, while standalone LLMs ask heuristic questions with no mathematical guarantee that the question actually reduces uncertainty.

---

## Slide 3 — Research Question (RQ2) & Contributions (`1:20–2:00`)
**On Slide:**
- **RQ2:** *How strongly does proactive pedagogical querying improve ranking metrics (`NDCG@5`, `NDCG@10`, `MRR`, `Hit@K`, `Utility Ratio`) when interaction history is completely empty, and how robust is it to learner self-report noise?*
- **4 Contributions:**
  1. **EduAL-KG** closed-loop recommender (Intent + DAG + Exact EIG)
  2. Controlled cold-start benchmark ($N=150$, 6 policies, Wilcoxon tests)
  3. Self-report slip/guess noise ablation ($\eta \in \{0\%, 5\%, 8\%, 15\%, 25\%\}$)
  4. Full-stack interactive web app (`FastAPI` + `React/TypeScript`)

**Speaker Notes:**
> To evaluate RQ2 cleanly, we hold the underlying hybrid scoring engine constant and vary only **two things**: the query selection policy and the learner self-report noise rate $\eta$.

---

## Slide 4 — Positioning vs. Related Work (`2:00–2:50`)
**On Slide:**
- Comparison Table:
  - **Static RecSys (CF/MF):** Passive · No EIG · Rarely DAG · No noise eval
  - **CRM (Sun & Zhang, 2018):** Active (RL) · Implicit EIG · Needs warm logs
  - **EAR / CPR (Lei et al., 2020):** Active (RL + KG) · Needs historical graph
  - **QSBPS (Zou & Kanoulas, 2019):** Exact Bayesian entropy · No DAG
  - **Zero-Shot LLM (He et al., 2023):** Heuristic · No formal EIG
  - **EduAL-KG (Ours):** **Closed-loop · Exact EIG · DAG propagation · 0–25% noise**

**Speaker Notes:**
> RL-based conversational recommenders like CRM, EAR, and CPR require historical logs to train their dialogue policy. QSBPS introduced Bayesian entropy querying for product search, but without prerequisite dependencies. EduAL-KG extends exact Expected Information Gain to a prerequisite DAG and works from turn zero with **zero training logs**.

---

## Slide 5 — EduAL-KG Architecture (`2:50–3:50`)
**On Slide:**
- **4-Stage Closed Loop** (separating LLM language from deterministic math):
  1. **Intent Extraction:** clause-level negation (*"basic Python, **no** SQL"*) → belief state $b_t$
  2. **Hybrid Pedagogical Scoring:** readiness + ZPD novelty + domain + attributes + TF-IDF
  3. **Active Query Selection (Exact EIG):** pick the single highest-value missing probe
  4. **Dialogue & DAG Propagation:** update ancestors (`yes`) / descendants (`no`) asymmetrically
- **Key idea:** confirming *no SQL* automatically lowers downstream beliefs for *Databases*, *ETL*, and *Data Warehousing*.

**Speaker Notes:**
> Our design deliberately decouples language from decision-making. Every user answer updates a structured belief state $b_t$. Because concepts sit in a directed prerequisite DAG, answering one question propagates logically upward if known, or downward if unknown — giving us much more signal per turn.

---

## Slide 6 — Core Math: Hybrid Score & Exact EIG (`3:50–4:50`)
**On Slide:**
- **Hybrid Utility** (held fixed across all RQ2 policies):
  $$U_{\mathrm{hyb}} = 0.30 R + 0.16 Z + 0.24 D + 0.14 A + 0.12 S + 0.04 Q$$
- **Boltzmann Posterior** ($\tau = 0.14$):
  $$P_t(c \mid b_t) \propto \exp\big(U_{\mathrm{hyb}}(c \mid b_t)/\tau\big)$$
- **Exact Expected Information Gain (AL-EIG):**
  $$\mathrm{EIG}(q; b_t) = H(P_t) - \sum_{y \in \mathcal{Y}_q} P(y \mid b_t, q)\, H\!\big(P_{t+1}(\cdot \mid b_t \oplus (q,y))\big)$$
- **Risk-Weighted Variant (AL-PEIG):** $\mathrm{PEIG} = \mathrm{EIG} + \lambda\,\Delta\mathrm{Risk}$ ($\lambda=0.32$)

**Speaker Notes:**
> Hand-off to En-naqadi Anas. The hybrid score balances prerequisite readiness (blending mean and minimum prerequisite mastery so a single missing bottleneck hurts), ZPD novelty, domain, attributes, and TF-IDF similarity. We convert utilities into a Boltzmann posterior, measure uncertainty with Shannon entropy, and choose the question maximizing exact expected entropy drop.

---

## Slide 7 — Experimental Setup (`4:50–5:35`)
**On Slide:**
- **EduPath-KG Benchmark** (modeled on MOOCCubeX & ITM-Rec schemas):
  - **60 courses**, **42 concepts**, **6 domains**, **5-tier acyclic DAG**
  - **$N = 150$** cold-start learners (seed `2026`): 42% novice, 38% intermediate, 20% experienced
  - **55%** vague domain-omitted opening prompts
  - **Budget:** $T = 6$ turns · **Default noise:** $\eta = 5\%$ slip/guess
- **6 Policies:** Passive, Random, Static Onboarding, Greedy LLM Heuristic *(hand-crafted rule mimicking an LLM CRS; no live LLM evaluated)*, **AL-EIG ($\lambda=0$)**, AL-PEIG ($\lambda=0.32$)
- **Stats:** 800-sample bootstrap (95% CI) + paired Wilcoxon signed-rank tests

**Speaker Notes:**
> To ensure zero data leakage and full reproducibility, we evaluate 150 simulated cold-start learners whose true mastery is sampled topologically along the DAG. Ground-truth utility heavily penalizes missing hard prerequisites. All code, seeds, and JSON outputs are reproducible offline in ~99 seconds (`PYTHONHASHSEED=0`).

---

## Slide 8 — RQ2 Main Results (`5:35–6:45`)
**Visual:** Embed `article/figures/fig1_rq2_final_metrics.png`  
**On Slide:**
- **AL-EIG vs. Passive ($T=0$ → $T=6$, 5% noise):**
  - `NDCG@5`: `0.3456` → **`0.7635`** (**+120.9%**, $p = 5.4\times 10^{-21}$, $d = 1.201$)
  - `NDCG@10`: `0.4237` → **`0.8406`** (**+98.4%**)
  - `MRR`: `0.2784` → **`0.6556`** (**+135.5%**, $p = 8.3\times 10^{-16}$, $d = 0.863$)
  - Strict `Hit@1`: `0.120` → **`0.493`** · `Hit@3`: `0.313` → **`0.780`**
  - `Utility Ratio`: `0.656` → **`0.928`** (**+0.2726**, $p = 3.6\times 10^{-19}$)
- **Vs. Greedy LLM:** modest advantage on `NDCG@5` (`+0.0480`, uncorrected `p=0.021`); non-significant edges on `MRR`/`Hit@1`
- **Vs. Static Onboarding:** matches `NDCG@5` (`p=0.876`; Static higher `Hit@5`), significantly better on strict **`Hit@1`** (`+16.7 pp`, `p=0.002`), **`MRR`** (`+0.1018`, `p=0.010`), and **`U-Ratio`** (`+0.0381`, `p=0.001`)

**Speaker Notes:**
> This is our core RQ2 result. Just 6 active-learning questions more than double NDCG@5 and MRR compared to passive cold-start, reaching 92.8% of the oracle optimal course's utility. Compared to both a hand-crafted Static Onboarding script and a Greedy LLM heuristic, AL-EIG delivers the strongest top-rank precision.

---

## Slide 9 — Query Budget Curves & AL-PEIG Insight (`6:45–7:35`)
**Visual:** Embed `article/figures/fig2_rq2_ranking_curves.png`  
**On Slide:**
- Steepest jump happens on **Turn 1** for informed active policies
- **AL-EIG** sustains the **highest MRR** through Turn 6
- **Why did AL-PEIG ($\lambda=0.32$) underperform?**
  - Raw $\Delta\mathrm{Risk}$ rivals $\mathrm{EIG}$ in magnitude
  - Queries the **domain first**, just like AL-EIG; afterward, its risk bonus **appears to favor central foundational prerequisites** (e.g., Linux, programming) that are less discriminative — *a hypothesis to verify*
  - Costs `−0.0620` NDCG@5 ($p=0.023$) and `−0.0886` MRR ($p=0.010$)

**Speaker Notes:**
> Looking turn by turn, proactive querying delivers massive gains right away. One interesting negative finding is that AL-PEIG with $\lambda = 0.32$ hurt ranking quality compared to pure AL-EIG. Both policies ask the domain first; the difference appears afterward, where AL-PEIG's risk bonus appears to favor central foundational prerequisites (Linux, programming) that are less discriminative — a hypothesis to verify.

---

## Slide 10 — Robustness to Self-Report Noise (`7:35–8:30`)
**Visual:** Embed `article/figures/fig3_rq2_noise_robustness.png`  
**On Slide:**
- Symmetric slip/guess noise $\eta \in \{0\%, 5\%, 8\%, 15\%, 25\%\}$ ($N=100, T=6$):
  - **0% noise (clean):** AL-EIG **`0.810` NDCG@5 / `0.707` MRR / `0.540` Hit@1**
  - **15% noise (moderate):** AL-EIG **`0.696` NDCG@5 / `0.617` MRR** (`+0.071` NDCG@5 over Static)
  - **25% noise (extreme):** Static slightly edges NDCG@5 (`0.615` vs `0.606`, both `Hit@1 = 0.220`)
- **Takeaway:** AL-EIG is the strongest policy across realistic noise regimes (0–15%).

**Speaker Notes:**
> Real learners sometimes overestimate or underestimate what they know. When we inject up to 15% random slip/guess noise, AL-EIG remains clearly on top on both NDCG@5 and MRR. Only when 1 in 4 answers is completely inverted does rigid static questioning tie it on NDCG@5 — exactly what Bayesian active learning theory predicts.

---

## Slide 11 — Live Prototype & Implementation (`8:30–9:25`)
**Visual:** Show `article/figures/ui_live_recommender.png`, `ui_dag_explorer.png`, `ui_eval_dashboard.png`  
**On Slide:**
- **100% local, zero API keys** (`FastAPI` + `NumPy` + `React` + `TypeScript`)
- Three core views:
  1. **Live Recommender:** real-time entropy gauge, next-query EIG table, prerequisite gap badges & bridge courses
  2. **Prerequisite DAG Explorer:** 42 concepts × 5 tiers colored by live propagated mastery
  3. **RQ2 Evaluation Lab:** renders live charts & Wilcoxon tables directly from `benchmark_results.json`

**Speaker Notes:**
> Hand-off back to Mohati Ahmed. To prove practicality, we built a full-stack web testbed running completely offline. On the left is the live conversational recommender showing entropy and candidate EIG scores at each turn; in the middle is our interactive 42-concept DAG updated live as you answer; and on the right is the RQ2 Evaluation Lab reproducing every figure directly from our benchmark JSON.

---

## Slide 12 — Conclusion, Limitations & Perspectives (`9:25–10:00`)
**On Slide:**
- **RQ2 Answer:** Exact EIG active learning (`AL-EIG`) more than doubles cold-start ranking quality vs. passive (`NDCG@5: +120.9%`, `MRR: +135.5%`, strict `Hit@1: 12.0% → 49.3%`, `U-Ratio: 92.8%`) and leads up to **15%** self-report noise.
- **Limitations:**
  - Simulated catalog (60 courses) vs. full MOOC scale
  - Symmetric noise model (real learners show overconfidence bias)
- **Next Steps:**
  - Scale to full **MOOCCubeX** logs with approximate EIG subsampling
  - Asymmetric noise / micro-diagnostic quizzes + **user study**
- **Thank you! Questions?** · `github.com/ahmedmoha92/active-learning-course-recsys`

**Speaker Notes:**
> To conclude: in a complete cold-start setting, exact Expected Information Gain solves the core RQ2 challenge — delivering massive ranking gains with zero training logs and strong robustness up to 15% self-report noise. Next steps include scaling to real MOOCCubeX logs, modeling overconfidence bias with micro-quizzes, and running a human user study. Thank you for your attention — we're happy to take your questions!
