# EduAL-KG (RQ2 Focus): Cold-Start Recommendation Quality via Active Learning

**Authors:** Mohati Ahmed, En-naqadi Anas

**Research Question (RQ2):** *How strongly does proactive pedagogical querying improve ranking metrics (NDCG@5, NDCG@10, MRR, Hit@K, utility ratio) when interaction history is completely empty, and how robust is it to learner self-report noise?*

> **Backup Notice:** The earlier multi-RQ version covering RQ1, RQ2, and RQ3 is preserved untouched in [`backup_all_rqs/`](backup_all_rqs/).

This repository contains the RQ2-focused deliverable for the Recommender Systems module:

1. **Research Article (`article/main.pdf` & `article/main.tex`)** — Publication-ready two-column IEEE academic paper strictly focused on **RQ2**, including verified citations, mathematical formulation, reproducible experimental tables, paired Wilcoxon significance tests against `AL-EIG`, self-report noise robustness ablation (`0%–25%`), and vector figures.
2. **Interactive Web Application (`backend/` + `frontend/`)** — Full-stack FastAPI + React/TypeScript testbed featuring:
   - Live closed-loop conversational recommender with real-time **Shannon Entropy**, **Expected Information Gain (EIG)**, and **Pedagogical EIG (PEIG)** telemetry.
   - Interactive **42-concept Prerequisite DAG Explorer** colored by live learner mastery beliefs.
   - **RQ2 Evaluation Lab Dashboard** plotting live Monte Carlo benchmark results (`NDCG@5`, `NDCG@10`, `MRR`, `Hit@1/3/5`, `Utility Ratio`, noise robustness, and Wilcoxon tests vs. `AL-EIG`).
   - **Methodology View** documenting every equation and baseline comparison.
3. **Reproducible RQ2 Benchmark Suite (`backend/experiments/`)** — Self-contained Monte Carlo simulator generating `benchmark_results.json`, `main_results.csv`, and RQ2 publication figures.

## Quick Start

### 1. Run the RQ2 Benchmark & Regenerate Figures
```powershell
backend\.venv\Scripts\python.exe backend\experiments\run_benchmark.py
backend\.venv\Scripts\python.exe backend\experiments\generate_figures.py
```

### 2. Launch the Web Application
Run the one-click launcher:
```powershell
.\start_app.ps1
```
Or manually in two terminals:
```powershell
# Terminal 1 (Backend API)
cd backend
.\.venv\Scripts\python.exe -m uvicorn api:app --host 127.0.0.1 --port 8000

# Terminal 2 (Frontend UI)
cd frontend
npm run dev
```
Then open **http://localhost:5173** in your browser.

### 3. Recompile the LaTeX Article
```powershell
cd article
pdflatex main.tex
bibtex main
pdflatex main.tex
pdflatex main.tex
```

## Repository Layout
```text
rsProject/
├── backup_all_rqs/                   # Preserved backup of the original RQ1/RQ2/RQ3 work
├── backend/
│   ├── api.py                        # FastAPI REST server
│   ├── data/
│   │   ├── catalog.json              # 60 courses, 42 concepts, 6 domains, DAG
│   │   └── learner_personas.json     # 6 quick-start cold-start personas
│   ├── engine/                       # DAG, scoring, EIG/PEIG, intent parser, dialogue agent
│   └── experiments/
│       ├── run_benchmark.py          # RQ2-only Monte Carlo evaluation
│       ├── generate_figures.py       # RQ2 publication PDF/PNG generator
│       └── results/                  # JSON, CSV, and figure outputs
├── frontend/                         # React + TypeScript + Vite + Recharts UI
├── article/
│   ├── main.tex                      # RQ2-only IEEE academic paper source
│   ├── references.bib                # Verified BibTeX bibliography
│   ├── figures/                      # Embedded RQ2 vector PDF charts
│   └── main.pdf                      # Compiled PDF article
└── start_app.ps1                     # One-click Windows launcher
```
