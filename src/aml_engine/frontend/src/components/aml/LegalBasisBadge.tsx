import type { LegalBasis } from '@/types/aml';
import { cn } from '@/lib/utils';

export function LegalBasisBadge({ basis }: { basis: LegalBasis | null | undefined }) {
  if (!basis) return <span className="text-[10px] text-slate-500">No legal basis provided</span>;
  const tone = basis.status === 'settled' ? 'border-emerald-500/30 bg-emerald-500/10 text-emerald-700 dark:text-emerald-300'
    : basis.status === 'contested' ? 'border-amber-500/30 bg-amber-500/10 text-amber-700 dark:text-amber-300'
    : 'border-slate-300 dark:border-slate-600 bg-slate-500/10 text-slate-600 dark:text-slate-300';
  const title = [basis.authority, basis.note].filter(Boolean).join(' — ') || undefined;
  return (
    <span title={title} className={cn('inline-flex items-center gap-1 rounded-md border px-2 py-0.5 text-[10px] font-semibold', tone)}>
      {basis.statute} §{basis.section} · {basis.jurisdiction} · {basis.status}
    </span>
  );
}
