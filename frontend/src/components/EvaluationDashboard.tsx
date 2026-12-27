import React from 'react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { BarChart3, ShieldCheck } from 'lucide-react'
import type { BenchmarkResults, Policy } from '../types'

interface Props {
  results: BenchmarkResults | null
}

const COLORS: Record<string, string> = {
  passive: '#64748b',
  random: '#94a3b8',
  static: '#d97706',
  greedy_llm: '#dc2626',
  al_eig: '#2563eb',
  al_peig: '#059669',
}

const LABELS: Record<string, string> = {
  passive: 'Passive (0t)',
  random: 'Random',
  static: 'Static Onboarding',
  greedy_llm: 'Greedy LLM',
  al_eig: 'AL-EIG (Ours)',
  al_peig: 'AL-PEIG (λ=0.32)',
}

export const EvaluationDashboard: React.FC<Props> = ({ results }) => {
  if (!results) {
    return (
      <div className="card card-body">
        Loading empirical RQ2 benchmark results…
      </div>
    )
  }

  const pr = results.policy_results
  const policies: Policy[] = ['passive', 'random', 'static', 'greedy_llm', 'al_eig', 'al_peig']
  const eig = pr.al_eig.summary
  const passive = pr.passive.summary

  const ndcgLift = eig.ndcg5.mean - passive.ndcg5.mean
  const ndcgPct = passive.ndcg5.mean > 0 ? (ndcgLift / passive.ndcg5.mean) * 100 : 0
  const mrrLift = eig.mrr.mean - passive.mrr.mean
  const mrrPct = passive.mrr.mean > 0 ? (mrrLift / passive.mrr.mean) * 100 : 0

  // Build turn-by-turn ranking quality chart series
  const turnsData = Array.from({ length: results.meta.max_turns + 1 }, (_, t) => {
    const row: Record<string, number> = { turn: t }
    policies.forEach((p) => {
      row[`ndcg_${p}`] = pr[p].curve[t]?.ndcg5 ?? 0
      row[`mrr_${p}`] = pr[p].curve[t]?.mrr ?? 0
    })
    return row
  })

  // Final ranking metrics grouped bar chart
  const finalBarData = [
    { key: 'ndcg5', label: 'NDCG@5' },
    { key: 'ndcg10', label: 'NDCG@10' },
    { key: 'mrr', label: 'MRR' },
    { key: 'hit1', label: 'Hit@1' },
    { key: 'hit3', label: 'Hit@3' },
    { key: 'utility_ratio', label: 'U-Ratio' },
  ].map(({ key, label }) => {
    const row: Record<string, string | number> = { metric: label }
    policies.forEach((p) => {
      row[p] = pr[p].summary[key].mean
    })
    return row
  })

  // Noise ablation series
  const noiseLevels = results.noise_ablation.al_eig.map((r) => r.noise_rate)
  const noiseNdcgData = noiseLevels.map((nl, i) => ({
    noise: `${Math.round(nl * 100)}%`,
    static: results.noise_ablation.static[i].ndcg5,
    greedy_llm: results.noise_ablation.greedy_llm[i].ndcg5,
    al_eig: results.noise_ablation.al_eig[i].ndcg5,
    al_peig: results.noise_ablation.al_peig[i].ndcg5,
  }))
  const noiseMrrData = noiseLevels.map((nl, i) => ({
    noise: `${Math.round(nl * 100)}%`,
    static: results.noise_ablation.static[i].mrr,
    greedy_llm: results.noise_ablation.greedy_llm[i].mrr,
    al_eig: results.noise_ablation.al_eig[i].mrr,
    al_peig: results.noise_ablation.al_peig[i].mrr,
  }))

  return (
    <div>
      <div className="hero-banner">
        <div>
          <div className="hero-eyebrow">RQ2 Evaluation Lab · Complete Cold-Start</div>
          <h1 className="hero-title">
            Cold-Start Recommendation Quality &amp; Noise Robustness ({results.meta.n_learners} Learners · Seed {results.meta.seed})
          </h1>
          <p className="hero-desc">
            Strictly scoped to <strong>RQ2</strong>: how strongly proactive pedagogical querying improves
            ranking quality (NDCG@5, NDCG@10, MRR, Hit@K, utility ratio) under empty interaction history
            and varying learner self-report noise.
          </p>
        </div>
        <span className="badge badge-green" style={{ flexShrink: 0, padding: '6px 12px', fontSize: 12 }}>
          <ShieldCheck size={14} /> Computed in {results.meta.runtime_seconds}s
        </span>
      </div>

      {/* KPI Strip */}
      <div className="kpi-strip">
        <div className="kpi-card">
          <div className="kpi-label">AL-EIG NDCG@5 (T=6)</div>
          <div className="kpi-card-value" style={{ color: '#2563eb' }}>{eig.ndcg5.mean.toFixed(4)}</div>
          <div className="kpi-sub">+{ndcgLift.toFixed(4)} (+{ndcgPct.toFixed(1)}%) vs. Passive</div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">AL-EIG MRR (T=6)</div>
          <div className="kpi-card-value" style={{ color: '#1d4ed8' }}>{eig.mrr.mean.toFixed(4)}</div>
          <div className="kpi-sub">+{mrrLift.toFixed(4)} (+{mrrPct.toFixed(1)}%) vs. Passive</div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">AL-EIG Hit@1</div>
          <div className="kpi-card-value" style={{ color: '#059669' }}>{(eig.hit1.mean * 100).toFixed(1)}%</div>
          <div className="kpi-sub">vs. {(passive.hit1.mean * 100).toFixed(1)}% Passive</div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Oracle Utility Ratio</div>
          <div className="kpi-card-value" style={{ color: '#0f172a' }}>{eig.utility_ratio.mean.toFixed(3)}</div>
          <div className="kpi-sub">vs. {passive.utility_ratio.mean.toFixed(3)} Passive</div>
        </div>
      </div>

      {/* Row 1: Final Bar Comparison & Turn-by-Turn NDCG */}
      <div className="charts-2col">
        <div className="card">
          <div className="card-header">
            <h3 className="card-title"><BarChart3 size={15} color="#2563eb" /> RQ2: Final Ranking Metrics (T=6, Hybrid)</h3>
          </div>
          <div className="card-body" style={{ height: 300 }}>
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={finalBarData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="metric" fontSize={11.5} />
                <YAxis domain={[0, 1]} fontSize={11} />
                <Tooltip />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                {policies.map((p) => (
                  <Bar key={p} dataKey={p} name={LABELS[p]} fill={COLORS[p]} radius={[3, 3, 0, 0]} />
                ))}
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <h3 className="card-title">RQ2: NDCG@5 vs. Query Budget (T=0→6)</h3>
          </div>
          <div className="card-body" style={{ height: 300 }}>
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={turnsData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="turn" label={{ value: 'Turn t', position: 'insideBottom', offset: -2, fontSize: 12 }} />
                <YAxis domain={[0.2, 0.9]} fontSize={11} />
                <Tooltip />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                {policies.map((p) => (
                  <Line
                    key={p}
                    type="monotone"
                    dataKey={`ndcg_${p}`}
                    name={LABELS[p]}
                    stroke={COLORS[p]}
                    strokeWidth={p === 'al_eig' || p === 'al_peig' ? 2.8 : 1.7}
                    strokeDasharray={p === 'passive' ? '3 3' : p === 'greedy_llm' ? '6 3' : undefined}
                    dot={{ r: 3 }}
                  />
                ))}
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Row 2: Noise Robustness (NDCG@5 & MRR) */}
      <div className="charts-2col">
        <div className="card">
          <div className="card-header">
            <h3 className="card-title">RQ2 Ablation: NDCG@5 Under Self-Report Noise</h3>
          </div>
          <div className="card-body" style={{ height: 270 }}>
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={noiseNdcgData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="noise" label={{ value: 'Learner Slip/Guess Noise', position: 'insideBottom', offset: -2, fontSize: 12 }} />
                <YAxis domain={[0.5, 0.9]} fontSize={11} />
                <Tooltip />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                {(['static', 'greedy_llm', 'al_eig', 'al_peig'] as const).map((p) => (
                  <Line key={p} type="monotone" dataKey={p} name={LABELS[p]} stroke={COLORS[p]} strokeWidth={2.4} dot={{ r: 4 }} />
                ))}
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <h3 className="card-title">RQ2 Ablation: MRR Under Self-Report Noise</h3>
          </div>
          <div className="card-body" style={{ height: 270 }}>
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={noiseMrrData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="noise" label={{ value: 'Learner Slip/Guess Noise', position: 'insideBottom', offset: -2, fontSize: 12 }} />
                <YAxis domain={[0.4, 0.8]} fontSize={11} />
                <Tooltip />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                {(['static', 'greedy_llm', 'al_eig', 'al_peig'] as const).map((p) => (
                  <Line key={p} type="monotone" dataKey={p} name={LABELS[p]} stroke={COLORS[p]} strokeWidth={2.4} dot={{ r: 4 }} />
                ))}
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Paired Significance Table */}
      <div className="card" style={{ marginBottom: 16 }}>
        <div className="card-header">
          <h3 className="card-title">Paired Wilcoxon Tests — AL-EIG (Ours) vs. Baselines</h3>
        </div>
        <div style={{ overflowX: 'auto' }}>
          <table className="data-table">
            <thead>
              <tr>
                <th>Baseline</th>
                <th>Δ NDCG@5</th>
                <th>Wilcoxon p</th>
                <th>Cohen&apos;s d</th>
                <th>Δ MRR</th>
                <th>MRR p</th>
                <th>Δ Hit@1</th>
                <th>Δ U-Ratio</th>
              </tr>
            </thead>
            <tbody>
              {results.statistical_tests.map((st) => (
                <tr key={st.baseline}>
                  <td><strong>{LABELS[st.baseline]}</strong></td>
                  <td className="mono" style={{ color: st.ndcg5.delta >= 0 ? '#059669' : '#dc2626' }}>
                    {st.ndcg5.delta >= 0 ? '+' : ''}{st.ndcg5.delta.toFixed(4)}
                  </td>
                  <td className="mono">
                    {st.ndcg5.wilcoxon_p < 0.001 ? '< 0.001***' : st.ndcg5.wilcoxon_p.toExponential(2)}
                  </td>
                  <td className="mono">{st.ndcg5.cohens_d.toFixed(2)}</td>
                  <td className="mono" style={{ color: st.mrr.delta >= 0 ? '#059669' : '#dc2626' }}>
                    {st.mrr.delta >= 0 ? '+' : ''}{st.mrr.delta.toFixed(4)}
                  </td>
                  <td className="mono">
                    {st.mrr.wilcoxon_p < 0.001 ? '< 0.001***' : st.mrr.wilcoxon_p.toExponential(2)}
                  </td>
                  <td className="mono" style={{ color: st.hit1.delta >= 0 ? '#059669' : '#dc2626' }}>
                    {st.hit1.delta >= 0 ? '+' : ''}{(st.hit1.delta * 100).toFixed(1)}%
                  </td>
                  <td className="mono" style={{ color: st.utility_ratio.delta >= 0 ? '#059669' : '#dc2626' }}>
                    {st.utility_ratio.delta >= 0 ? '+' : ''}{st.utility_ratio.delta.toFixed(3)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Main Results Table */}
      <div className="card">
        <div className="card-header">
          <h3 className="card-title">RQ2 Summary Table — All Policies (Hybrid Engine, T=6, 5% Noise)</h3>
        </div>
        <div style={{ overflowX: 'auto' }}>
          <table className="data-table">
            <thead>
              <tr>
                <th>Policy</th>
                <th>NDCG@5 [95% CI]</th>
                <th>NDCG@10</th>
                <th>MRR</th>
                <th>Hit@1</th>
                <th>Hit@3</th>
                <th>Hit@5</th>
                <th>Utility Ratio</th>
              </tr>
            </thead>
            <tbody>
              {policies.map((pol) => {
                const s = pr[pol].summary
                return (
                  <tr key={pol} className={pol === 'al_eig' ? 'highlight-row' : ''}>
                    <td>{LABELS[pol]}</td>
                    <td className="mono">
                      {s.ndcg5.mean.toFixed(4)} [{s.ndcg5.ci_low.toFixed(3)}, {s.ndcg5.ci_high.toFixed(3)}]
                    </td>
                    <td className="mono">{s.ndcg10.mean.toFixed(4)}</td>
                    <td className="mono">{s.mrr.mean.toFixed(4)}</td>
                    <td className="mono">{s.hit1.mean.toFixed(3)}</td>
                    <td className="mono">{s.hit3.mean.toFixed(3)}</td>
                    <td className="mono">{s.hit5.mean.toFixed(3)}</td>
                    <td className="mono">{s.utility_ratio.mean.toFixed(3)}</td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
