import type { ReactNode } from 'react'
import { AlertTriangle, Loader2 } from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { cn } from '@/lib/utils'
import { assertSafeComplianceTerm } from '@/lib/terminology'

export function PageHeader({ title, subtitle, actions }: { title: string; subtitle?: string; actions?: ReactNode }) {
  assertSafeComplianceTerm(title, 'PageHeader.title')
  if (subtitle) assertSafeComplianceTerm(subtitle, 'PageHeader.subtitle')
  return (
    <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
      <div className="min-w-0">
        <h1 className="text-lg sm:text-xl font-semibold tracking-tight text-slate-900 dark:text-slate-100">{title}</h1>
        {subtitle ? <p className="mt-1 text-sm text-slate-600 dark:text-slate-400 max-w-3xl">{subtitle}</p> : null}
      </div>
      {actions ? <div className="flex items-center gap-2 flex-wrap">{actions}</div> : null}
    </div>
  )
}

export function MetricCard({ label, value, hint, tone = 'default', icon }: { label: string; value: ReactNode; hint?: string; tone?: 'default' | 'warn' | 'danger' | 'ok' | 'info'; icon?: ReactNode }) {
  assertSafeComplianceTerm(label, 'MetricCard.label')
  if (hint) assertSafeComplianceTerm(hint, 'MetricCard.hint')
  if (typeof value === 'string') assertSafeComplianceTerm(value, 'MetricCard.value')
  const toneCls = tone === 'danger' ? 'text-red-600 dark:text-red-300' : tone === 'warn' ? 'text-amber-700 dark:text-amber-300' : tone === 'ok' ? 'text-emerald-700 dark:text-emerald-300' : tone === 'info' ? 'text-cyan-700 dark:text-cyan-300' : 'text-slate-900 dark:text-slate-100'
  return (
    <Card className="bg-white/80 dark:bg-[#101a2b]/80 border-slate-200/80 dark:border-slate-700/60 shadow-sm">
      <CardContent className="p-4">
        <div className="flex items-start justify-between gap-3">
          <div className="min-w-0">
            <div className="text-[11px] uppercase tracking-wide text-slate-500 dark:text-slate-400">{label}</div>
            <div className={cn('mt-2 text-2xl font-semibold font-mono tracking-tight', toneCls)}>{value}</div>
            {hint ? <div className="mt-1 text-[11px] text-slate-500 dark:text-slate-400">{hint}</div> : null}
          </div>
          {icon ? <div className="h-9 w-9 rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-900/60 flex items-center justify-center text-slate-500 dark:text-slate-300 shrink-0">{icon}</div> : null}
        </div>
      </CardContent>
    </Card>
  )
}

export function Panel({ title, subtitle, actions, children, className, contentClassName }: { title: string; subtitle?: string; actions?: ReactNode; children: ReactNode; className?: string; contentClassName?: string }) {
  assertSafeComplianceTerm(title, 'Panel.title')
  if (subtitle) assertSafeComplianceTerm(subtitle, 'Panel.subtitle')
  return (
    <Card className={cn('bg-white/80 dark:bg-[#101a2b]/80 border-slate-200/80 dark:border-slate-700/60 shadow-sm min-w-0', className)}>
      <CardHeader className="py-3 px-4 border-b border-slate-200/70 dark:border-slate-800/80">
        <div className="flex flex-col gap-2 sm:flex-row sm:items-start sm:justify-between">
          <div className="min-w-0">
            <CardTitle className="text-xs font-semibold tracking-wider text-slate-800 dark:text-slate-200 uppercase">{title}</CardTitle>
            {subtitle ? <div className="mt-1 text-[11px] text-slate-500 dark:text-slate-400">{subtitle}</div> : null}
          </div>
          {actions ? <div className="flex items-center gap-2 flex-wrap">{actions}</div> : null}
        </div>
      </CardHeader>
      <CardContent className={cn('p-4', contentClassName)}>{children}</CardContent>
    </Card>
  )
}

export function LoadingBlock({ label = 'Loading data…' }: { label?: string }) {
  assertSafeComplianceTerm(label, 'LoadingBlock')
  return (
    <div className="flex items-center justify-center gap-2 py-10 text-sm text-slate-500 dark:text-slate-400">
      <Loader2 size={16} className="animate-spin" /> <span>{label}</span>
    </div>
  )
}

export function EmptyBlock({ title = 'No records found', detail }: { title?: string; detail?: string }) {
  assertSafeComplianceTerm(title, 'EmptyBlock.title')
  if (detail) assertSafeComplianceTerm(detail, 'EmptyBlock.detail')
  return (
    <div className="py-10 text-center">
      <div className="text-sm font-medium text-slate-700 dark:text-slate-200">{title}</div>
      {detail ? <div className="mt-1 text-xs text-slate-500 dark:text-slate-400">{detail}</div> : null}
    </div>
  )
}

export function ErrorBlock({ message, onRetry }: { message: string; onRetry?: () => void }) {
  return (
    <div className="rounded-lg border border-red-500/25 bg-red-500/5 p-4">
      <div className="flex items-start gap-2 text-red-700 dark:text-red-300">
        <AlertTriangle size={16} className="mt-0.5 shrink-0" />
        <div className="min-w-0">
          <div className="text-sm font-medium">Unable to load data</div>
          <div className="mt-1 text-xs opacity-90 break-words">{message}</div>
          {onRetry ? <Button size="sm" variant="outline" className="mt-3 h-7 text-[11px]" onClick={onRetry}>Retry</Button> : null}
        </div>
      </div>
    </div>
  )
}
