import { useMemo } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Activity, AlertTriangle, ArrowRight, Building2, FileSearch, Landmark, Radar, ShieldAlert } from 'lucide-react'
import { amlApi } from '@/services/amlApi'
import type { PageProps } from './types'
import { PageHeader, MetricCard, Panel, LoadingBlock, EmptyBlock, ErrorBlock } from '@/components/dashboard/primitives'
import { RiskBadge, StatusBadge, SeverityPill } from '@/components/dashboard/badges'
import { Button } from '@/components/ui/button'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { cn } from '@/lib/utils'
import { ExecutiveKpiStrip, TypologyFunnel, type TypologyRow } from '@/features/command-center/components/CommandCenterWidgets'
import { CorridorShareDonuts, NetworkTreeCenterpiece, type ShareDonut } from '@/features/command-center/components/CommandCenterVisuals'

function fmtMoney(v: number, currency = 'USD') {
  try { return new Intl.NumberFormat('en-US', { style: 'currency', currency, maximumFractionDigits: 0 }).format(v) } catch { return `${currency} ${Math.round(v).toLocaleString()}` }
}
function fmtNum(v: number) { return new Intl.NumberFormat('en-US').format(v) }

export default function OverviewPage({ onOpenEntity, onOpenCase, navigate }: PageProps) {
  const summary = useQuery({ queryKey: ['summary'], queryFn: amlApi.summary, refetchInterval: 30000 })
  const trends = useQuery({ queryKey: ['trends', 30], queryFn: () => amlApi.trends(30) })
  const dist = useQuery({ queryKey: ['risk-dist'], queryFn: amlApi.riskDistribution })
  const top = useQuery({ queryKey: ['top-entities', 8], queryFn: () => amlApi.topEntities(8) })
  const alerts = useQuery({ queryKey: ['recent-alerts', 8], queryFn: () => amlApi.recentAlerts(8) })
  const insights = useQuery({ queryKey: ['insights'], queryFn: amlApi.insights })
  const cases = useQuery({ queryKey: ['cases'], queryFn: amlApi.investigations })
  const scanMule = useQuery({ queryKey: ['scan-mule'], queryFn: () => amlApi.scans.mule() })
  const scanStructuring = useQuery({ queryKey: ['scan-structuring'], queryFn: () => amlApi.scans.structuring() })
  const scanLayering = useQuery({ queryKey: ['scan-layering'], queryFn: () => amlApi.scans.layering() })
  const txQ = useQuery({ queryKey: ['transactions'], queryFn: amlApi.transactions })

  const typologyRows: TypologyRow[] = (() => {
    const s = summary.data
    const items = [
      { name: 'Structuring clusters', value: scanStructuring.data?.length ?? 0, color: 'bg-cyan-500' },
      { name: 'Mule account signals', value: scanMule.data?.length ?? 0, color: 'bg-violet-500' },
      { name: 'Layering chains', value: scanLayering.data?.length ?? 0, color: 'bg-red-500' },
      { name: 'Open alerts', value: s?.alerts_open ?? 0, color: 'bg-amber-500' },
      { name: 'High-risk entities', value: s?.high_risk_entities ?? 0, color: 'bg-orange-500' },
    ]
    const max = Math.max(1, ...items.map((i) => i.value))
    return items.map((i) => ({ ...i, pct: (i.value / max) * 100 }))
  })()

  const shareDonuts: ShareDonut[] = (() => {
    const total = txQ.data?.length || 0
    const byChannel = new Map<string, number>()
    for (const t of txQ.data || []) byChannel.set(t.payment_channel || 'unknown', (byChannel.get(t.payment_channel || 'unknown') || 0) + 1)
    const top = [...byChannel.entries()].sort((a, b) => b[1] - a[1])[0]
    const distTotal = (dist.data || []).reduce((a, b) => a + b.value, 0)
    const elevated = (dist.data || []).filter((d) => d.name === 'HIGH' || d.name === 'MEDIUM').reduce((a, b) => a + b.value, 0)
    return [
      {
        a: total && top ? (top[1] / total) * 100 : null,
        b: total && top ? 100 - (top[1] / total) * 100 : null,
        labelA: top ? `${top[0]} share` : 'Top channel',
        labelB: 'Other channels',
        colorA: '#22d3ee',
        colorB: '#334155',
      },
      {
        a: distTotal ? (elevated / distTotal) * 100 : null,
        b: distTotal ? 100 - (elevated / distTotal) * 100 : null,
        labelA: 'HIGH + MEDIUM risk',
        labelB: 'LOW + MINIMAL',
        colorA: '#ef4444',
        colorB: '#334155',
      },
    ]
  })()

  const maxCount = Math.max(1, ...(trends.data?.counts || [1]))
  const distTotal = Math.max(1, (dist.data || []).reduce((a, b) => a + b.value, 0))
  const recentCases = useMemo(() => (cases.data || []).slice(0, 6), [cases.data])

  return (
    <div className="p-3 sm:p-4 space-y-4">
      <PageHeader
        title="AML Monitoring Overview"
        subtitle="Executive view of transaction monitoring, rule-triggered alerts, entity risk, and investigation workload. Metrics are based on system records and require analyst validation."
        actions={<Button variant="outline" className="h-9" onClick={() => { summary.refetch(); trends.refetch(); dist.refetch(); top.refetch(); alerts.refetch(); insights.refetch(); cases.refetch() }}>Refresh</Button>}
      />

      {summary.isLoading ? <LoadingBlock label="Loading monitoring summary…" /> : summary.error ? <ErrorBlock message={(summary.error as Error).message} onRetry={() => summary.refetch()} /> : summary.data && (
        <div className="grid grid-cols-2 xl:grid-cols-6 gap-3">
          <MetricCard label="Transactions Monitored" value={fmtNum(summary.data.transactions_total)} hint={`${fmtMoney(summary.data.amount_total)} total value`} icon={<Landmark size={16} />} tone="info" />
          <MetricCard label="Open Alerts" value={fmtNum(summary.data.alerts_open)} hint={`${fmtNum(summary.data.alerts_untriaged)} untriaged`} icon={<AlertTriangle size={16} />} tone={summary.data.alerts_untriaged > 0 ? 'warn' : 'default'} />
          <MetricCard label="High-Risk Entities" value={fmtNum(summary.data.high_risk_entities)} hint={`${fmtNum(summary.data.entities_tracked)} entities tracked`} icon={<ShieldAlert size={16} />} tone={summary.data.high_risk_entities > 0 ? 'danger' : 'ok'} />
          <MetricCard label="Open Cases" value={fmtNum(summary.data.cases_open)} hint={`${fmtNum(summary.data.cases_without_str || 0)} without STR draft`} icon={<FileSearch size={16} />} />
          <MetricCard label="Pending Actions" value={fmtNum(summary.data.pending_compliance_actions || 0)} hint="Triage, EDD, and case follow-up" icon={<Activity size={16} />} tone={(summary.data.pending_compliance_actions || 0) > 0 ? 'warn' : 'ok'} />
          <MetricCard label="24h Volume" value={fmtNum(summary.data.recent_transactions_24h || 0)} hint={`Avg risk ${summary.data.avg_risk?.toFixed?.(1) ?? '0.0'}`} icon={<Radar size={16} />} />
        </div>
      )}

      {summary.data && (
        <ExecutiveKpiStrip
          gauges={[
            {
              value: (summary.data.str_drafts + summary.data.str_filed) > 0 ? (summary.data.str_filed / (summary.data.str_drafts + summary.data.str_filed)) * 100 : null,
              label: 'STR Conversion Rate',
              sub: `${summary.data.str_filed} filed · ${summary.data.str_drafts} drafts`,
              color: '#22d3ee',
            },
            {
              value: summary.data.entities_tracked > 0 ? (summary.data.high_risk_entities / summary.data.entities_tracked) * 100 : null,
              label: 'High-Risk Exposure',
              sub: `${summary.data.high_risk_entities} of ${summary.data.entities_tracked} entities`,
              color: '#f59e0b',
            },
          ]}
          tiles={[
            { label: 'Transactions Monitored', value: fmtMoney(summary.data.amount_total), tone: 'text-cyan-600 dark:text-cyan-300' },
            { label: 'Open Alerts', value: fmtNum(summary.data.alerts_open), tone: 'text-amber-600 dark:text-amber-300', widthPct: summary.data.alerts_open > 0 ? 65 : 0 },
            { label: 'STRs Filed', value: fmtNum(summary.data.str_filed), tone: 'text-red-600 dark:text-red-300' },
            { label: 'Pending Actions', value: fmtNum(summary.data.pending_compliance_actions || 0), tone: 'text-emerald-600 dark:text-emerald-300', widthPct: (summary.data.pending_compliance_actions || 0) > 0 ? 50 : 0 },
          ]}
        />
      )}

      <div className="grid grid-cols-1 xl:grid-cols-12 gap-4">
        <div className="xl:col-span-4 min-w-0"><TypologyFunnel rows={typologyRows} /></div>
        <div className="xl:col-span-4 min-w-0"><CorridorShareDonuts donuts={shareDonuts} /></div>
        <div className="xl:col-span-4 min-w-0">
          <NetworkTreeCenterpiece
            items={[
              { label: 'Mule account signals', value: scanMule.data?.length ?? '—' },
              { label: 'Structuring clusters', value: scanStructuring.data?.length ?? '—' },
              { label: 'Layering chains', value: scanLayering.data?.length ?? '—' },
              { label: 'Open alerts', value: summary.data?.alerts_open ?? '—' },
              { label: 'Open cases', value: summary.data?.cases_open ?? '—' },
            ]}
          />
        </div>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-12 gap-4">
        <Panel title="Transaction Activity & Alert Trend" subtitle="Daily monitored transactions and alert signals (last 30 days)." className="xl:col-span-8" contentClassName="p-4">
          {trends.isLoading ? <LoadingBlock /> : trends.error ? <ErrorBlock message={(trends.error as Error).message} onRetry={() => trends.refetch()} /> : !trends.data?.labels?.length ? <EmptyBlock detail="No trend data available yet." /> : (
            <div className="space-y-3">
              <div className="h-56 flex items-end gap-1.5">
                {trends.data.labels.map((label, i) => {
                  const count = trends.data!.counts[i] || 0
                  const alertCount = trends.data!.alerts?.[i] || 0
                  const h = Math.max(2, (count / maxCount) * 100)
                  const ah = Math.max(0, (alertCount / Math.max(1, ...trends.data!.alerts, 1)) * 100)
                  return (
                    <div key={label} className="flex-1 min-w-0 flex flex-col items-center gap-1 h-full justify-end group">
                      <div className="w-full flex items-end gap-0.5 h-full">
                        <div className="flex-1 rounded-t bg-cyan-500/35 dark:bg-cyan-400/35 border-t border-cyan-500/60" style={{ height: `${h}%` }} title={`${label}: ${count} tx`} />
                        <div className="w-1.5 rounded-t bg-amber-500/70" style={{ height: `${Math.max(alertCount > 0 ? 4 : 0, ah)}%` }} title={`${alertCount} alerts`} />
                      </div>
                      {i % 5 === 0 && <span className="text-[9px] text-slate-500 dark:text-slate-400 truncate w-full text-center">{label.slice(5)}</span>}
                    </div>
                  )
                })}
              </div>
              <div className="flex items-center gap-4 text-[11px] text-slate-500 dark:text-slate-400">
                <span className="inline-flex items-center gap-1.5"><span className="w-2.5 h-2.5 rounded-sm bg-cyan-500/50" />Transactions</span>
                <span className="inline-flex items-center gap-1.5"><span className="w-2.5 h-2.5 rounded-sm bg-amber-500/70" />Alert signals</span>
              </div>
            </div>
          )}
        </Panel>

        <Panel title="Risk Distribution" subtitle="Current entity risk bands (latest assessment per entity)." className="xl:col-span-4">
          {dist.isLoading ? <LoadingBlock /> : dist.error ? <ErrorBlock message={(dist.error as Error).message} onRetry={() => dist.refetch()} /> : !dist.data?.length ? <EmptyBlock /> : (
            <div className="space-y-3">
              {dist.data.map((d) => {
                const pct = (d.value / distTotal) * 100
                const color = d.name === 'HIGH' ? 'bg-red-500' : d.name === 'MEDIUM' ? 'bg-amber-500' : d.name === 'LOW' ? 'bg-emerald-500' : 'bg-cyan-500'
                return (
                  <div key={d.name}>
                    <div className="flex items-center justify-between text-[11px] mb-1">
                      <span className="text-slate-700 dark:text-slate-300 font-medium">{d.name}</span>
                      <span className="font-mono text-slate-500 dark:text-slate-400">{d.value} <span className="opacity-70">({pct.toFixed(0)}%)</span></span>
                    </div>
                    <div className="h-2 rounded-full bg-slate-200 dark:bg-slate-800 overflow-hidden"><div className={cn('h-full rounded-full', color)} style={{ width: `${pct}%` }} /></div>
                  </div>
                )
              })}
              <div className="pt-2 border-t border-slate-200 dark:border-slate-800 text-[11px] text-slate-500 dark:text-slate-400">
                High/medium bands indicate elevated indicators and require review; they are not proof of wrongdoing.
              </div>
            </div>
          )}
        </Panel>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-12 gap-4">
        <Panel title="High-Priority Entities" subtitle="Top entities by current risk score. Select an entity for full profile." className="xl:col-span-5" contentClassName="p-0">
          {top.isLoading ? <LoadingBlock /> : top.error ? <ErrorBlock message={(top.error as Error).message} onRetry={() => top.refetch()} /> : !top.data?.length ? <EmptyBlock detail="No entity risk assessments available." /> : (
            <Table>
              <TableHeader>
                <TableRow className="border-slate-200 dark:border-slate-800 hover:bg-transparent">
                  <TableHead className="text-[10px]">Entity</TableHead>
                  <TableHead className="text-[10px]">Risk</TableHead>
                  <TableHead className="text-[10px]">Status</TableHead>
                  <TableHead className="text-[10px] text-right">Action</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {top.data.map((e) => (
                  <TableRow key={e.entity_id} className="border-slate-200/80 dark:border-slate-800/80 cursor-pointer" onClick={() => onOpenEntity(e.entity_id)}>
                    <TableCell>
                      <div className="min-w-0">
                        <div className="text-[12px] font-medium text-slate-900 dark:text-slate-100 truncate">{e.name}</div>
                        <div className="text-[10px] font-mono text-slate-500 dark:text-slate-400 truncate">{e.entity_id}</div>
                      </div>
                    </TableCell>
                    <TableCell><RiskBadge level={e.classification} score={e.score} /></TableCell>
                    <TableCell>{e.suspected ? <span className="text-[10px] px-2 py-0.5 rounded border border-amber-500/30 bg-amber-500/10 text-amber-700 dark:text-amber-300">Suspected link</span> : <span className="text-[10px] text-slate-500">Monitored</span>}</TableCell>
                    <TableCell className="text-right"><Button size="sm" variant="ghost" className="h-7 text-[10px]" onClick={(ev) => { ev.stopPropagation(); onOpenEntity(e.entity_id) }}>Open <ArrowRight size={12} className="ml-1" /></Button></TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
        </Panel>

        <Panel title="Recent Alerts" subtitle="Latest rule-triggered findings requiring analyst attention." className="xl:col-span-4" contentClassName="p-0">
          {alerts.isLoading ? <LoadingBlock /> : alerts.error ? <ErrorBlock message={(alerts.error as Error).message} onRetry={() => alerts.refetch()} /> : !alerts.data?.length ? <EmptyBlock detail="No open alerts." /> : (
            <Table>
              <TableHeader>
                <TableRow className="border-slate-200 dark:border-slate-800 hover:bg-transparent">
                  <TableHead className="text-[10px]">Rule</TableHead>
                  <TableHead className="text-[10px]">Entity / Tx</TableHead>
                  <TableHead className="text-[10px]">Triage</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {alerts.data.map((a) => (
                  <TableRow key={a.id} className="border-slate-200/80 dark:border-slate-800/80 cursor-pointer" onClick={() => a.entity_id ? onOpenEntity(a.entity_id) : navigate('alerts')}>
                    <TableCell className="font-mono text-[11px] text-cyan-700 dark:text-cyan-300">{a.rule_id}</TableCell>
                    <TableCell>
                      <div className="text-[11px] text-slate-800 dark:text-slate-200 truncate max-w-[180px]">{a.entity_id || a.transaction_id || '—'}</div>
                      <div className="text-[10px] text-slate-500 truncate max-w-[180px]">{a.transaction_id ? `Tx: ${a.transaction_id}` : 'Entity-level finding'}</div>
                    </TableCell>
                    <TableCell><StatusBadge status={a.triage_status || 'NEW'} /></TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
          <div className="p-3 border-t border-slate-200 dark:border-slate-800"><Button variant="outline" size="sm" className="h-8 text-[11px]" onClick={() => navigate('alerts')}>Open alert queue</Button></div>
        </Panel>

        <Panel title="Rule-Triggered Intelligence" subtitle="Explainable system insights for analyst review." className="xl:col-span-3">
          {insights.isLoading ? <LoadingBlock /> : insights.error ? <ErrorBlock message={(insights.error as Error).message} onRetry={() => insights.refetch()} /> : !insights.data?.length ? <EmptyBlock detail="No active insights." /> : (
            <div className="space-y-2">
              {insights.data.map((ins, i) => (
                <div key={i} className="rounded-lg border border-slate-200 dark:border-slate-700/70 bg-slate-50 dark:bg-slate-900/40 p-3">
                  <div className="flex items-center justify-between gap-2">
                    <SeverityPill severity={ins.severity ?? 'info'} />
                  </div>
                  <div className="mt-2 text-[12px] font-medium text-slate-900 dark:text-slate-100">{ins.title}</div>
                  <div className="mt-1 text-[11px] text-slate-600 dark:text-slate-400 leading-relaxed">{ins.detail}</div>
                </div>
              ))}
            </div>
          )}
        </Panel>
      </div>

      <Panel title="Recent Investigation Activity" subtitle="Latest cases and their current status." contentClassName="p-0">
        {cases.isLoading ? <LoadingBlock /> : cases.error ? <ErrorBlock message={(cases.error as Error).message} onRetry={() => cases.refetch()} /> : !recentCases.length ? <EmptyBlock detail="No investigation cases yet." /> : (
          <Table>
            <TableHeader>
              <TableRow className="border-slate-200 dark:border-slate-800 hover:bg-transparent">
                <TableHead className="text-[10px]">Case</TableHead>
                <TableHead className="text-[10px]">Entity</TableHead>
                <TableHead className="text-[10px]">Status</TableHead>
                <TableHead className="text-[10px]">Created</TableHead>
                <TableHead className="text-[10px]">Notes</TableHead>
                <TableHead className="text-[10px] text-right">Action</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {recentCases.map((c) => (
                <TableRow key={c.case_id} className="border-slate-200/80 dark:border-slate-800/80 cursor-pointer" onClick={() => onOpenCase(c.case_id)}>
                  <TableCell className="font-mono text-[11px] text-cyan-700 dark:text-cyan-300">{c.case_id}</TableCell>
                  <TableCell><button className="text-[11px] text-slate-800 dark:text-slate-200 hover:underline inline-flex items-center gap-1" onClick={(e) => { e.stopPropagation(); onOpenEntity(c.entity_id) }}><Building2 size={12} className="text-slate-400" />{c.entity_id}</button></TableCell>
                  <TableCell><StatusBadge status={c.status} /></TableCell>
                  <TableCell className="text-[11px] text-slate-500">{c.created_at ? new Date(c.created_at).toLocaleString() : '—'}</TableCell>
                  <TableCell className="text-[11px] text-slate-600 dark:text-slate-400 max-w-[360px] truncate">{c.notes || '—'}</TableCell>
                  <TableCell className="text-right"><Button size="sm" variant="ghost" className="h-7 text-[10px]">Open case</Button></TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        )}
      </Panel>
    </div>
  )
}
