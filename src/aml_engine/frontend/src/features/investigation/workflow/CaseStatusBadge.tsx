import { CheckCircle2, Clock, AlertOctagon, FileSearch, XCircle, ShieldCheck } from 'lucide-react';

export type CaseStatus = 'New' | 'Under Review' | 'Escalated' | 'Investigation' | 'Closed' | 'False Positive';

/**
 * Map a raw backend status string to a canonical case status.
 * Returns null for unknown values — callers must render the raw status
 * neutrally instead of inventing a lifecycle stage.
 */
export function toCaseStatus(raw: string | null | undefined): CaseStatus | null {
  if (!raw) return null;
  const s = raw.trim().toUpperCase();
  if (s === 'OPEN' || s === 'NEW') return 'New';
  if (s === 'CLOSED') return 'Closed';
  if (s === 'ESCALATED') return 'Escalated';
  if (s === 'UNDER_REVIEW' || s === 'UNDER REVIEW' || s === 'IN_REVIEW') return 'Under Review';
  if (s === 'INVESTIGATION' || s === 'INVESTIGATING') return 'Investigation';
  if (s === 'FALSE POSITIVE' || s === 'FALSE_POSITIVE') return 'False Positive';
  return null;
}

interface Props {
  status: string;
  size?: 'sm' | 'md';
}

export const CaseStatusBadge = ({ status, size = 'md' }: Props) => {
  const config = {
    'New': { color: 'text-cyan-400 bg-cyan-900/30 border-cyan-500/50', icon: Clock },
    'Under Review': { color: 'text-amber-400 bg-amber-900/30 border-amber-500/50', icon: FileSearch },
    'Escalated': { color: 'text-red-400 bg-red-900/30 border-red-500/50', icon: AlertOctagon },
    'Investigation': { color: 'text-fuchsia-400 bg-fuchsia-900/30 border-fuchsia-500/50', icon: ShieldCheck },
    'Closed': { color: 'text-emerald-400 bg-emerald-900/30 border-emerald-500/50', icon: CheckCircle2 },
    'False Positive': { color: 'text-gray-400 bg-gray-900/30 border-gray-600/50', icon: XCircle },
  } as const;

  const canonical = toCaseStatus(status);
  const entry = canonical
    ? { label: canonical, ...config[canonical] }
    : { label: status || 'Unknown', color: 'text-gray-600 dark:text-gray-300 bg-gray-500/10 border-gray-500/40', icon: Clock };

  const { color, icon: Icon, label } = entry;

  return (
    <span className={`
      inline-flex items-center gap-1.5 rounded-md border font-semibold uppercase tracking-wider
      ${size === 'sm' ? 'px-2 py-0.5 text-[9px]' : 'px-2.5 py-1 text-[11px]'}
      ${color}
    `}>
      <Icon size={size === 'sm' ? 10 : 12} />
      {label}
    </span>
  );
};
