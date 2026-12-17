import { cn } from '@/lib/utils'
import { complianceStageLabel, assertSafeComplianceTerm } from '@/lib/terminology'
import type { ComplianceStage } from '@/types/aml'

const STAGE_CLASS: Record<string, string> = {
  active: 'bg-emerald-500/12 text-emerald-700 dark:text-emerald-300 border-emerald-500/30',
  under_review: 'bg-amber-500/12 text-amber-700 dark:text-amber-300 border-amber-500/30',
  temporary_restriction: 'bg-orange-500/12 text-orange-700 dark:text-orange-300 border-orange-500/30',
  str_filed: 'bg-cyan-500/12 text-cyan-700 dark:text-cyan-300 border-cyan-500/30',
  confirmed_illicit: 'bg-red-500/12 text-red-700 dark:text-red-300 border-red-500/30',
  cleared: 'bg-slate-500/10 text-slate-700 dark:text-slate-300 border-slate-500/30',
}

export function ComplianceStageBadge({ stage, className }: { stage: ComplianceStage | string | null | undefined; className?: string }) {
  const key = String(stage || '').toLowerCase();
  const label = complianceStageLabel(key);
  assertSafeComplianceTerm(label, 'ComplianceStageBadge');
  return (
    <span className={cn('inline-flex items-center rounded-md border px-2 py-0.5 text-[10px] font-semibold tracking-wide whitespace-nowrap', STAGE_CLASS[key] || 'bg-slate-500/10 text-slate-600 dark:text-slate-300 border-slate-500/30', className)}>
      {label}
    </span>
  );
}
