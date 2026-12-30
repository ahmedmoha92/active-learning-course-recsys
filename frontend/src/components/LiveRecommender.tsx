import React, { useMemo, useState } from 'react'
import {
  Activity,
  AlertTriangle,
  ArrowRight,
  BookOpen,
  CheckCircle2,
  HelpCircle,
  MessageSquare,
  RotateCcw,
  Send,
  Sparkles,
  StopCircle,
  Target,
} from 'lucide-react'
import type { Architecture, CourseRec, DomainInfo, Persona, Policy, SessionState } from '../types'

interface Props {
  personas: Persona[]
  domains: DomainInfo[]
  session: SessionState | null
  loading: boolean
  onStart: (prompt: string, policy: Policy, arch: Architecture, maxTurns: number) => void
  onAnswer: (qid: string, answer: string) => void
  onFreeText: (text: string) => void
  onStop: () => void
  onReset: () => void
}

const POLICY_LABELS: Record<Policy, string> = {
  al_eig: 'AL-EIG (Proposed: Expected Info Gain)',
  al_peig: 'AL-PEIG (EIG + Prereq Risk, λ=0.32)',
  greedy_llm: 'Greedy LLM Heuristic (Baseline)',
  static: 'Static Onboarding Order',
  random: 'Random Querying',
  passive: 'Passive Cold-Start (0 Turns)',
}

const ARCH_LABELS: Record<Architecture, string> = {
  hybrid: 'Hybrid (KG + Semantic + Multi-Criteria)',
  graph: 'Knowledge Graph (Pure DAG)',
  semantic: 'Semantic Vector (TF-IDF, DAG-blind)',
}

function renderBold(text: string) {
  const parts = text.split(/(\*\*[^*]+\*\*)/g)
  return parts.map((p, i) =>
    p.startsWith('**') && p.endsWith('**') ? (
      <strong key={i}>{p.slice(2, -2)}</strong>
    ) : (
      <React.Fragment key={i}>{p}</React.Fragment>
    ),
  )
}

export const LiveRecommender: React.FC<Props> = ({
  personas,
  domains,
  session,
  loading,
  onStart,
  onAnswer,
  onFreeText,
  onStop,
  onReset,
}) => {
  const [prompt, setPrompt] = useState(
    'I want to learn data engineering; I know basic Python, but no SQL.',
  )
  const [policy, setPolicy] = useState<Policy>('al_eig')
  const [arch, setArch] = useState<Architecture>('hybrid')
  const [maxTurns, setMaxTurns] = useState<number>(6)
  const [replyText, setReplyText] = useState('')

  const domainMap = useMemo(
    () => Object.fromEntries(domains.map((d) => [d.id, d.label])),
    [domains],
  )

  const latestPreview = useMemo(() => {
    if (!session || !session.trace.length) return []
    const lastWith = [...session.trace].reverse().find((t) => t.candidates_preview?.length)
    return lastWith?.candidates_preview ?? []
  }, [session])

  const entropyDropPct = useMemo(() => {
    if (!session || session.initial_entropy <= 0) return 0
    return Math.max(
      0,
      ((session.initial_entropy - session.uncertainty.entropy_bits) / session.initial_entropy) * 100,
    )
  }, [session])

  const handleSubmitStart = (e: React.FormEvent) => {
    e.preventDefault()
    if (!prompt.trim() || loading) return
    onStart(prompt.trim(), policy, arch, maxTurns)
  }

  const handleSubmitReply = (e: React.FormEvent) => {
    e.preventDefault()
    if (!replyText.trim() || loading) return
    onFreeText(replyText.trim())
    setReplyText('')
  }

  const sortedDomains = useMemo(() => {
    if (!session) return []
    return Object.entries(session.belief_state.domain_probs).sort((a, b) => b[1] - a[1])
  }, [session])

  return (
    <div>
      <div className="hero-banner">
        <div>
          <div className="hero-eyebrow">Interactive Cold-Start Testbed</div>
          <h1 className="hero-title">
            Proactive Pedagogical Querying via Active Learning
          </h1>
          <p className="hero-desc">
            Start from zero interaction history with an ambiguous learner goal. At every turn, the
            engine quantifies posterior Shannon entropy over all 60 courses, scores missing
            attributes and prerequisite concepts by exact <strong>Expected Information Gain (EIG)</strong>{' '}
            and drop-out risk reduction, then updates belief state via DAG propagation.
          </p>
        </div>
      </div>

      {/* Main Split */}
      <div className="live-grid">
        {/* Left: Dialogue Card */}
        <div className="card">
          <div className="controls-row">
            <div className="control-group">
              <label htmlFor="pol-sel"><strong>Policy</strong></label>
              <select
                id="pol-sel"
                value={policy}
                onChange={(e) => setPolicy(e.target.value as Policy)}
              >
                {(Object.keys(POLICY_LABELS) as Policy[]).map((k) => (
                  <option key={k} value={k}>{POLICY_LABELS[k]}</option>
                ))}
              </select>
            </div>
            <div className="control-group">
              <label htmlFor="arch-sel"><strong>Engine</strong></label>
              <select
                id="arch-sel"
                value={arch}
                onChange={(e) => setArch(e.target.value as Architecture)}
              >
                {(Object.keys(ARCH_LABELS) as Architecture[]).map((k) => (
                  <option key={k} value={k}>{ARCH_LABELS[k]}</option>
                ))}
              </select>
            </div>
            <div className="control-group">
              <label htmlFor="turn-sel"><strong>Max Turns</strong></label>
              <select
                id="turn-sel"
                value={maxTurns}
                onChange={(e) => setMaxTurns(Number(e.target.value))}
              >
                {[0, 2, 4, 6, 8].map((t) => (
                  <option key={t} value={t}>{t}</option>
                ))}
              </select>
            </div>
            {session && (
              <div style={{ marginLeft: 'auto', display: 'flex', gap: 6 }}>
                {!session.done && (
                  <button className="btn btn-secondary" onClick={onStop} disabled={loading} style={{ padding: '5px 10px', fontSize: 12 }}>
                    <StopCircle size={13} /> Stop &amp; Recommend
                  </button>
                )}
                <button className="btn btn-secondary" onClick={onReset} disabled={loading} style={{ padding: '5px 10px', fontSize: 12 }}>
                  <RotateCcw size={13} /> New Session
                </button>
              </div>
            )}
          </div>

          {!session ? (
            <div className="card-body">
              <form onSubmit={handleSubmitStart}>
                <label style={{ display: 'block', fontSize: 13, fontWeight: 600, marginBottom: 8 }}>
                  Describe your learning goal (cold-start utterance)
                </label>
                <div style={{ display: 'flex', gap: 10 }}>
                  <input
                    value={prompt}
                    onChange={(e) => setPrompt(e.target.value)}
                    placeholder="e.g., I want to learn data engineering; I know basic Python, but no SQL."
                    style={{
                      flex: 1,
                      padding: '11px 14px',
                      borderRadius: 9,
                      border: '1px solid var(--border-strong)',
                      fontSize: 14,
                    }}
                  />
                  <button type="submit" className="btn btn-primary" disabled={loading || !prompt.trim()}>
                    <Sparkles size={15} />
                    {loading ? 'Analyzing…' : 'Start Session'}
                  </button>
                </div>
              </form>

              <div style={{ marginTop: 18 }}>
                <div style={{ fontSize: 12, fontWeight: 600, color: 'var(--text-subtle)' }}>
                  Or try a cold-start benchmark persona:
                </div>
                <div className="persona-chips">
                  {personas.map((p) => (
                    <button
                      key={p.id}
                      type="button"
                      className="chip-btn"
                      onClick={() => {
                        setPrompt(p.initial_prompt)
                        onStart(p.initial_prompt, policy, arch, maxTurns)
                      }}
                      title={p.description}
                    >
                      {p.label}
                    </button>
                  ))}
                </div>
              </div>
            </div>
          ) : (
            <>
              <div className="chat-area">
                {session.messages.map((m, idx) => {
                  const isActiveQuestion =
                    !session.done &&
                    m.question &&
                    session.pending_query?.qid === m.question.qid &&
                    idx === session.messages.length - 1

                  return (
                    <div
                      key={idx}
                      className={`msg ${m.role === 'user' ? 'msg-user' : 'msg-assistant'} ${m.is_final ? 'final' : ''}`}
                    >
                      <div className="msg-meta" style={m.role === 'user' ? { color: '#cbd5e1' } : undefined}>
                        {m.role === 'user' ? (
                          <MessageSquare size={12} />
                        ) : m.is_final ? (
                          <CheckCircle2 size={12} color="#047857" />
                        ) : (
                          <HelpCircle size={12} color="#0f766e" />
                        )}
                        <span>
                          {m.role === 'user' ? 'Learner' : m.is_final ? 'Final Pedagogical Recommendation' : 'EduAL-KG Agent'} · Turn {m.turn}
                        </span>
                        {m.question && (
                          <span className="badge badge-blue mono">
                            EIG {m.question.eig.toFixed(3)} b
                          </span>
                        )}
                        {m.question && m.question.risk_bonus > 0.01 && (
                          <span className="badge badge-teal mono">
                            Risk +{m.question.risk_bonus.toFixed(3)}
                          </span>
                        )}
                      </div>
                      <div>{renderBold(m.text)}</div>
                      {m.question && (
                        <div className="rationale-box">
                          Policy rationale: {m.question.rationale}
                        </div>
                      )}
                      {isActiveQuestion && m.question && (
                        <div className="options-grid">
                          {m.question.options.map((opt) => (
                            <button
                              key={opt.value}
                              className="option-btn"
                              disabled={loading}
                              onClick={() => onAnswer(m.question!.qid, opt.value)}
                            >
                              <div className="option-title">{opt.label}</div>
                              {opt.description && (
                                <div className="option-desc">{opt.description}</div>
                              )}
                            </button>
                          ))}
                        </div>
                      )}
                    </div>
                  )
                })}
              </div>
              {!session.done && (
                <form className="composer" onSubmit={handleSubmitReply}>
                  <input
                    value={replyText}
                    onChange={(e) => setReplyText(e.target.value)}
                    placeholder="Or reply in natural language (e.g., 'I know Linux well, prefer short project courses')…"
                    disabled={loading}
                  />
                  <button type="submit" className="btn btn-primary" disabled={loading || !replyText.trim()}>
                    <Send size={14} /> Send
                  </button>
                </form>
              )}
            </>
          )}
        </div>

        {/* Right: Live Uncertainty & Belief State Panel */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
          <div className="card">
            <div className="card-header">
              <h3 className="card-title"><Activity size={15} color="#0f766e" /> Uncertainty Telemetry</h3>
              {session && (
                <span className={`badge ${session.done ? 'badge-green' : 'badge-teal'}`}>
                  {session.done ? 'Converged' : `Turn ${session.turn}/${session.max_turns}`}
                </span>
              )}
            </div>
            <div className="card-body">
              {!session ? (
                <div style={{ fontSize: 13, color: 'var(--text-subtle)' }}>
                  Start a session to observe live Shannon entropy, effective candidate pool size,
                  and exact EIG scoring for every prospective question.
                </div>
              ) : (
                <>
                  <div className="kpi-mini-grid">
                    <div className="kpi-mini">
                      <div className="kpi-label">Shannon Entropy H(P)</div>
                      <div className="kpi-value">{session.uncertainty.entropy_bits.toFixed(2)}<span style={{ fontSize: 12, color: 'var(--text-subtle)' }}> bits</span></div>
                      <div className="kpi-sub">↓ {entropyDropPct.toFixed(1)}% from turn 0</div>
                    </div>
                    <div className="kpi-mini">
                      <div className="kpi-label">Effective Pool 2^H</div>
                      <div className="kpi-value">{session.uncertainty.effective_pool.toFixed(1)}<span style={{ fontSize: 12, color: 'var(--text-subtle)' }}> / 60</span></div>
                      <div className="kpi-sub">Top-1 mass: {(session.uncertainty.top1_prob * 100).toFixed(1)}%</div>
                    </div>
                  </div>

                  <div style={{ marginTop: 12 }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 11.5, marginBottom: 4, color: 'var(--text-muted)' }}>
                      <span>Normalized Uncertainty H / log₂(60)</span>
                      <span className="mono">{(session.uncertainty.normalized_entropy * 100).toFixed(1)}%</span>
                    </div>
                    <div className="bar-track">
                      <div
                        className="bar-fill"
                        style={{
                          width: `${Math.min(100, session.uncertainty.normalized_entropy * 100)}%`,
                          background: session.uncertainty.normalized_entropy > 0.65 ? '#dc2626' : session.uncertainty.normalized_entropy > 0.45 ? '#d97706' : '#059669',
                        }}
                      />
                    </div>
                  </div>

                  {/* Domain Posterior */}
                  <div style={{ marginTop: 16 }}>
                    <div style={{ fontSize: 12, fontWeight: 600, marginBottom: 8, color: 'var(--text)' }}>
                      Domain Posterior θ(domain)
                    </div>
                    {sortedDomains.slice(0, 5).map(([did, prob]) => (
                      <div className="prob-row" key={did}>
                        <span className="prob-row-label" title={domainMap[did] || did}>{domainMap[did] || did}</span>
                        <div className="bar-track">
                          <div className="bar-fill" style={{ width: `${Math.min(100, prob * 100)}%`, background: '#0f766e' }} />
                        </div>
                        <span className="mono" style={{ textAlign: 'right', color: 'var(--text-muted)' }}>{(prob * 100).toFixed(0)}%</span>
                      </div>
                    ))}
                  </div>
                </>
              )}
            </div>
          </div>

          {session && latestPreview.length > 0 && (
            <div className="card">
              <div className="card-header">
                <h3 className="card-title"><Target size={15} color="#1d4ed8" /> Next-Query EIG Ranking</h3>
                <span className="badge badge-slate mono">{session.policy}</span>
              </div>
              <div style={{ overflowX: 'auto' }}>
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Candidate Probe</th>
                      <th>EIG (bits)</th>
                      <th>Risk Bonus</th>
                      <th>PEIG</th>
                    </tr>
                  </thead>
                  <tbody>
                    {latestPreview.map((c, idx) => (
                      <tr key={c.qid} className={idx === 0 ? 'highlight-row' : ''}>
                        <td>
                          {c.label}
                          <div style={{ fontSize: 10.5, color: 'var(--text-subtle)' }}>{c.kind}</div>
                        </td>
                        <td className="mono">{c.eig.toFixed(3)}</td>
                        <td className="mono">{c.risk_bonus.toFixed(3)}</td>
                        <td className="mono">{c.score.toFixed(3)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {session && (
            <div className="card">
              <div className="card-header">
                <h3 className="card-title"><BookOpen size={15} color="#475569" /> Extracted Learner Profile</h3>
              </div>
              <div className="card-body" style={{ fontSize: 12.5 }}>
                <div style={{ marginBottom: 8 }}>
                  <strong style={{ color: 'var(--emerald)' }}>Confirmed Known:</strong>{' '}
                  {session.belief_state.confirmed_known.length
                    ? session.belief_state.confirmed_known.map((k) => (
                        <span key={k} className="badge badge-green" style={{ marginRight: 4, marginTop: 4 }}>{k}</span>
                      ))
                    : <span style={{ color: 'var(--text-subtle)' }}>None yet</span>}
                </div>
                <div>
                  <strong style={{ color: 'var(--danger)' }}>Confirmed Gaps:</strong>{' '}
                  {session.belief_state.confirmed_unknown.length
                    ? session.belief_state.confirmed_unknown.map((k) => (
                        <span key={k} className="badge badge-red" style={{ marginRight: 4, marginTop: 4 }}>{k}</span>
                      ))
                    : <span style={{ color: 'var(--text-subtle)' }}>None yet</span>}
                </div>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Recommendations Shelf */}
      {session && session.recommendations.length > 0 && (
        <div style={{ marginTop: 22 }}>
          <div style={{ display: 'flex', alignItems: 'baseline', justifyContent: 'space-between', marginBottom: 12 }}>
            <h2 style={{ margin: 0, fontSize: 16.5, fontWeight: 700, letterSpacing: '-0.02em' }}>
              Live Ranked Recommendations &amp; Prerequisite Readiness
            </h2>
            <span style={{ fontSize: 12, color: 'var(--text-subtle)' }}>
              Engine: <strong>{ARCH_LABELS[session.architecture]}</strong> · Top 6 of 60 courses
            </span>
          </div>

          <div className="recs-grid">
            {session.recommendations.slice(0, 6).map((c: CourseRec) => (
              <div key={c.id} className={`rec-card ${c.rank === 1 ? 'top1' : ''}`}>
                <div className="rec-head">
                  <div style={{ display: 'flex', gap: 10, alignItems: 'flex-start' }}>
                    <div className="rec-rank">{c.rank}</div>
                    <div>
                      <h3 className="rec-title">{c.title}</h3>
                      <div style={{ fontSize: 11.5, color: 'var(--text-subtle)', marginTop: 2 }}>
                        {c.domain_label} · {c.difficulty} · {c.estimated_hours}h · {c.format.replace('_', ' ')}
                      </div>
                    </div>
                  </div>
                  <div style={{ textAlign: 'right', flexShrink: 0 }}>
                    <div className="mono" style={{ fontSize: 14, fontWeight: 700, color: '#0f766e' }}>
                      {(c.posterior_prob * 100).toFixed(1)}%
                    </div>
                    <div style={{ fontSize: 10, color: 'var(--text-subtle)' }}>posterior</div>
                  </div>
                </div>

                <div className="score-mini-grid">
                  <div><div className="score-mini-val">{c.scores.readiness.toFixed(2)}</div><div>Ready</div></div>
                  <div><div className="score-mini-val">{c.scores.novelty.toFixed(2)}</div><div>ZPD</div></div>
                  <div><div className="score-mini-val">{c.scores.domain_match.toFixed(2)}</div><div>Domain</div></div>
                  <div><div className="score-mini-val">{c.scores.attr_match.toFixed(2)}</div><div>Attrs</div></div>
                  <div><div className="score-mini-val">{c.scores.semantic_sim.toFixed(2)}</div><div>Sem.</div></div>
                </div>

                <div style={{ display: 'flex', flexWrap: 'wrap', gap: 5, alignItems: 'center' }}>
                  <span
                    className={`badge ${
                      c.prereq_report.risk_level === 'low'
                        ? 'badge-green'
                        : c.prereq_report.risk_level === 'medium'
                          ? 'badge-amber'
                          : 'badge-red'
                    }`}
                  >
                    {c.prereq_report.risk_level === 'low' ? (
                      <CheckCircle2 size={11} />
                    ) : (
                      <AlertTriangle size={11} />
                    )}
                    Drop-out risk: {c.prereq_report.risk_level}
                  </span>
                  {c.prereq_report.direct_prereqs.map((p) => (
                    <span
                      key={p.id}
                      className={`badge ${p.status === 'met' ? 'badge-slate' : 'badge-red'}`}
                      title={`Estimated mastery: ${(p.mastery * 100).toFixed(0)}%`}
                    >
                      {p.label.split(' ')[0]} {(p.mastery * 100).toFixed(0)}%
                    </span>
                  ))}
                </div>

                {c.prereq_report.bridge_courses.length > 0 && (
                  <div className="bridge-box">
                    <strong style={{ display: 'inline-flex', alignItems: 'center', gap: 4 }}>
                      <ArrowRight size={12} /> Suggested bridge course:
                    </strong>{' '}
                    {c.prereq_report.bridge_courses[0].title} ({c.prereq_report.bridge_courses[0].estimated_hours}h)
                    — covers {c.prereq_report.bridge_courses[0].covers.join(', ')}.
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
