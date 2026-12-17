/**
 * AML frontend foundation types.
 * Mirrors/extends backend contracts where verified; fields not backed by backend are marked VERIFY/BLOCKED.
 */

export type RiskTier = 'MINIMAL' | 'LOW' | 'MEDIUM' | 'HIGH';

export type EntityType =
  | 'ewallet'
  | 'gambling_operator'
  | 'ecommerce'
  | 'account'
  | 'company'
  | 'merchant'
  | 'payment_initiator';

export type AlertStatus =
  | 'OPEN'
  | 'REVIEW_REQUIRED'
  | 'INVESTIGATING'
  | 'ESCALATED'
  | 'CLOSED_FALSE_POSITIVE'
  | 'CLOSED_CONFIRMED';

export type RuleId =
  | 'AML-001'
  | 'AML-002'
  | 'AML-003'
  | 'AML-004'
  | 'AML-005'
  | 'AML-006'
  | 'AML-007'
  | 'AML-008'
  | 'AML-009'
  | 'AML-010'
  | 'AML-011';

export type DueDiligenceTier = 'SDD' | 'CDD' | 'EDD';

export type AuditProcedure =
  | 'inspection'
  | 'external_confirmation'
  | 'inquiry'
  | 'recalculation'
  | 'observation';

export type ComplianceStage =
  | 'active'
  | 'under_review'
  | 'temporary_restriction'
  | 'str_filed'
  | 'confirmed_illicit'
  | 'cleared';

export type UserRole =
  | 'analyst'
  | 'senior_analyst'
  | 'compliance_officer'
  | 'admin';

export interface LegalBasis {
  statute: string;
  section: string;
  jurisdiction: string;
  status: 'settled' | 'contested' | 'superseded';
  authority?: string;
  note?: string;
}

export interface DormancyMetrics {
  dormant_days: number;
  reactivation_at: string;
  post_reactivation_velocity: number;
  pre_dormancy_velocity: number;
  ratio: number;
}

export interface RuleEvidence {
  rule_id: RuleId;
  rule_name: string;
  contribution: number;
  severity: 'LOW' | 'MEDIUM' | 'HIGH';
  summary: string;
  details?: Record<string, unknown>;
  legal_basis?: LegalBasis;
  dormancy_metrics?: DormancyMetrics;
}

export interface RiskAssessment {
  score: number;
  tier: RiskTier;
  contributions: RuleEvidence[];
  computed_at: string;
  disclaimer: string;
}

export interface MerchantAggregate {
  merchant_id: string;
  merchant_name: string;
  merchant_category_code?: string;
  merchant_category_label?: string;
  window: string;
  transaction_count: number;
  total_volume: number;
  avg_ticket_size: number;
  category_median_ticket: number;
  count_ratio_to_category: number;
  ticket_ratio_to_category: number;
  night_transaction_ratio: number;
  triggered_rules: RuleId[];
  explanation?: string;
}

export interface Transaction {
  id: string;
  source_account: string;
  destination_account: string;
  amount: number;
  currency: string;
  timestamp: string;
  status?: string;
  merchant_category_code?: string;
  merchant_category_label?: string;
  declared_business_type?: string;
  time_bucket?: string;
  is_night_transaction?: boolean;
  category_median_amount?: number;
  related_party_indicator?: boolean;
  arms_length_assessment?: 'arms_length' | 'related_party' | 'unknown';
  arms_length_explanation?: string;
  risk_tier?: RiskTier;
}

export interface Operator {
  operator_id: string;
  name: string;
  role?: string;
  linked_entity_id?: string;
}

export interface DDCheckItem {
  id: string;
  label: string;
  procedure: AuditProcedure;
  status: 'pending' | 'completed' | 'not_applicable' | 'failed';
  evidence_ids: string[];
  completed_by?: string | null;
  completed_at?: string | null;
  notes?: string | null;
}

export interface DueDiligenceState {
  tier: DueDiligenceTier;
  assignment_basis?: string;
  items: DDCheckItem[];
  completed_at?: string | null;
  reviewer?: string | null;
}

export interface ScreeningHit {
  hit_id: string;
  type: 'sanctions' | 'pep' | 'litigation' | 'bankruptcy' | 'adverse_media';
  source: string;
  matched_name: string;
  confidence: number;
  status: 'uncleared' | 'cleared' | 'false_positive';
  cleared_by?: string | null;
  cleared_at?: string | null;
  clearance_rationale?: string | null;
  supporting_evidence_ids?: string[];
}

export interface ScreeningResults {
  sanctions: ScreeningHit[];
  pep: ScreeningHit[];
  litigation: ScreeningHit[];
  bankruptcy: ScreeningHit[];
  adverse_media: ScreeningHit[];
}

export interface SourceOfFunds {
  declared_source?: string;
  verified_source?: string;
  verification_status: 'unverified' | 'partially_verified' | 'verified' | 'inconsistent';
  verified_by?: string | null;
  verified_at?: string | null;
  evidence_ids: string[];
  outcome?: string | null;
  explanation?: string | null;
}

export interface ComplianceBasis {
  legal_basis?: LegalBasis;
  policy_basis?: string;
}

export interface ComplianceStageTransition {
  id: string;
  entity_id: string;
  previous_stage: ComplianceStage;
  new_stage: ComplianceStage;
  actor_id: string;
  actor_role: UserRole | string;
  timestamp: string;
  rationale: string;
  evidence_ids: string[];
  str_reference?: string | null;
  corroboration_reference?: string | null;
  preconditions?: Record<string, unknown>;
  legal_or_policy_basis?: string | null;
  case_id?: string | null;
}

export interface ExternalIntelligenceSignal {
  id: string;
  source: string;
  category: string;
  title: string;
  summary?: string;
  severity?: 'LOW' | 'MEDIUM' | 'HIGH';
  received_at: string;
  jurisdiction?: string;
  reference?: string;
}

export type TransactionalFinding =
  | {
      type: 'pass_through';
      entity_id: string;
      detected_at: string;
      severity: 'LOW' | 'MEDIUM' | 'HIGH';
      evidence_ids: string[];
      metrics: { inflow_amount: number; outflow_amount: number; retention_ratio: number; window_hours: number; counterparties: number };
    }
  | {
      type: 'structuring';
      entity_id: string;
      detected_at: string;
      severity: 'LOW' | 'MEDIUM' | 'HIGH';
      evidence_ids: string[];
      metrics: { transaction_count: number; total_amount: number; threshold_amount: number; window_hours: number; average_amount: number };
    }
  | {
      type: 'profile_mismatch';
      entity_id: string;
      detected_at: string;
      severity: 'LOW' | 'MEDIUM' | 'HIGH';
      evidence_ids: string[];
      metrics: { declared_profile: string; observed_pattern: string; mismatch_score: number; anomaly_count: number };
    }
  | {
      type: 'high_risk_counterparty';
      entity_id: string;
      detected_at: string;
      severity: 'LOW' | 'MEDIUM' | 'HIGH';
      evidence_ids: string[];
      metrics: { counterparty_id: string; counterparty_risk_tier: RiskTier; exposure_amount: number; transaction_count: number };
    };

export interface DeviceLinkage {
  device_id: string;
  ip_address?: string | null;
  geolocation?: string | null;
  linked_entity_ids: string[];
  first_seen: string;
  last_seen: string;
  concurrent_sessions?: number;
  notes?: string;
}

export interface RegulatoryReference {
  jurisdiction: string;
  regulator: string;
  statute: string;
  sections: string[];
  investigation_authority?: string;
  scope_note?: string;
  jurisprudence_status?: 'settled' | 'contested' | 'superseded' | 'unknown';
  // VERIFY: All statutory/regulatory references must be verified against official sources before production use.
}

export interface STRDraft {
  id: string;
  case_id: string;
  status: 'draft' | 'pending_approval' | 'approved' | 'submitted' | 'rejected';
  jurisdiction: string;
  narrative?: string;
  predicate_offence_references: RegulatoryReference[];
  created_by?: string;
  created_at?: string;
  updated_at?: string;
  submitted_by?: string | null;
  submitted_at?: string | null;
}

export interface EvidenceDocument {
  id: string | number;
  case_id?: string | null;
  name: string;
  kind: string;
  source?: string;
  procedure_type?: AuditProcedure | string | null;
  uploaded_by?: string | null;
  uploaded_at?: string | null;
  mime_type?: string | null;
  file_size?: number | null;
  sha256?: string | null;
  linked_entity_ids?: string[];
  storage_path?: string | null;
}

export interface ComplianceTransitionPayload {
  new_stage: ComplianceStage;
  rationale: string;
  evidence_ids: string[];
  corroboration_reference?: string;
  str_reference?: string;
  case_id?: string;
  legal_or_policy_basis?: string;
}

export interface AlertRecord {
  id: number | string;
  rule_id: RuleId | string;
  entity_id?: string | null;
  transaction_id?: string | null;
  status: AlertStatus | string;
  triage_status?: string;
  evidence?: Record<string, unknown>;
  created_at?: string;
  severity?: 'LOW' | 'MEDIUM' | 'HIGH' | string;
}

export interface EntityProfile {
  entity_id: string;
  entity_type?: EntityType | string;
  name?: string;
  risk_assessment?: RiskAssessment | null;
  risk?: { score: number; classification: string; explanation?: Record<string, unknown> } | null;
  compliance_stage?: ComplianceStage | string;
  due_diligence?: DueDiligenceState | null;
  screening?: ScreeningResults | null;
  source_of_funds?: SourceOfFunds | null;
  findings?: TransactionalFinding[];
  device_linkages?: DeviceLinkage[];
  operators?: Operator[];
  external_signals?: ExternalIntelligenceSignal[];
  compliance_transitions?: ComplianceStageTransition[];
}

export const RISK_DISCLAIMER =
  'Risk assessment is an investigative indicator, not proof of criminal activity.';

export const DEVICE_LINKAGE_DISCLAIMER =
  'Device linkage is a supporting signal — shared devices can occur legitimately.';

export function isRiskTier(v: unknown): v is RiskTier {
  return v === 'MINIMAL' || v === 'LOW' || v === 'MEDIUM' || v === 'HIGH';
}

export function isRuleId(v: unknown): v is RuleId {
  return typeof v === 'string' && /^AML-\d{3}$/.test(v);
}

export function isComplianceStage(v: unknown): v is ComplianceStage {
  return ['active', 'under_review', 'temporary_restriction', 'str_filed', 'confirmed_illicit', 'cleared'].includes(String(v));
}

export function validateRiskAssessment(value: unknown): { ok: true; value: RiskAssessment } | { ok: false; errors: string[] } {
  const errors: string[] = [];
  if (!value || typeof value !== 'object') return { ok: false, errors: ['Risk assessment must be an object'] };
  const v = value as Record<string, unknown>;
  if (typeof v.score !== 'number' || !Number.isFinite(v.score) || v.score < 0 || v.score > 100) errors.push('score must be a number between 0 and 100');
  if (!isRiskTier(v.tier)) errors.push('tier must be a valid RiskTier');
  if (typeof v.computed_at !== 'string' || !v.computed_at) errors.push('computed_at is required');
  if (typeof v.disclaimer !== 'string' || !v.disclaimer.trim()) errors.push('disclaimer is required');
  if (!Array.isArray(v.contributions)) errors.push('contributions must be an array');
  else {
    let sum = 0;
    v.contributions.forEach((c, i) => {
      if (!c || typeof c !== 'object') { errors.push(`contributions[${i}] must be an object`); return; }
      const ce = c as Record<string, unknown>;
      if (!isRuleId(ce.rule_id)) errors.push(`contributions[${i}].rule_id is invalid`);
      if (typeof ce.rule_name !== 'string' || !ce.rule_name) errors.push(`contributions[${i}].rule_name is required`);
      if (typeof ce.contribution !== 'number' || !Number.isFinite(ce.contribution) || ce.contribution < 0 || ce.contribution > 100) errors.push(`contributions[${i}].contribution must be 0-100`);
      else sum += ce.contribution;
      if (!['LOW', 'MEDIUM', 'HIGH'].includes(String(ce.severity))) errors.push(`contributions[${i}].severity is invalid`);
      if (typeof ce.summary !== 'string' || !ce.summary) errors.push(`contributions[${i}].summary is required`);
      const lb = ce.legal_basis as Record<string, unknown> | undefined;
      if (lb != null) {
        if (typeof lb !== 'object') errors.push(`contributions[${i}].legal_basis must be object`);
        else {
          if (!lb.statute || typeof lb.statute !== 'string') errors.push(`contributions[${i}].legal_basis.statute is required`);
          if (!lb.section || typeof lb.section !== 'string') errors.push(`contributions[${i}].legal_basis.section is required`);
          if (!lb.jurisdiction || typeof lb.jurisdiction !== 'string') errors.push(`contributions[${i}].legal_basis.jurisdiction is required`);
          if (!['settled', 'contested', 'superseded'].includes(String(lb.status))) errors.push(`contributions[${i}].legal_basis.status is invalid`);
        }
      }
    });
    if (typeof v.score === 'number' && Number.isFinite(v.score) && sum > 0 && sum - 0.01 > v.score) {
      errors.push('contribution total cannot exceed overall score');
    }
  }
  if (errors.length) return { ok: false, errors };
  return { ok: true, value: value as RiskAssessment };
}

/* ------------------------------------------------------------------ */
/* API DTOs (canonical request/response contracts for services/amlApi) */
/* Restored alongside the foundation types above; keep both sections.  */
/* ------------------------------------------------------------------ */

export interface DashboardSummary {
  transactions_total: number
  amount_total: number
  alerts_open: number
  alerts_untriaged: number
  alerts_escalated?: number
  high_risk_entities: number
  cases_open: number
  cases_without_str?: number
  entities_tracked: number
  avg_risk?: number
  delta_transactions?: number
  delta_alerts?: number
  live_at?: string
  customers_total?: number
  suspected_entities?: number
  sanctions_screening_matches?: number
  pep_screening_matches?: number
  adverse_media_items?: number
  edd_pending_reviews?: number
  edd_open_actions?: number
  str_drafts: number
  str_filed: number
  pending_compliance_actions?: number
  recent_transactions_24h?: number
  [key: string]: unknown
}

export interface FlowGraphResponse {
  nodes: Array<{ id: string; label: string; type: string; suspected: boolean; risk: number }>
  edges: Array<{ source: string; target: string; amount: number; count: number }>
}

export interface TopEntity { entity_id: string; name: string; classification: 'HIGH' | 'MEDIUM' | 'LOW' | 'MINIMAL' | 'UNASSESSED'; score: number; suspected: boolean }

export interface AlertItem {
  id: number
  rule_id: string
  entity_id?: string | null
  transaction_id?: string | null
  status?: string
  triage_status: string
  evidence: Record<string, unknown>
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

export interface AuditEvent {
  /** Backend audit rows expose numeric ids; synthetic UI events may use strings. */
  id: number | string
  case_id?: string
  action: string
  actor: string
  detail: Record<string, unknown>
  created_at: string | null
}

export interface CaseEvidenceItem {
  id: number
  case_id: string
  name: string
  kind: string
  source?: string | null
  storage_path?: string | null
  content_type?: string | null
  linked_entity_ids?: string[]
  created_by?: string | null
  created_at?: string | null
}

export interface StrFiling { id: number; case_id: string; status: string; regulator_ref?: string | null; outcome?: string | null }

export interface RiskDistributionItem { name: string; value: number }

/** GET /api/dashboard/trends response object (parallel day/label/count series). */
export interface TrendPoint { labels: string[]; counts: number[]; amounts: number[]; alerts: number[] }

export interface InsightItem {
  kind: string
  title: string
  detail: string
  count: number
  severity?: string
}

/** Canonical entity detail payload: GET /api/dashboard/entity/{entity_id} */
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
  findings: AlertItem[]
  transaction_count: number
  transaction_total: number
  recent_transactions: Array<{ id: string; amount: number; from: string; to: string; time: string }>
}

/** GET /api/intelligence/{entity_id} — only legitimate source for country/PEP-style flags. */
export interface IntelligenceEntry {
  source: string
  category: string
  title: string
  detail?: string
  severity: string
  external_ref?: string | null
  received_at: string | null
}

/** Verified contract: POST /api/assistant/ask (schemas/assistant.py) */
export interface AssistantAskRequest {
  question: string
  entity_id?: string
  case_id?: string
  use_rag?: boolean
  use_agents?: boolean
}

export interface AssistantResponse {
  question: string
  answer: string
  evidence: unknown[]
  sources: Array<Record<string, unknown>>
  agent_plan: string[]
  warnings: string[]
  disclaimer: string
  snapshot: Record<string, unknown>
  llm_enabled: boolean
}

export interface AssistantContext {
  status: string
  llm_enabled: boolean
  rag_enabled: boolean
  snapshot: Record<string, unknown>
  disclaimer: string
}

/** GET /api/dashboard/edd-summary */
export interface EddSummary {
  total: number
  by_status: Record<string, number>
  by_action: Record<string, number>
}

/** GET /api/edd — EDDActionModel row */
export interface EddActionItem {
  id: number
  account_id: string
  action: string
  status: string
  approved_by: string | null
  requested_by: string | null
}

export type EddActionKind = 'RESTRICT' | 'BLOCK' | 'CLOSE' | 'LIFT'

/** GET /api/dashboard/mule-map and /api/scans/mule (analysis/mule_analysis.py) */
export interface MuleIndicator {
  account_id: string
  fan_in: number
  fan_out: number
  avg_hold_hours: number
  txn_count_24h: number
  round_amount_ratio: number
  mule_score: number
}

/** GET /api/dashboard/structuring-timeline and /api/scans/structuring */
export interface StructuringHit {
  account_id: string
  threshold: number
  txn_count: number
  aggregate: number
  window_start: string
  window_end: string
  evidence: { amounts: number[]; ids: string[] }
}

/** GET /api/scans/layering (analysis/layering_analysis.py) */
export interface LayeringChain {
  path: string[]
  amount: number
  duration_hours: number
  hops: number
  txn_ids: string[]
}

export type StrOutcome = 'PROSECUTED' | 'CLOSED_NO_ACTION' | 'UNDER_INVESTIGATION'

/** GET /evaluation/datasets */
export interface EvaluationDataset { name: string; path: string }
