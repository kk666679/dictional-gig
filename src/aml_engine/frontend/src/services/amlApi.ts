import type {
  AlertItem,
  AssistantAskRequest,
  AssistantContext,
  AssistantResponse,
  AuditEvent,
  CaseEvidenceItem,
  DashboardSummary,
  EddActionItem,
  EddActionKind,
  EddSummary,
  EntityDetail,
  EvaluationDataset,
  FlowGraphResponse,
  InsightItem,
  IntelligenceEntry,
  InvestigationCase,
  LayeringChain,
  MuleIndicator,
  RiskDistributionItem,
  StrFiling,
  StrOutcome,
  StructuringHit,
  TopEntity,
  TransactionItem,
  TrendPoint,
} from '../types/aml'

const API_BASE = import.meta.env.VITE_API_BASE ?? ''

export class ApiError extends Error {
  status: number
  constructor(status: number, message: string) {
    super(message)
    this.status = status
    this.name = 'ApiError'
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const headers = new Headers(init?.headers ?? {})
  const hasBody = init?.body !== undefined && init?.body !== null
  const isForm = typeof FormData !== 'undefined' && init?.body instanceof FormData
  if (hasBody && !isForm && !headers.has('Content-Type')) headers.set('Content-Type', 'application/json')

  const res = await fetch(`${API_BASE}${path}`, { credentials: 'include', ...init, headers })
  if (res.status === 401) throw new ApiError(401, 'AUTH_REQUIRED')
  if (!res.ok) {
    const text = await res.text().catch(() => '')
    let message = text || `Request failed (${res.status})`
    try { const j = JSON.parse(text); message = j.detail || j.message || message } catch {}
    throw new ApiError(res.status, message)
  }
  if (res.status === 204) return undefined as T
  const ct = res.headers.get('content-type') || ''
  if (ct.includes('application/json')) return (await res.json()) as T
  return (await res.text()) as unknown as T
}

export interface LoginResponse { access_token: string; token_type?: string; username: string; display_name?: string; email?: string; roles: string[]; theme_preference?: string }
export interface UserProfile { username: string; display_name: string; email: string; roles: string[]; theme_preference: string }

export const amlApi = {
  login: (username: string, password: string) => request<LoginResponse>('/auth/login', { method: 'POST', body: JSON.stringify({ username, password }) }),
  logout: () => request<{ status: string }>('/auth/logout', { method: 'POST' }),
  me: () => request<UserProfile>('/auth/me').catch(() => null),
  users: () => request<UserProfile[]>('/auth/users'),

  summary: () => request<DashboardSummary>('/api/dashboard/summary'),
  trends: (days = 30) => request<TrendPoint>(`/api/dashboard/trends?days=${days}`),
  riskDistribution: () => request<RiskDistributionItem[]>('/api/dashboard/risk-distribution'),
  merchantAggregates: (limit = 50) => request<{ items: Array<{ merchant_id: string; name?: string; mcc?: string | null; window: string; transaction_count: number; total_volume: number; avg_ticket_size: number; category_median_ticket: number; count_ratio_to_category: number; ticket_ratio_to_category: number; night_transaction_ratio: number; triggered_rules?: string[]; explanation?: string | null }>; total: number }>(`/api/dashboard/merchant-aggregates?limit=${limit}`),
  topEntities: (limit = 20) => request<TopEntity[]>(`/api/dashboard/top-entities?limit=${limit}`),
  recentAlerts: (limit = 50) => request<AlertItem[]>(`/api/dashboard/recent-alerts?limit=${limit}`),
  insights: () => request<InsightItem[]>('/api/dashboard/insights'),
  flowGraph: () => request<FlowGraphResponse>('/api/dashboard/flow-graph'),
  flowGraphExportUrl: (format: 'graphml' | 'gexf' = 'graphml') =>
    `${API_BASE}/api/dashboard/flow-graph/export?format=${format}`,
  entityDetail: (entityId: string) => request<EntityDetail>(`/api/dashboard/entity/${encodeURIComponent(entityId)}`),
  entityTransactionsCsvUrl: (entityId: string) =>
    `${API_BASE}/api/dashboard/entity/${encodeURIComponent(entityId)}/export.csv`,
  muleMap: (limit = 30) => request<MuleIndicator[]>(`/api/dashboard/mule-map?limit=${limit}`),
  structuringTimeline: () => request<StructuringHit[]>('/api/dashboard/structuring-timeline'),
  eddSummary: () => request<EddSummary>('/api/dashboard/edd-summary'),

  transactions: () => request<TransactionItem[]>('/transactions'),

  alerts: () => request<AlertItem[]>('/alerts'),
  triageAlert: (findingId: number, status: string, reason = '') => request<{ ok: boolean; status: string; case_id?: string | null }>(`/alerts/${findingId}/triage`, { method: 'POST', body: JSON.stringify({ status, reason }) }),

  investigations: () => request<InvestigationCase[]>('/investigations'),
  caseDetail: (caseId: string) => request<InvestigationCase>(`/investigations/${encodeURIComponent(caseId)}`),
  closeCase: (caseId: string) => request<{ ok: boolean }>(`/investigations/${encodeURIComponent(caseId)}/close`, { method: 'POST' }),
  caseAudit: (caseId: string) => request<AuditEvent[]>(`/investigations/${encodeURIComponent(caseId)}/audit`),
  caseStr: (caseId: string) => request<any>(`/investigations/${encodeURIComponent(caseId)}/str`),
  updateCaseStr: (caseId: string, payload: { section: string; text: string; actor_comment?: string; action_taken?: string | null; officer_determination?: string | null }) =>
    request<{ ok: boolean }>(`/investigations/${encodeURIComponent(caseId)}/str`, { method: 'PATCH', body: JSON.stringify(payload) }),

  caseEvidence: (caseId: string) => request<CaseEvidenceItem[]>(`/evidence/${encodeURIComponent(caseId)}/items`),
  addCaseNote: (caseId: string, payload: { name: string; kind?: string; source?: string; linked_entity_ids?: string[] }) =>
    request<CaseEvidenceItem>(`/evidence/${encodeURIComponent(caseId)}/notes`, { method: 'POST', body: JSON.stringify(payload) }),
  linkCaseEvidence: (caseId: string, evidenceId: number, entityId: string) =>
    request<CaseEvidenceItem>(`/evidence/${encodeURIComponent(caseId)}/items/${evidenceId}/link`, { method: 'POST', body: JSON.stringify({ entity_id: entityId }) }),
  uploadCaseEvidence: (caseId: string, file: File, linkedEntityId?: string) => {
    const form = new FormData()
    form.append('file', file)
    if (linkedEntityId) form.append('linked_entity_id', linkedEntityId)
    return request<{ case_id: string; filename: string; chunks_indexed: number; item: CaseEvidenceItem }>(`/evidence/${encodeURIComponent(caseId)}/upload`, { method: 'POST', body: form })
  },
  searchEvidence: (caseId: string, q: string, k = 5) => request<{ case_id: string; query: string; results: Array<{ content: string; score?: number; source_name?: string; chunk_index?: number }> }>(`/evidence/${encodeURIComponent(caseId)}/search?q=${encodeURIComponent(q)}&k=${k}`),

  audit: (limit = 200, caseId?: string) => request<AuditEvent[]>(`/api/audit?limit=${limit}${caseId ? `&case_id=${encodeURIComponent(caseId)}` : ''}`),

  rules: () => request<{ rules: Record<string, { description?: string; enabled?: boolean; [k: string]: unknown }> }>('/rules'),
  updateRule: (ruleId: string, patch: { enabled?: boolean; description?: string }) => request<any>(`/rules/${encodeURIComponent(ruleId)}`, { method: 'PATCH', body: JSON.stringify(patch) }),

  strFilings: () => request<StrFiling[]>('/api/str'),
  strFunnel: () => request<Record<string, number>>('/api/str/funnel'),
  createStrDraft: (payload: { case_id: string; narrative: string }) => request<any>('/api/str/draft', { method: 'POST', body: JSON.stringify(payload) }),
  submitStr: (filingId: number, regulatorRef: string) =>
    request<any>(`/api/str/${filingId}/submit`, { method: 'POST', body: JSON.stringify({ regulator_ref: regulatorRef }) }),
  acknowledgeStr: (filingId: number) => request<any>(`/api/str/${filingId}/acknowledge`, { method: 'POST' }),
  decideStr: (filingId: number, payload: { approved: boolean; reason?: string }) =>
    request<any>(`/api/str/${filingId}/decision`, { method: 'POST', body: JSON.stringify(payload) }),
  recordStrOutcome: (filingId: number, payload: { outcome: StrOutcome; notes?: string }) =>
    request<any>(`/api/str/${filingId}/outcome`, { method: 'POST', body: JSON.stringify(payload) }),

  scans: {
    mule: () => request<MuleIndicator[]>('/api/scans/mule'),
    structuring: () => request<StructuringHit[]>('/api/scans/structuring'),
    layering: (maxHops = 4) => request<LayeringChain[]>(`/api/scans/layering?max_hops=${maxHops}`),
  },

  assistant: {
    context: () => request<AssistantContext>('/api/assistant/context'),
    ask: (payload: AssistantAskRequest) =>
      request<AssistantResponse>('/api/assistant/ask', { method: 'POST', body: JSON.stringify(payload) }),
  },

  intelligenceForEntity: (entityId: string) =>
    request<IntelligenceEntry[]>(`/api/intelligence/${encodeURIComponent(entityId)}`),

  edd: {
    list: () => request<EddActionItem[]>('/api/edd'),
    request: (payload: { account_id: string; action: EddActionKind; reason: string }) =>
      request<any>('/api/edd/request', { method: 'POST', body: JSON.stringify(payload) }),
    approve: (requestId: number) => request<any>(`/api/edd/${requestId}/approve`, { method: 'POST' }),
    execute: (requestId: number) => request<any>(`/api/edd/${requestId}/execute`, { method: 'POST' }),
    bulkBlock: (payload: { account_ids: string[]; reason: string }) =>
      request<any>('/api/edd/bulk-block', { method: 'POST', body: JSON.stringify(payload) }),
  },

  evaluation: {
    datasets: () => request<{ datasets: EvaluationDataset[] }>('/evaluation/datasets'),
    run: (datasetName: string, save = true) =>
      request<Record<string, unknown>>(`/evaluation/run/${encodeURIComponent(datasetName)}?save=${save}`, { method: 'POST' }),
    metrics: (datasetName: string) =>
      request<Record<string, unknown>>(`/evaluation/metrics/${encodeURIComponent(datasetName)}`),
  },

  jobs: {
    runPipeline: () => request<any>('/jobs/run-pipeline', { method: 'POST' }),
    generateStr: (caseId: string, entityId: string) => request<any>(`/jobs/generate-str?case_id=${encodeURIComponent(caseId)}&entity_id=${encodeURIComponent(entityId)}`, { method: 'POST' }),
  },

  platform: {
    status: () => request<any>('/api/platform/status'),
    database: () => request<any>('/api/platform/database'),
    cacheStatus: () => request<any>('/api/platform/cache/status'),
    cacheSet: (payload: { key: string; value: unknown; ttl_seconds?: number }) => request<any>('/api/platform/cache/set', { method: 'POST', body: JSON.stringify(payload) }),
    cacheGet: (key: string) => request<any>(`/api/platform/cache/get?key=${encodeURIComponent(key)}`),
    notificationsTest: (payload: { entity_id?: string; score?: number; rule_hits?: string[]; send?: boolean }) => request<any>('/api/platform/notifications/test', { method: 'POST', body: JSON.stringify(payload) }),
    s3Status: () => request<any>('/api/platform/integrations/s3/status'),
    detectionRules: () => request<any>('/api/platform/detection/rules'),
    evaluateTransaction: (payload: { transaction: Record<string, unknown>; entity_id?: string | null }) => request<any>('/api/platform/detection/evaluate', { method: 'POST', body: JSON.stringify(payload) }),
    riskScore: (payload: { entity_id: string; findings: Array<Record<string, unknown>> }) => request<any>('/api/platform/risk/score', { method: 'POST', body: JSON.stringify(payload) }),
    validateTransactions: (records: Array<Record<string, unknown>>) => request<any>('/api/platform/validation/transactions', { method: 'POST', body: JSON.stringify({ records }) }),
    parseSource: (payload: { source_type: 'ewallet' | 'ecommerce'; path: string }) => request<any>('/api/platform/ingestion/parse', { method: 'POST', body: JSON.stringify(payload) }),
    entitySchemas: () => request<any>('/api/platform/entities/schemas'),
    orchestrationRoles: () => request<any>('/api/platform/orchestration/roles'),
    guardrailCheck: (payload: { text: string; audience?: 'internal' | 'customer' | 'regulator' }) => request<any>('/api/platform/harness/guardrails/check', { method: 'POST', body: JSON.stringify(payload) }),
    observability: () => request<any>('/api/platform/observability/summary'),
    workers: () => request<any>('/api/platform/workers/status'),
    entityResolution: (entityId?: string) => request<any>(`/api/platform/analysis/entity-resolution${entityId ? `?entity_id=${encodeURIComponent(entityId)}` : ''}`),
    transactionFlow: (accountId: string) => request<any>(`/api/platform/analysis/transaction-flow/${encodeURIComponent(accountId)}`),
    embed: (text: string) => request<any>('/api/platform/retrieval/embed', { method: 'POST', body: JSON.stringify({ text }) }),
    reportingStatus: () => request<any>('/api/platform/reporting/status'),
  },

  mcp: {
    status: () => request<any>('/mcp/status'),
  },

  intelligence: {
    configStatus: () => request<any>('/api/intelligence/config/status'),
    list: (params?: { limit?: number; category?: string; entity_id?: string }) => {
      const q = new URLSearchParams()
      if (params?.limit) q.set('limit', String(params.limit))
      if (params?.category) q.set('category', params.category)
      if (params?.entity_id) q.set('entity_id', params.entity_id)
      const s = q.toString()
      return request<any[]>(`/api/intelligence${s ? `?${s}` : ''}`)
    },
    piiScan: (payload: { text: string; redact?: boolean }) => request<any>('/api/intelligence/pii/scan', { method: 'POST', body: JSON.stringify(payload) }),
  },

  agents: {
    list: () => request<any>('/agents'),
    capabilities: () => request<any>('/agents/capabilities'),
    skills: () => request<any>('/agents/skills'),
    models: () => request<any>('/agents/models'),
  },

  graph: { status: () => request<any>('/graph/status') },
  rag: { status: () => request<any>('/rag/status') },
  health: () => request<any>('/health'),
}
