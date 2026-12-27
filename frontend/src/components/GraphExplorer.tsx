import React, { useMemo, useState } from 'react'
import { Network } from 'lucide-react'
import type { GraphNode, GraphPayload } from '../types'

interface Props {
  graph: GraphPayload | null
  sessionMastery?: Record<string, number>
}

const TIER_TITLES = [
  'Tier 0 · Foundations',
  'Tier 1 · Core',
  'Tier 2 · Intermediate',
  'Tier 3 · Advanced',
  'Tier 4 · Specialization',
]

function masteryColor(m: number | null) {
  if (m === null || m === undefined) return { fill: '#f1f5f9', stroke: '#94a3b8', text: '#0f172a' }
  if (m >= 0.65) return { fill: '#d1fae5', stroke: '#059669', text: '#065f46' }
  if (m <= 0.30) return { fill: '#fee2e2', stroke: '#dc2626', text: '#991b1b' }
  return { fill: '#fef3c7', stroke: '#d97706', text: '#92400e' }
}

export const GraphExplorer: React.FC<Props> = ({ graph, sessionMastery }) => {
  const [selectedId, setSelectedId] = useState<string>('etl_pipelines')

  const layout = useMemo(() => {
    if (!graph) return { pos: {} as Record<string, { x: number; y: number }>, width: 1200, height: 680 }
    const byTier: Record<number, GraphNode[]> = { 0: [], 1: [], 2: [], 3: [], 4: [] }
    graph.nodes.forEach((n) => {
      byTier[n.tier] = byTier[n.tier] || []
      byTier[n.tier].push(n)
    })

    const colX = [110, 355, 610, 865, 1110]
    const height = 740
    const pos: Record<string, { x: number; y: number }> = {}
    Object.entries(byTier).forEach(([tStr, nodes]) => {
      const t = Number(tStr)
      const count = nodes.length
      const topPad = 78
      const usable = height - topPad - 36
      nodes.forEach((n, idx) => {
        const y = count === 1 ? topPad + usable / 2 : topPad + (idx * usable) / (count - 1)
        pos[n.id] = { x: colX[t], y }
      })
    })
    return { pos, width: 1230, height }
  }, [graph])

  if (!graph) return null

  const nodeMap = Object.fromEntries(graph.nodes.map((n) => [n.id, n]))
  const selected = nodeMap[selectedId] || graph.nodes[0]
  const incoming = graph.edges.filter((e) => e.target === selected.id).map((e) => e.source)
  const outgoing = graph.edges.filter((e) => e.source === selected.id).map((e) => e.target)

  const highlightedEdges = new Set<string>()
  incoming.forEach((s) => highlightedEdges.add(`${s}->${selected.id}`))
  outgoing.forEach((t) => highlightedEdges.add(`${selected.id}->${t}`))

  return (
    <div style={{ display: 'grid', gridTemplateColumns: 'minmax(0, 1fr) 310px', gap: 18, alignItems: 'start' }}>
      <div className="card">
        <div className="card-header">
          <h3 className="card-title">
            <Network size={16} color="#0f766e" /> Prerequisite Concept DAG ({graph.nodes.length} concepts · {graph.edges.length} edges)
          </h3>
          <div style={{ display: 'flex', gap: 8, fontSize: 11.5 }}>
            <span className="badge badge-green">Mastered (≥65%)</span>
            <span className="badge badge-amber">Uncertain (30–65%)</span>
            <span className="badge badge-red">Gap / Low (≤30%)</span>
          </div>
        </div>
        <div style={{ overflowX: 'auto', padding: 10 }}>
          <svg viewBox={`0 0 ${layout.width} ${layout.height}`} style={{ width: '100%', minWidth: 920, display: 'block' }}>
            <defs>
              <marker id="arrow" markerWidth="6" markerHeight="6" refX="5" refY="3" orient="auto">
                <path d="M0,0 L6,3 L0,6 Z" fill="#cbd5e1" />
              </marker>
              <marker id="arrow-hi" markerWidth="7" markerHeight="7" refX="6" refY="3.5" orient="auto">
                <path d="M0,0 L7,3.5 L0,7 Z" fill="#0f766e" />
              </marker>
            </defs>

            {/* Tier Headers */}
            {[110, 355, 610, 865, 1110].map((x, idx) => (
              <text key={idx} x={x} y={32} textAnchor="middle" fontSize="11.5" fontWeight="700" fill="#475569">
                {TIER_TITLES[idx]}
              </text>
            ))}

            {/* Edges */}
            {graph.edges.map((e, i) => {
              const s = layout.pos[e.source]
              const t = layout.pos[e.target]
              if (!s || !t) return null
              const hi = highlightedEdges.has(`${e.source}->${e.target}`)
              const mx = (s.x + t.x) / 2
              return (
                <path
                  key={i}
                  d={`M ${s.x + 76} ${s.y} C ${mx} ${s.y}, ${mx} ${t.y}, ${t.x - 76} ${t.y}`}
                  fill="none"
                  stroke={hi ? '#0f766e' : '#cbd5e1'}
                  strokeWidth={hi ? 2.4 : 1.1}
                  strokeOpacity={hi ? 0.95 : 0.55}
                  markerEnd={hi ? 'url(#arrow-hi)' : 'url(#arrow)'}
                />
              )
            })}

            {/* Nodes */}
            {graph.nodes.map((n) => {
              const p = layout.pos[n.id]
              if (!p) return null
              const mVal = sessionMastery ? sessionMastery[n.id] ?? n.mastery : n.mastery
              const col = masteryColor(mVal)
              const isSel = n.id === selected.id
              const shortLabel = n.label.length > 21 ? `${n.label.slice(0, 20)}…` : n.label
              return (
                <g
                  key={n.id}
                  transform={`translate(${p.x - 76}, ${p.y - 16})`}
                  style={{ cursor: 'pointer' }}
                  onClick={() => setSelectedId(n.id)}
                >
                  <rect
                    width={152}
                    height={32}
                    rx={7}
                    fill={col.fill}
                    stroke={isSel ? '#0f172a' : col.stroke}
                    strokeWidth={isSel ? 2.6 : 1.3}
                  />
                  <text
                    x={76}
                    y={14}
                    textAnchor="middle"
                    fontSize="10.2"
                    fontWeight={isSel ? '700' : '600'}
                    fill={col.text}
                  >
                    {shortLabel}
                  </text>
                  <text x={76} y={26} textAnchor="middle" fontSize="9.2" fill="#475569" fontFamily="JetBrains Mono, monospace">
                    {mVal !== null && mVal !== undefined ? `m=${(mVal * 100).toFixed(0)}%` : `cent=${n.centrality.toFixed(2)}`}
                  </text>
                </g>
              )
            })}
          </svg>
        </div>
      </div>

      {/* Node Inspector */}
      <div className="card">
        <div className="card-header">
          <h3 className="card-title">Concept Inspector</h3>
        </div>
        <div className="card-body" style={{ fontSize: 13 }}>
          <div className="badge badge-teal" style={{ marginBottom: 8 }}>Tier {selected.tier} · {selected.category}</div>
          <h4 style={{ margin: '0 0 6px', fontSize: 15.5 }}>{selected.label}</h4>
          <p style={{ margin: '0 0 14px', color: 'var(--text-muted)', lineHeight: 1.5 }}>{selected.description}</p>

          <div className="kpi-mini-grid" style={{ marginBottom: 14 }}>
            <div className="kpi-mini">
              <div className="kpi-label">Centrality</div>
              <div className="kpi-value" style={{ fontSize: 17 }}>{selected.centrality.toFixed(3)}</div>
            </div>
            <div className="kpi-mini">
              <div className="kpi-label">Estimated Mastery</div>
              <div className="kpi-value" style={{ fontSize: 17 }}>
                {sessionMastery ? `${((sessionMastery[selected.id] ?? 0) * 100).toFixed(0)}%` : 'Prior'}
              </div>
            </div>
            <div className="kpi-mini">
              <div className="kpi-label">Downstream Concepts</div>
              <div className="kpi-value" style={{ fontSize: 17 }}>{selected.descendant_count}</div>
            </div>
            <div className="kpi-mini">
              <div className="kpi-label">Gated Courses</div>
              <div className="kpi-value" style={{ fontSize: 17 }}>{selected.course_prereq_count}</div>
            </div>
          </div>

          <div style={{ marginBottom: 12 }}>
            <strong style={{ fontSize: 12 }}>Direct Prerequisites ({incoming.length}):</strong>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 5, marginTop: 6 }}>
              {incoming.length ? incoming.map((id) => (
                <button key={id} className="chip-btn" onClick={() => setSelectedId(id)}>{nodeMap[id]?.label}</button>
              )) : <span style={{ color: 'var(--text-subtle)', fontSize: 12 }}>Root concept (none)</span>}
            </div>
          </div>

          <div>
            <strong style={{ fontSize: 12 }}>Unlocks ({outgoing.length}):</strong>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 5, marginTop: 6 }}>
              {outgoing.length ? outgoing.map((id) => (
                <button key={id} className="chip-btn" onClick={() => setSelectedId(id)}>{nodeMap[id]?.label}</button>
              )) : <span style={{ color: 'var(--text-subtle)', fontSize: 12 }}>Leaf specialization</span>}
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
