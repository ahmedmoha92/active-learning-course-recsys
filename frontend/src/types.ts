export type Policy = 'passive' | 'static' | 'random' | 'greedy_llm' | 'al_eig' | 'al_peig'
export type Architecture = 'semantic' | 'graph' | 'hybrid'

export interface DomainInfo {
  id: string
  label: string
  description: string
}

export interface Persona {
  id: string
  label: string
  initial_prompt: string
  description: string
  latent_goal: string
  known_concepts: string[]
  unknown_concepts: string[]
}

export interface GraphNode {
  id: string
  label: string
  tier: number
  category: string
  description: string
  centrality: number
  descendant_count: number
  course_prereq_count: number
  mastery: number | null
}

export interface GraphEdge {
  source: string
  target: string
}

export interface GraphPayload {
  nodes: GraphNode[]
  edges: GraphEdge[]
}

export interface QueryOption {
  value: string
  label: string
  description: string
}

export interface PendingQuery {
  qid: string
  kind: 'domain' | 'attribute' | 'concept'
  target: string
  target_label: string
  text: string
  rationale: string
  eig: number
  risk_bonus: number
  score: number
  selection_reason?: string
  options: QueryOption[]
}

export interface UncertaintyInfo {
  entropy_bits: number
  max_entropy_bits: number
  normalized_entropy: number
  effective_pool: number
  top1_prob: number
  top3_mass: number
  top5_mass: number
  variance: number
}

export interface PrereqItem {
  id: string
  label: string
  mastery: number
  status: 'met' | 'gap'
}

export interface BridgeCourse {
  id: string
  title: string
  covers: string[]
  estimated_hours: number
}

export interface CourseRec {
  rank: number
  id: string
  title: string
  domain: string
  domain_label: string
  difficulty: string
  duration_tier: string
  estimated_hours: number
  format: string
  pace: string
  platform: string
  rating: number
  enrollment_count: number
  has_certificate: boolean
  syllabus: string
  taught_concepts: { id: string; label: string }[]
  utility: number
  posterior_prob: number
  scores: {
    readiness: number
    novelty: number
    domain_match: number
    attr_match: number
    semantic_sim: number
  }
  prereq_report: {
    direct_prereqs: PrereqItem[]
    met_count: number
    missing_count: number
    readiness: number
    dropout_risk: number
    risk_level: 'low' | 'medium' | 'high'
    bridge_courses: BridgeCourse[]
  }
}

export interface ChatMessage {
  role: 'user' | 'assistant'
  turn: number
  text: string
  question?: PendingQuery
  is_final?: boolean
}

export interface CandidatePreview {
  qid: string
  kind: string
  label: string
  eig: number
  risk_bonus: number
  score: number
  expected_entropy: number
}

export interface TraceEntry {
  turn: number
  action: string
  detail: string
  uncertainty: UncertaintyInfo
  top_course: string
  candidates_preview: CandidatePreview[]
}

export interface SessionState {
  session_id: string
  policy: Policy
  architecture: Architecture
  turn: number
  max_turns: number
  done: boolean
  stop_reason: string | null
  uncertainty: UncertaintyInfo
  initial_entropy: number
  pending_query: PendingQuery | null
  messages: ChatMessage[]
  recommendations: CourseRec[]
  belief_state: {
    domain_probs: Record<string, number>
    attr_probs: Record<string, Record<string, number>>
    confirmed_known: string[]
    confirmed_unknown: string[]
    mastery: Record<string, number>
  }
  trace: TraceEntry[]
  extraction_log: any[]
}

export interface MetricStats {
  mean: number
  std: number
  ci_low: number
  ci_high: number
}

export interface PolicyResult {
  policy: Policy
  architecture: Architecture
  max_turns: number
  noise_rate: number
  summary: Record<string, MetricStats> & { mean_turns: number }
  curve: Array<{
    turn: number
    ndcg5: number
    ndcg10: number
    mrr: number
    hit3: number
    hit5: number
    pvr5: number
    entropy: number
    top1_prob: number
  }>
  stop_reasons: Record<string, number>
}

export interface BenchmarkResults {
  meta: {
    focus: string
    research_question: string
    n_learners: number
    n_courses: number
    n_concepts: number
    n_domains: number
    max_turns: number
    default_noise_rate: number
    seed: number
    runtime_seconds: number
  }
  policy_results: Record<Policy, PolicyResult>
  statistical_tests: Array<{
    baseline: Policy
    ndcg5: { delta: number; wilcoxon_p: number; ttest_p: number; cohens_d: number; significant_001: boolean }
    mrr: { delta: number; wilcoxon_p: number; ttest_p: number; cohens_d: number; significant_001: boolean }
    hit1: { delta: number; wilcoxon_p: number; ttest_p: number; cohens_d: number; significant_001: boolean }
    hit3: { delta: number; wilcoxon_p: number; ttest_p: number; cohens_d: number; significant_001: boolean }
    utility_ratio: { delta: number; wilcoxon_p: number; ttest_p: number; cohens_d: number; significant_001: boolean }
  }>
  noise_ablation: Record<string, Array<{
    noise_rate: number
    ndcg5: number
    ndcg10: number
    mrr: number
    hit1: number
    hit3: number
    hit5: number
    utility_ratio: number
  }>>
}
