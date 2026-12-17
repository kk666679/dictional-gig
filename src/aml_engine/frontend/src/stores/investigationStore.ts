import { create } from 'zustand'
import type { AuditEvent, CaseEvidenceItem, EvidenceItem, InvestigationCase } from '../types/graph'

export interface AuthUser {
  username: string
  display_name: string
  roles: string[]
}

interface InvestigationState {
  authUser: AuthUser | null
  setAuthUser: (user: AuthUser | null) => void
  cases: InvestigationCase[]
  setCases: (cases: InvestigationCase[]) => void
  activeCaseId: string | null
  setActiveCase: (id: string | null) => void
  evidence: EvidenceItem[]
  setEvidence: (items: EvidenceItem[]) => void
  addEvidence: (item: EvidenceItem) => void
  linkEvidence: (evidenceId: string, nodeId: string) => void
  addAudit: (event: AuditEvent) => void
  audit: AuditEvent[]
  search: string
  setSearch: (value: string) => void
}

export const useInvestigationStore = create<InvestigationState>((set) => ({
  authUser: null,
  setAuthUser: (user) => set({ authUser: user }),
  cases: [],
  setCases: (cases) => set({ cases }),
  activeCaseId: null,
  setActiveCase: (id) => set({ activeCaseId: id }),
  evidence: [],
  setEvidence: (items) => set({ evidence: items }),
  addEvidence: (item) => set((state) => {
    const rest = state.evidence.filter((e) => e.id !== item.id)
    return { evidence: [...rest, item] }
  }),
  linkEvidence: (evidenceId, nodeId) => set((state) => ({
    evidence: state.evidence.map((e) =>
      e.id === evidenceId
        ? { ...e, linkedEntityIds: e.linkedEntityIds.includes(nodeId) ? e.linkedEntityIds : [...e.linkedEntityIds, nodeId] }
        : e
    ),
  })),
  addAudit: (event) => set((state) => ({ audit: [...state.audit, event] })),
  audit: [],
  search: '',
  setSearch: (value) => set({ search: value }),
}))

export function mapCaseEvidence(item: CaseEvidenceItem): EvidenceItem {
  return {
    id: String(item.id),
    name: item.name,
    kind: (item.kind as EvidenceItem['kind']) ?? 'document',
    source: item.source ?? undefined,
    linkedEntityIds: item.linked_entity_ids ?? [],
    addedAt: item.created_at ?? new Date().toISOString(),
    caseId: item.case_id,
    storagePath: item.storage_path ?? undefined,
    contentType: item.content_type ?? undefined,
    createdBy: item.created_by ?? undefined,
  }
}
