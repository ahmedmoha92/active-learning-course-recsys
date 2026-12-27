import type { Architecture, BenchmarkResults, GraphPayload, Persona, Policy, SessionState } from './types'

const BASE = '/api'

async function req<T>(url: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${url}`, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  })
  if (!res.ok) {
    const msg = await res.text()
    throw new Error(msg || `HTTP ${res.status}`)
  }
  return res.json() as Promise<T>
}

export const api = {
  health: () => req<{ status: string; courses: number; concepts: number; domains: number; benchmark_ready: boolean }>('/health'),
  catalog: () => req<{ metadata: any; domains: any[]; attributes: any; courses: any[]; graph: GraphPayload }>('/catalog'),
  personas: () => req<Persona[]>('/personas'),
  results: () => req<BenchmarkResults>('/results'),
  startSession: (payload: { initial_prompt: string; policy: Policy; architecture: Architecture; max_turns: number }) =>
    req<SessionState>('/session/start', { method: 'POST', body: JSON.stringify(payload) }),
  answerTurn: (sessionId: string, payload: { qid?: string; answer?: string; free_text?: string; force_stop?: boolean }) =>
    req<SessionState>(`/session/${sessionId}/answer`, { method: 'POST', body: JSON.stringify(payload) }),
  sessionGraph: (sessionId: string) => req<GraphPayload>(`/session/${sessionId}/graph`),
}
