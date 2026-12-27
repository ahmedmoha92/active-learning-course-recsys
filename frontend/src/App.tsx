import React, { useEffect, useState } from 'react'
import { BarChart3, BookOpen, MessageCircle, Network } from 'lucide-react'
import { api } from './api'
import { LiveRecommender } from './components/LiveRecommender'
import { GraphExplorer } from './components/GraphExplorer'
import { EvaluationDashboard } from './components/EvaluationDashboard'
import { MethodologyView } from './components/MethodologyView'
import type {
  Architecture,
  BenchmarkResults,
  DomainInfo,
  GraphPayload,
  Persona,
  Policy,
  SessionState,
} from './types'

type Tab = 'live' | 'graph' | 'eval' | 'method'

export default function App() {
  const [tab, setTab] = useState<Tab>('live')
  const [personas, setPersonas] = useState<Persona[]>([])
  const [domains, setDomains] = useState<DomainInfo[]>([])
  const [graph, setGraph] = useState<GraphPayload | null>(null)
  const [results, setResults] = useState<BenchmarkResults | null>(null)
  const [session, setSession] = useState<SessionState | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [connected, setConnected] = useState(false)

  useEffect(() => {
    Promise.all([api.health(), api.catalog(), api.personas(), api.results().catch(() => null)])
      .then(([, cat, pers, res]) => {
        setDomains(cat.domains)
        setGraph(cat.graph)
        setPersonas(pers)
        if (res) setResults(res)
        setConnected(true)
      })
      .catch((err) => {
        setError(`Cannot reach FastAPI backend at /api: ${err.message}. Start backend/api.py on port 8000.`)
      })
  }, [])

  const handleStart = async (prompt: string, policy: Policy, architecture: Architecture, maxTurns: number) => {
    setLoading(true)
    setError(null)
    try {
      const s = await api.startSession({ initial_prompt: prompt, policy, architecture, max_turns: maxTurns })
      setSession(s)
    } catch (e: any) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }

  const handleAnswer = async (qid: string, answer: string) => {
    if (!session) return
    setLoading(true)
    setError(null)
    try {
      const s = await api.answerTurn(session.session_id, { qid, answer })
      setSession(s)
    } catch (e: any) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }

  const handleFreeText = async (text: string) => {
    if (!session) return
    setLoading(true)
    setError(null)
    try {
      const s = await api.answerTurn(session.session_id, { free_text: text })
      setSession(s)
    } catch (e: any) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }

  const handleStop = async () => {
    if (!session) return
    setLoading(true)
    try {
      const s = await api.answerTurn(session.session_id, { force_stop: true })
      setSession(s)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="topbar-inner">
          <div className="brand">
            <div className="brand-mark">AL</div>
            <div>
              <div className="brand-title">EduAL-KG</div>
              <div className="brand-sub">RQ2: Cold-Start Recommendation Quality via Active Learning</div>
            </div>
          </div>

          <nav className="nav-tabs" aria-label="Views">
            <button className={`nav-tab ${tab === 'live' ? 'active' : ''}`} onClick={() => setTab('live')}>
              <MessageCircle size={14} /> Live Recommender
            </button>
            <button className={`nav-tab ${tab === 'graph' ? 'active' : ''}`} onClick={() => setTab('graph')}>
              <Network size={14} /> Prerequisite DAG
            </button>
            <button className={`nav-tab ${tab === 'eval' ? 'active' : ''}`} onClick={() => setTab('eval')}>
              <BarChart3 size={14} /> Evaluation Lab
            </button>
            <button className={`nav-tab ${tab === 'method' ? 'active' : ''}`} onClick={() => setTab('method')}>
              <BookOpen size={14} /> Methodology
            </button>
          </nav>

          <div className="status-pill" style={!connected ? { background: '#fee2e2', color: '#b91c1c' } : undefined}>
            <span className="status-dot" style={!connected ? { background: '#b91c1c' } : undefined} />
            {connected ? '60 Courses · 42 Concepts' : 'API Offline'}
          </div>
        </div>
      </header>

      <main className="main-container">
        {error && (
          <div style={{ marginBottom: 14, padding: '10px 14px', borderRadius: 9, background: '#fee2e2', color: '#991b1b', border: '1px solid #fecaca', fontSize: 13 }}>
            {error}
          </div>
        )}

        {tab === 'live' && (
          <LiveRecommender
            personas={personas}
            domains={domains}
            session={session}
            loading={loading}
            onStart={handleStart}
            onAnswer={handleAnswer}
            onFreeText={handleFreeText}
            onStop={handleStop}
            onReset={() => setSession(null)}
          />
        )}
        {tab === 'graph' && (
          <GraphExplorer graph={graph} sessionMastery={session?.belief_state.mastery} />
        )}
        {tab === 'eval' && <EvaluationDashboard results={results} />}
        {tab === 'method' && <MethodologyView />}
      </main>
    </div>
  )
}
