import { useMemo } from 'react';
import { useSessionStore } from '@/stores/sessionStore';

export type GuardedAction =
  | 'record_compliance_transition'
  | 'approve_str'
  | 'submit_str'
  | 'close_false_positive';

export function useComplianceGuard(_entityId: string | null | undefined, action: GuardedAction) {
  const user = useSessionStore((s) => s.user);
  const role = String((user as any)?.role || (user as any)?.roles?.[0] || '').toLowerCase();

  return useMemo(() => {
    const isComplianceOfficer = role === 'compliance_officer' || role === 'admin';
    const isSeniorAnalyst = role === 'senior_analyst' || isComplianceOfficer;
    const isAnalyst = role === 'analyst' || isSeniorAnalyst;

    const allowed =
      action === 'record_compliance_transition' ? isComplianceOfficer :
      action === 'approve_str' ? isComplianceOfficer :
      action === 'submit_str' ? isComplianceOfficer :
      action === 'close_false_positive' ? isSeniorAnalyst :
      isAnalyst;

    return {
      allowed,
      role,
      reason: allowed ? null : 'Insufficient role for this action. Backend authorization is still required.',
      // BLOCKED: entity-specific preconditions (EDD/STR/screening) require backend endpoints.
      preconditionsAvailable: false,
    };
  }, [action, role]);
}
