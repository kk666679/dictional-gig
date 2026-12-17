import { AlertTriangle, Info, ShieldAlert } from 'lucide-react'
import { cn } from '@/lib/utils'
import { assertSafeComplianceTerm, complianceStageLabel, safeDisplayLabel } from '@/lib/terminology'

export function RiskBadge({ level, score }: { level?: string | null; score?: number | null }) {
  const raw = (level || (score == null ? 'UNASSESSED' : score >= 75 ? 'HIGH' : score >= 45 ? 'MEDIUM' : score >= 20 ? 'LOW' : 'MINIMAL')).toUpperCase()
  const l = raw === 'UNASSESSED' ? 'UNASSESSED' : raw
  const cls =
    l === 'HIGH' ? 'bg-red-500/12 text-red-600 dark:text-red-300 border-red-500/30' :
    l === 'MEDIUM' ? 'bg-amber-500/12 text-amber-700 dark:text-amber-300 border-amber-500/30' :
    l === 'LOW' ? 'bg-emerald-500/12 text-emerald-700 dark:text-emerald-300 border-emerald-500/30' :
    l === 'MINIMAL' ? 'bg-cyan-500/12 text-cyan-700 dark:text-cyan-300 border-cyan-500/30' :
    'bg-slate-500/10 text-slate-600 dark:text-slate-300 border-slate-500/30'
  const label = safeDisplayLabel(l, 'RiskBadge')
  return <span className={cn('inline-flex items-center gap-1 rounded-md border px-2 py-0.5 text-[10px] font-semibold tracking-wide', cls)}>{label}{score != null ? <span className="font-mono opacity-80">{Math.round(score)}</span> : null}</span>
}

export function StatusBadge({ status }: { status: string }) {
  const s = String(status || '').toUpperCase()
  // Compliance-stage internal values must never leak.
  const stageMap: Record<string, string> = {
    CONFIRMED_ILLICIT: complianceStageLabel('confirmed_illicit'),
    UNDER_REVIEW: 'UNDER REVIEW',
    TEMPORARY_RESTRICTION: 'TEMPORARY RESTRICTION',
    STR_FILED: 'STR FILED',
  }
  const display = stageMap[s] || s.replaceAll('_', ' ') || 'UNKNOWN'
  assertSafeComplianceTerm(display, 'StatusBadge')
  const cls =
    ['OPEN', 'NEW', 'PENDING', 'DRAFT', 'REVIEW_REQUIRED', 'ACTIVE'].includes(s) ? 'bg-amber-500/12 text-amber-700 dark:text-amber-300 border-amber-500/30' :
    ['CLOSED', 'FILED', 'ACKNOWLEDGED', 'COMPLETED', 'RESOLVED', 'DISMISSED', 'NO_ACTION', 'CLOSED_NO_ACTION', 'CLEARED'].includes(s) ? 'bg-emerald-500/12 text-emerald-700 dark:text-emerald-300 border-emerald-500/30' :
    ['ESCALATED', 'CRITICAL', 'PROSECUTED', 'UNDER_INVESTIGATION', 'HIGH', 'CONFIRMED_ILLICIT'].includes(s) ? 'bg-red-500/12 text-red-600 dark:text-red-300 border-red-500/30' :
    ['IN_REVIEW', 'UNDER_REVIEW', 'APPROVED', 'STR_FILED', 'TEMPORARY_RESTRICTION'].includes(s) ? 'bg-cyan-500/12 text-cyan-700 dark:text-cyan-300 border-cyan-500/30' :
    'bg-slate-500/10 text-slate-600 dark:text-slate-300 border-slate-500/30'
  return <span className={cn('inline-flex items-center rounded-md border px-2 py-0.5 text-[10px] font-semibold tracking-wide whitespace-nowrap', cls)}>{display}</span>
}

export function SeverityPill({ severity }: { severity: 'critical' | 'warning' | 'info' | string }) {
  const safe = assertSafeComplianceTerm(String(severity || ''), 'SeverityPill')
  const map = {
    critical: { cls: 'text-red-600 dark:text-red-300 bg-red-500/10 border-red-500/20', Icon: ShieldAlert },
    warning: { cls: 'text-amber-700 dark:text-amber-300 bg-amber-500/10 border-amber-500/20', Icon: AlertTriangle },
    info: { cls: 'text-cyan-700 dark:text-cyan-300 bg-cyan-500/10 border-cyan-500/20', Icon: Info },
  } as const
  const m = map[(safe as keyof typeof map)] || map.info
  const Icon = m.Icon
  return <span className={cn('inline-flex items-center gap-1 rounded-md border px-2 py-0.5 text-[10px] font-semibold uppercase', m.cls)}><Icon size={11} />{safe}</span>
}
