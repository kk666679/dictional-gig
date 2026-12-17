import { lazy, Suspense, useEffect, useMemo, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { BellRing, CheckCircle2, Eye, ShieldAlert, XCircle } from 'lucide-react'
import { amlApi } from '@/services/amlApi'
import type { PageProps } from './types'

import { PageHeader, Panel, LoadingBlock, EmptyBlock, ErrorBlock, MetricCard } from '@/components/dashboard/primitives'
import { StatusBadge } from '@/components/dashboard/badges'
import { Input } from '@/components/ui/input'
import { Button } from '@/components/ui/button'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { Textarea } from '@/components/ui/textarea'
import { cn } from '@/lib/utils'
import { shortId } from '@/lib/format'
const AmlCopilotPanel = lazy(() =>
  import('@/features/ai-investigation/components/AmlCopilotPanel').then((module) => ({ default: module.AmlCopilotPanel }))
)

const TRIAGE = ['NEW', 'ACKNOWLEDGED', 'ESCALATED', 'DISMISSED'] as const

function evidenceEntries(evidence: Record<string, unknown>) {
  return Object.entries(evidence || {}).filter(([, v]) => v !== null && v !== undefined && v !== '')
}

export default function AlertsPage({ query, onOpenEntity, onOpenCase, navigate }: PageProps) {
  const qc = useQueryClient()
  const alerts = useQuery({ queryKey: ['alerts'], queryFn: amlApi.alerts, refetchInterval: 20000 })
  const [local, setLocal] = useState('')
  const [status, setStatus] = useState('all')
  const [rule, setRule] = useState('all')
  const [selectedId, setSelectedId] = useState<number | null>(null)
  const [reason, setReason] = useState('')
  const [live, setLive] = useState('Disconnected')

  useEffect(() => {
    const es = new EventSource('/api/dashboard/stream')
    es.onopen = () => setLive('Live')
    es.onerror = () => setLive('Reconnecting')
    es.addEventListener('finding', () => { qc.invalidateQueries({ queryKey: ['alerts'] }); qc.invalidateQueries({ queryKey: ['summary'] }) })
    es.addEventListener('tick', () => setLive('Live'))
    return () => es.close()
  }, [qc])

  const rules = useMemo(() => Array.from(new Set((alerts.data || []).map((a) => a.rule_id))).sort(), [alerts.data])
  const rows = useMemo(() => {
    const q = `${query} ${local}`.trim().toLowerCase()
    return (alerts.data || []).filter((a) => {
      const hay = [a.id, a.rule_id, a.entity_id, a.transaction_id, a.triage_status, JSON.stringify(a.evidence)].join(' ').toLowerCase()
      if (q && !hay.includes(q)) return false
      if (status !== 'all' && (a.triage_status || 'NEW') !== status) return false
      if (rule !== 'all' && a.rule_id !== rule) return false
      return true
    })
  }, [alerts.data, query, local, status, rule])

  const selected = rows.find((r) => r.id === selectedId) || rows[0] || null
  useEffect(() => { if (!selectedId && rows[0]) setSelectedId(rows[0].id) }, [rows, selectedId])

  const triage = useMutation({
    mutationFn: (payload: { id: number; status: string; reason: string }) => amlApi.triageAlert(payload.id, payload.status, payload.reason),
    onSuccess: (res) => {
      setReason('')
      qc.invalidateQueries({ queryKey: ['alerts'] })
      qc.invalidateQueries({ queryKey: ['summary'] })
      qc.invalidateQueries({ queryKey: ['recent-alerts'] })
      if (res.case_id) onOpenCase(res.case_id)
    },
  })

  const counts = useMemo(() => {
    const all = alerts.data || []
    return {
      total: all.length,
      untriaged: all.filter((a) => (a.triage_status || 'NEW') === 'NEW').length,
      escalated: all.filter((a) => a.triage_status === 'ESCALATED').length,
      dismissed: all.filter((a) => a.triage_status === 'DISMISSED').length,
    }
  }, [alerts.data])

  const actionError = triage.error as Error | undefined

  return (
    <div className="p-3 sm:p-4 space-y-4">
      <PageHeader
        title="Alerts & Detection"
        subtitle="Centralized rule-triggered alerts with explainable evidence. Triage actions are recorded for audit and can escalate to an investigation case."
        actions={<div className="flex items-center gap-2"><span className={cn('text-[11px] px-2 py-1 rounded-md border', live === 'Live' ? 'text-emerald-700 dark:text-emerald-300 border-emerald-500/30 bg-emerald-500/10' : 'text-amber-700 dark:text-amber-300 border-amber-500/30 bg-amber-500/10')}>{live} updates</span><Button variant="outline" className="h-9" onClick={() => alerts.refetch()}>Refresh</Button></div>}
      />

      <div className="grid grid-cols-2 xl:grid-cols-4 gap-3">
        <MetricCard label="Open Alerts" value={counts.total} hint="Review-required findings" icon={<BellRing size={16} />} />
        <MetricCard label="Untriaged" value={counts.untriaged} hint="Needs analyst decision" icon={<ShieldAlert size={16} />} tone={counts.untriaged > 0 ? 'warn' : 'ok'} />
        <MetricCard label="Escalated" value={counts.escalated} hint="Promoted to case workflow" icon={<CheckCircle2 size={16} />} tone={counts.escalated > 0 ? 'danger' : 'default'} />
        <MetricCard label="Dismissed" value={counts.dismissed} hint="Reviewed with no escalation" icon={<XCircle size={16} />} />
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-12 gap-4">
        <Panel title="Alert Queue" subtitle="Filter by rule, triage status, or entity/transaction." className="xl:col-span-7" contentClassName="p-0">
          <div className="p-3 border-b border-slate-200 dark:border-slate-800 grid grid-cols-1 md:grid-cols-3 gap-2">
            <Input value={local} onChange={(e) => setLocal(e.target.value)} placeholder="Search alert, rule, entity..." className="h-9 bg-white dark:bg-[#0a1220]" />
            <Select value={status} onValueChange={setStatus}><SelectTrigger className="h-9 bg-white dark:bg-[#0a1220]"><SelectValue placeholder="Status" /></SelectTrigger><SelectContent><SelectItem value="all">All statuses</SelectItem>{TRIAGE.map((s) => <SelectItem key={s} value={s}>{s}</SelectItem>)}</SelectContent></Select>
            <Select value={rule} onValueChange={setRule}><SelectTrigger className="h-9 bg-white dark:bg-[#0a1220]"><SelectValue placeholder="Rule" /></SelectTrigger><SelectContent><SelectItem value="all">All rules</SelectItem>{rules.map((r) => <SelectItem key={r} value={r}>{r}</SelectItem>)}</SelectContent></Select>
          </div>
          {alerts.isLoading ? <LoadingBlock /> : alerts.error ? <ErrorBlock message={(alerts.error as Error).message} onRetry={() => alerts.refetch()} /> : !rows.length ? <EmptyBlock detail="No alerts match the current filters." /> : (
            <div className="overflow-auto">
              <Table>
                <TableHeader><TableRow className="border-slate-200 dark:border-slate-800 hover:bg-transparent"><TableHead className="text-[10px]">Rule</TableHead><TableHead className="text-[10px]">Entity</TableHead><TableHead className="text-[10px]">Transaction</TableHead><TableHead className="text-[10px]">Triage</TableHead><TableHead className="text-[10px] text-right">Inspect</TableHead></TableRow></TableHeader>
                <TableBody>
                  {rows.map((a) => (
                    <TableRow key={a.id} className={cn('border-slate-200/80 dark:border-slate-800/80 cursor-pointer', selected?.id === a.id && 'bg-cyan-500/5')} onClick={() => setSelectedId(a.id)}>
                      <TableCell className="font-mono text-[11px] text-cyan-700 dark:text-cyan-300">{a.rule_id}</TableCell>
                      <TableCell className="text-[11px]">{a.entity_id ? <button className="hover:underline text-slate-800 dark:text-slate-200" onClick={(e) => { e.stopPropagation(); onOpenEntity(a.entity_id!) }}>{shortId(a.entity_id, 24)}</button> : <span className="text-slate-500">—</span>}</TableCell>
                      <TableCell className="font-mono text-[11px] text-slate-600 dark:text-slate-400">{shortId(a.transaction_id, 18)}</TableCell>
                      <TableCell><StatusBadge status={a.triage_status || 'NEW'} /></TableCell>
                      <TableCell className="text-right"><Button size="sm" variant="ghost" className="h-7 text-[10px]" onClick={(e) => { e.stopPropagation(); setSelectedId(a.id) }}><Eye size={12} className="mr-1" />View</Button></TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </div>
          )}
        </Panel>

        <Panel title="Alert Detail & Explainability" subtitle="Evidence supporting the selected finding. Automated findings require analyst review." className="xl:col-span-5">
          {!selected ? <EmptyBlock title="No alert selected" detail="Select an alert from the queue to inspect evidence." /> : (
            <div className="space-y-4">
              <div className="flex flex-wrap items-center gap-2">
                <span className="font-mono text-sm text-cyan-700 dark:text-cyan-300">{selected.rule_id}</span>
                <StatusBadge status={selected.triage_status || 'NEW'} />
                {selected.entity_id && <Button size="sm" variant="outline" className="h-7 text-[10px]" onClick={() => onOpenEntity(selected.entity_id!)}>Open entity</Button>}
                {selected.entity_id && <Button size="sm" variant="outline" className="h-7 text-[10px]" onClick={() => { onOpenEntity(selected.entity_id!); navigate('network') }}>View in network</Button>}
              </div>
              <div className="grid grid-cols-2 gap-3 text-[11px]">
                <div><div className="text-slate-500 dark:text-slate-400">Finding ID</div><div className="font-mono text-slate-800 dark:text-slate-200 mt-0.5">{selected.id}</div></div>
                <div><div className="text-slate-500 dark:text-slate-400">Transaction</div><div className="font-mono text-slate-800 dark:text-slate-200 mt-0.5 break-all">{selected.transaction_id || '—'}</div></div>
                <div className="col-span-2"><div className="text-slate-500 dark:text-slate-400">Entity</div><div className="font-mono text-slate-800 dark:text-slate-200 mt-0.5 break-all">{selected.entity_id || '—'}</div></div>
              </div>

              <div>
                <div className="text-[11px] font-semibold text-slate-800 dark:text-slate-200 mb-2">Rule Evidence</div>
                <div className="rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-900/40 divide-y divide-slate-200 dark:divide-slate-800">
                  {evidenceEntries(selected.evidence).length === 0 ? <div className="p-3 text-[11px] text-slate-500">No structured evidence fields provided.</div> : evidenceEntries(selected.evidence).map(([k, v]) => (
                    <div key={k} className="p-3 flex flex-col sm:flex-row sm:items-start gap-1 sm:gap-3">
                      <div className="text-[10px] uppercase tracking-wide text-slate-500 dark:text-slate-400 sm:w-40 shrink-0">{k.replaceAll('_', ' ')}</div>
                      <div className="text-[11px] text-slate-800 dark:text-slate-200 font-mono break-all">{typeof v === 'object' ? JSON.stringify(v) : String(v)}</div>
                    </div>
                  ))}
                </div>
              </div>

              <div className="space-y-2">
                <div className="text-[11px] font-semibold text-slate-800 dark:text-slate-200">Analyst Triage Action</div>
                <Textarea value={reason} onChange={(e) => setReason(e.target.value)} placeholder="Reason / disposition note (recommended for audit trail)..." className="min-h-[80px] bg-white dark:bg-[#0a1220] text-xs" />
                {actionError && <div className="text-[11px] text-red-600 dark:text-red-300">{actionError.message.includes('401') ? 'Sign in required to triage alerts.' : actionError.message}</div>}
                <div className="flex flex-wrap gap-2">
                  <Button size="sm" variant="outline" disabled={triage.isPending} onClick={() => triage.mutate({ id: selected.id, status: 'ACKNOWLEDGED', reason })}>Acknowledge</Button>
                  <Button size="sm" variant="outline" disabled={triage.isPending} onClick={() => triage.mutate({ id: selected.id, status: 'DISMISSED', reason })}>Dismiss</Button>
                  <Button size="sm" className="bg-red-600 hover:bg-red-500 text-white" disabled={triage.isPending} onClick={() => triage.mutate({ id: selected.id, status: 'ESCALATED', reason })}>Escalate to Case</Button>
                </div>
                <p className="text-[10px] text-slate-500 dark:text-slate-400">Escalation creates/links an investigation case when an entity is present. Decisions are auditable.</p>
              </div>
            </div>
          )}
        </Panel>
      </div>

      <div className="h-[520px]">
        <Suspense fallback={<div className="h-full rounded-lg border border-slate-200 dark:border-slate-800 flex items-center justify-center text-sm text-slate-500">Loading copilot…</div>}>
          <AmlCopilotPanel
            entityId={selected?.entity_id ?? undefined}
            contextLabel={selected ? `${selected.rule_id} · ${selected.entity_id || selected.transaction_id || ''}` : undefined}
          />
        </Suspense>
      </div>
    </div>
  )
}
