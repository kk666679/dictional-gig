import type {
  AlertItem,
  CaseEvidenceItem,
  DashboardSummary,
  EntityDetail,
  FlowGraphResponse,
  InvestigationCase,
  TopEntity,
  TransactionItem,
} from '../types/graph'

const API_BASE = import.meta.env.VITE_API_BASE ?? ''

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const headers = new Headers(init?.headers ?? {})
  const hasBody = init?.body !== undefined && init?.body !== null
  const isForm = typeof FormData !== 'undefined' && init?.body instanceof FormData
  if (hasBody && !isForm && !headers.has('Content-Type')) headers.set('Content-Type', 'application/json')

  const res = await fetch(`${API_BASE}${path}`, {
    credentials: 'include',
    ...init,
    headers,
  })

  if (res.status === 401) {
    throw new Error('AUTH_REQUIRED')
  }
  if (!res.ok) {
    const text = await res.text().catch(() => '')
    throw new Error(text || `Request failed (${res.status})`)
  }
  return (await res.json()) as T
}

export const amlApi = {
  summary: () => request<DashboardSummary>('/api/dashboard/summary'),
  flowGraph: () => request<FlowGraphResponse>('/api/dashboard/flow-graph'),
  topEntities: (limit = 20) => request<TopEntity[]>(`/api/dashboard/top-entities?limit=${limit}`),
  recentAlerts: (limit = 50) => request<AlertItem[]>(`/api/dashboard/recent-alerts?limit=${limit}`),
  transactions: () => request<TransactionItem[]>('/transactions'),
  investigations: () => request<InvestigationCase[]>('/investigations'),
  entityDetail: (entityId: string) => request<EntityDetail>(`/api/dashboard/entity/${encodeURIComponent(entityId)}`),
  caseAudit: (caseId: string) => request<Array<{ id: number; action: string; actor: string; created_at: string | null; detail: Record<string, unknown> }>>(`/investigations/${encodeURIComponent(caseId)}/audit`),
  caseEvidence: (caseId: string) => request<CaseEvidenceItem[]>(`/evidence/${encodeURIComponent(caseId)}/items`),
  addCaseNote: (caseId: string, payload: { name: string; kind?: string; source?: string; linked_entity_ids?: string[] }) =>
    request<CaseEvidenceItem>(`/evidence/${encodeURIComponent(caseId)}/notes`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  linkCaseEvidence: (caseId: string, evidenceId: number, entityId: string) =>
    request<CaseEvidenceItem>(`/evidence/${encodeURIComponent(caseId)}/items/${evidenceId}/link`, {
      method: 'POST',
      body: JSON.stringify({ entity_id: entityId }),
    }),
  uploadCaseEvidence: (caseId: string, file: File, linkedEntityId?: string) => {
    const form = new FormData()
    form.append('file', file)
    if (linkedEntityId) form.append('linked_entity_id', linkedEntityId)
    return request<{ case_id: string; filename: string; chunks_indexed: number; item: CaseEvidenceItem }>(
      `/evidence/${encodeURIComponent(caseId)}/upload`,
      { method: 'POST', body: form },
    )
  },
  login: (username: string, password: string) =>
    request<{ access_token: string; username: string; roles: string[] }>('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ username, password }),
    }),
}
