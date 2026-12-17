import type { ReactNode } from 'react';
import { useSessionStore } from '@/stores/sessionStore';
import { EmptyBlock } from '@/components/dashboard/primitives';

export function ProtectedRoute({ children, roles }: { children: ReactNode; roles?: string[] }) {
  const user = useSessionStore((s) => s.user);
  if (!roles || roles.length === 0) return <>{children}</>;
  const userRoles = (user as any)?.roles || ((user as any)?.role ? [(user as any).role] : []);
  const ok = roles.some((r) => userRoles.includes(r));
  if (!ok) {
    return <EmptyBlock title="Access restricted" detail={`This view requires one of: ${roles.join(', ')}. Backend authorization is still enforced on protected actions.`} />;
  }
  return <>{children}</>;
}
