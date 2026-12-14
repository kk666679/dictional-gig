export type EntityKind = 'customer' | 'account' | 'company' | 'transaction' | 'alert'

export type GraphNodeData = {
  label: string
  kind: EntityKind
  entityId: string
  riskScore?: number
  riskBand?: 'LOW' | 'MEDIUM' | 'HIGH' | 'MINIMAL' | 'UNASSESSED'
  suspected?: boolean
  amount?: number
  currency?: string
  ruleId?: string
  status?: string
  subtitle?: string
  raw?: unknown
  hypothesis?: boolean
  [key: string]: unknown
}

export type GraphEdgeData = {
  label?: string
  amount?: number
  count?: number
  kind: 'transfer' | 'ownership' | 'association' | 'hypothesis'
  hypothesis?: boolean
  [key: string]: unknown
}

export interface FlowGraphResponse {
  nodes: Array<{
    id: string
    label: string
    type: string
    suspected: boolean
    risk: number
  }>
  edges: Array<{
    source: string
    target: string
    amount: number
    count: number
  }>
}

export interface TopEntity {
  entity_id: string
  name: string
  score: number
  classification: 'HIGH' | 'MEDIUM' | 'LOW' | 'MINIMAL'
  suspected: boolean
}

export interface AlertItem {
  id: number
  rule_id: string
  transaction_id: string | null
  entity_id: string | null
  evidence: Record<string, unknown>
  triage_status: string
}

export interface TransactionItem {
  transaction_id: string
  source_account: string
  destination_account: string
  amount: number
  currency: string
  transaction_time: string
  payment_channel: string
  transaction_reference: string | null
  merchant_id: string | null
  transaction_purpose: string | null
}

export interface InvestigationCase {
  case_id: string
  entity_id: string
  status: string
  notes: string
  created_at: string | null
}

export interface DashboardSummary {
  transactions_total: number
  amount_total: number
  alerts_open: number
  alerts_untriaged: number
  high_risk_entities: number
  cases_open: number
  entities_tracked: number
  avg_risk: number
  recent_transactions_24h: number
  pending_compliance_actions: number
}

export interface EntityDetail {
  entity_id: string
  case_id: string | null
  company: {
    company_name: string
    business_type: string | null
    registration_number: string | null
    suspected_gambling_link: boolean
    owner_id: string | null
    merchant_id: string | null
  } | null
  risk: {
    score: number
    classification: string
    explanation: Record<string, unknown>
  } | null
  findings: Array<{
    id: number
    rule_id: string
    status: string
    evidence: Record<string, unknown>
    triage_status: string
  }>
  transaction_count: number
  transaction_total: number
  recent_transactions: Array<{
    id: string
    amount: number
    from: string
    to: string
    time: string
  }>
}

export interface EvidenceItem {
  id: string
  name: string
  kind: 'document' | 'note' | 'transaction' | 'screenshot'
  source?: string
  linkedEntityIds: string[]
  addedAt: string
  caseId?: string
  storagePath?: string | null
  contentType?: string | null
  createdBy?: string
}

export interface CaseEvidenceItem {
  id: number
  case_id: string
  name: string
  kind: string
  source?: string
  storage_path?: string | null
  content_type?: string | null
  linked_entity_ids: string[]
  created_by?: string
  created_at: string | null
}

export interface AuditEvent {
  id: string
  at: string
  actor: string
  action: string
  detail: string
}
