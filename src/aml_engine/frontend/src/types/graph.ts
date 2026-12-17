/**
 * Canonical graph-domain types.
 *
 * API DTOs (transactions, alerts, cases, flow-graph payloads, entity detail)
 * live canonically in `./aml` and are re-exported here for backwards
 * compatibility with existing `types/graph` imports. Do not redeclare them.
 */
export type {
  AlertItem,
  AuditEvent,
  CaseEvidenceItem,
  DashboardSummary,
  EntityDetail,
  FlowGraphResponse,
  InvestigationCase,
  TopEntity,
  TransactionItem,
} from './aml'

export type EntityKind = 'customer' | 'account' | 'company' | 'transaction' | 'alert'

/** Indicator badges displayed in relationship tables. Only rendered when backend data supplies them. */
export type IndicatorCode = 'SAN' | 'JUR' | 'PEP' | 'STRUCTURING' | 'SAR' | 'MULE'

export type GraphRiskBand = 'HIGH' | 'MEDIUM' | 'LOW' | 'MINIMAL' | 'UNASSESSED'

/**
 * Node data for the investigation canvas.
 *
 * Provenance rule (see flowGraphAdapter): every field must trace to a
 * backend signal. `riskScore`/`suspected` come from the flow-graph payload,
 * `jurisdiction` may only be set from explicitly present intelligence data.
 * Missing risk is `riskScore: undefined` + `riskBand: 'UNASSESSED'` — never
 * an invented score.
 */
export type GraphNodeData = {
  label: string
  kind: EntityKind
  entityId: string
  riskScore?: number
  riskBand?: GraphRiskBand
  suspected?: boolean
  isHighRisk?: boolean
  jurisdiction?: string
  amount?: number
  currency?: string
  ruleId?: string
  status?: string
  subtitle?: string
  sourceAccount?: string
  destinationAccount?: string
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
