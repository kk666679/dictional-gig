export type NavKey = 'overview' | 'transactions' | 'alerts' | 'entities' | 'cases' | 'network' | 'risk' | 'evidence' | 'str' | 'admin'

export interface PageProps {
  query: string
  selectedEntityId: string | null
  setSelectedEntityId: (id: string | null) => void
  selectedCaseId: string | null
  setSelectedCaseId: (id: string | null) => void
  onOpenEntity: (entityId: string) => void
  onOpenCase: (caseId: string) => void
  navigate: (key: NavKey) => void
}
