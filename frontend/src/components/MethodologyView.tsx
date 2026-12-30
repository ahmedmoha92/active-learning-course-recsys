import React from 'react'
import { Cpu } from 'lucide-react'

export const MethodologyView: React.FC = () => {
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
      <div className="hero-banner">
        <div>
          <div className="hero-eyebrow">Formal Mathematical Framework · RQ2 Focus</div>
          <h1 className="hero-title">EduAL-KG: Closed-Loop Active Learning Architecture</h1>
          <p className="hero-desc">
            Designed to evaluate <strong>RQ2</strong> (cold-start recommendation quality and noise
            robustness), EduAL-KG separates <strong>deterministic information-theoretic decision making</strong>{' '}
            from <strong>natural-language dialogue orchestration</strong>.
          </p>
        </div>
      </div>

      <div className="pipeline-row">
        <div className="pipeline-step">
          <div className="pipeline-num">Stage 1 · State</div>
          <h4 style={{ margin: '0 0 6px' }}>Intent Extraction</h4>
          <p style={{ margin: 0, fontSize: 12.5, color: 'var(--text-muted)', lineHeight: 1.5 }}>
            Maps ambiguous natural-language utterances with clause-level negation detection into a
            structured belief state <code>bₜ = (mₜ, θ_dom, θ_attr, qₜ)</code>.
          </p>
        </div>
        <div className="pipeline-step">
          <div className="pipeline-num">Stage 2 · Scoring</div>
          <h4 style={{ margin: '0 0 6px' }}>Pedagogical Engine</h4>
          <p style={{ margin: 0, fontSize: 12.5, color: 'var(--text-muted)', lineHeight: 1.5 }}>
            Scores 60 courses via Prerequisite DAG readiness, ZPD novelty, TF-IDF semantic
            similarity, and multi-criteria attributes, mapped to a Boltzmann posterior <code>Pₜ(c|bₜ)</code>.
          </p>
        </div>
        <div className="pipeline-step">
          <div className="pipeline-num">Stage 3 · Active Query</div>
          <h4 style={{ margin: '0 0 6px' }}>PEIG Optimization</h4>
          <p style={{ margin: 0, fontSize: 12.5, color: 'var(--text-muted)', lineHeight: 1.5 }}>
            Quantifies Shannon entropy <code>H(Pₜ)</code> and picks the single missing attribute or
            prerequisite concept maximizing Expected Information Gain + drop-out risk reduction.
          </p>
        </div>
        <div className="pipeline-step">
          <div className="pipeline-num">Stage 4 · Agent Loop</div>
          <h4 style={{ margin: '0 0 6px' }}>Dialogue &amp; Propagation</h4>
          <p style={{ margin: 0, fontSize: 12.5, color: 'var(--text-muted)', lineHeight: 1.5 }}>
            Renders the chosen query pedagogically, propagates answers upward (ancestors) or downward
            (descendants) through the DAG, and stops once confidence thresholds are met.
          </p>
        </div>
      </div>

      <div className="charts-2col">
        <div className="card">
          <div className="card-header">
            <h3 className="card-title"><Cpu size={15} color="#0f766e" /> Core Equations Implemented</h3>
          </div>
          <div className="card-body" style={{ fontSize: 13, lineHeight: 1.6 }}>
            <strong>1. Boltzmann Posterior Over Course Catalog</strong>
            <div className="formula-box">
              P_t(c | b_t) = exp(U_t(c | b_t) / τ) / Σ_c' exp(U_t(c' | b_t) / τ){'\n'}
              U_hybrid = 0.30·R(c,m) + 0.16·ZPD(c,m) + 0.24·D(c,θ) + 0.14·A(c,θ) + 0.12·Sim(c,q) + 0.04·Q(c)
            </div>

            <strong>2. Shannon Entropy &amp; Expected Information Gain (EIG)</strong>
            <div className="formula-box">
              H(P_t) = − Σ_c P_t(c | b_t) log₂ P_t(c | b_t){'\n'}
              EIG(q; b_t) = H(P_t) − Σ_y P(y | b_t, q) · H(P_(t+1)(· | b_t ⊕ (q, y)))
            </div>

            <strong>3. Pedagogical EIG (Risk-Weighted AL-PEIG Variant)</strong>
            <div className="formula-box">
              PEIG(q; b_t) = EIG(q; b_t) + λ · ΔRisk(q; P_t){'\n'}
              ΔRisk(k; P_t) = 4·m_t(k)·(1−m_t(k)) · [0.70·Σ_(c: k∈Pre(c)) P_t(c) + 0.30·cent(k)]
            </div>
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <h3 className="card-title">Comparison With Prior Work</h3>
          </div>
          <div style={{ overflowX: 'auto' }}>
            <table className="data-table">
              <thead>
                <tr>
                  <th>Method</th>
                  <th>Cold-Start Active?</th>
                  <th>Formal EIG?</th>
                  <th>Prereq DAG?</th>
                  <th>Drop-out Guard?</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <td>Static RecSys (CF/MF)</td>
                  <td><span className="badge badge-red">No</span></td>
                  <td>No</td>
                  <td>Rarely</td>
                  <td>No</td>
                </tr>
                <tr>
                  <td>CRM (Sun &amp; Zhang, 2018)</td>
                  <td><span className="badge badge-amber">Yes (RL)</span></td>
                  <td>Implicit</td>
                  <td>No</td>
                  <td>No</td>
                </tr>
                <tr>
                  <td>EAR / CPR (Lei et al., 2020)</td>
                  <td><span className="badge badge-amber">Yes (RL+KG)</span></td>
                  <td>Entropy-free</td>
                  <td>Generic KG</td>
                  <td>No</td>
                </tr>
                <tr>
                  <td>Zero-Shot LLM CRS (He et al., 2023)</td>
                  <td><span className="badge badge-amber">Heuristic</span></td>
                  <td>No</td>
                  <td>Implicit</td>
                  <td>No</td>
                </tr>
                <tr className="highlight-row">
                  <td>EduAL-KG / AL-EIG (Ours)</td>
                  <td><span className="badge badge-green">Yes (Closed-Loop)</span></td>
                  <td>Exact EIG</td>
                  <td>DAG + Prop.</td>
                  <td>Yes (PVR + Bridge)</td>
                </tr>
              </tbody>
            </table>
          </div>
          <div className="card-body" style={{ fontSize: 12.5, color: 'var(--text-muted)', lineHeight: 1.55 }}>
            <strong>Benchmark Design Note:</strong> The EduPath-KG catalog (60 courses, 42 concepts,
            6 domains) is explicitly inspired by <em>MOOCCubeX</em> (Yu et al., CIKM 2021) for its
            concept-prerequisite DAG topology and <em>ITM-Rec</em> (Zheng, LAK 2023) for multi-criteria
            learner attributes, enabling controlled, zero-leakage complete cold-start ablation studies.
          </div>
        </div>
      </div>
    </div>
  )
}
