import { useEffect, useMemo, useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { ArrowRight, Building2, Download, Network, Search, ShieldAlert, UserCircle2 } from 'lucide-react'
import { amlApi } from '@/services/amlApi'
import type { PageProps } from './types'
import { PageHeader, Panel, LoadingBlock, EmptyBlock, ErrorBlock, MetricCard } from '@/components/dashboard/primitives'
import { RiskBadge, StatusBadge } from '@/components/dashboard/badges'
import { Input } from '@/components/ui/input'
import { Button } from '@/components/ui/button'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { fmtDate, fmtMoney, fmtNum, shortId } from '@/lib/format'
import { ExplainabilityPanel } from '@/components/aml/ExplainabilityPanel'
import { ComplianceTransitionHistory } from '@/components/aml/ComplianceTransitionHistory'
import { FindingList } from '@/components/aml/FindingList'
import { DeviceLinkageCard } from '@/components/aml/DeviceLinkageCard'
import { DueDiligenceCard } from '@/components/aml/DueDiligenceCard'
import { ScreeningCard } from '@/components/aml/ScreeningCard'
import { SourceOfFundsCard } from '@/components/aml/SourceOfFundsCard'
import { OperatorsCard } from '@/components/aml/OperatorsCard'
import { ExternalSignalsCard } from '@/components/aml/ExternalSignalsCard'
import { ConfirmationGate } from '@/components/aml/ConfirmationGate'
import { ComplianceStageBadge } from '@/components/aml/ComplianceStageBadge'
import { useSessionStore } from '@/stores/sessionStore'
import { useComplianceGuard } from '@/hooks/useComplianceGuard'
import { GuidanceBanner } from '@/components/dashboard/GuidanceBanner'

export default function EntitiesPage({ query, selectedEntityId, setSelectedEntityId, onOpenCase, navigate }: PageProps) {
  const [local, setLocal] = useState('')
  const [corroborationRef, setCorroborationRef] = useState('')
  const user = useSessionStore((s) => s.user)
  const top = useQuery({ queryKey: ['top-entities', 100], queryFn: () => amlApi.topEntities(100) })
  const cases = useQuery({ queryKey: ['cases'], queryFn: amlApi.investigations })

  const rows = useMemo(() => {
    const q = `${query} ${local}`.trim().toLowerCase()
    return (top.data || []).filter((e) => !q || [e.entity_id, e.name, e.classification].join(' ').toLowerCase().includes(q))
  }, [top.data, query, local])

  const activeId = selectedEntityId || rows[0]?.entity_id || null
  useEffect(() => { if (!selectedEntityId && rows[0]?.entity_id) setSelectedEntityId(rows[0].entity_id) }, [rows, selectedEntityId, setSelectedEntityId])

  const detail = useQuery({ queryKey: ['entity-detail', activeId], queryFn: () => amlApi.entityDetail(activeId!), enabled: !!activeId })
  const caseForEntity = (cases.data || []).find((c) => c.entity_id === activeId)
  const guard = useComplianceGuard(activeId, 'record_compliance_transition')

  const exportEntity = () => {
    if (!activeId) return
    window.open(`/api/dashboard/entity/${encodeURIComponent(activeId)}/export.csv`, '_blank')
  }

  // Backend does not expose structured compliance-stage/DD/screening/SOF/findings/device-linkage transitions.
  // Show explicit unavailable states; never fabricate.
  const complianceStage = (detail.data as any)?.compliance_stage || null
  const canShowGate = guard.allowed && Boolean(activeId)

  return (
    <div className="p-3 sm:p-4 space-y-4">
      <PageHeader title="Entity Intelligence" subtitle="Entity-centric AML view combining profile, risk assessment, related alerts, and recent transaction behavior. Risk scores are explainable indicators, not automated accusations." actions={activeId ? <Button variant="outline" className="h-9" onClick={exportEntity}><Download size={14} className="mr-1.5" />Export entity CSV</Button> : undefined} />
      <GuidanceBanner title="Analyst decision support">
        Automated indicators require human review. This page does not determine wrongdoing. Missing backend evidence is shown as unavailable, not inferred.
      </GuidanceBanner>

      <div className="grid grid-cols-1 xl:grid-cols-12 gap-4">
        <Panel title="Entities" subtitle="Ranked by current risk score." className="xl:col-span-5" contentClassName="p-0">
          <div className="p-3 border-b border-slate-200 dark:border-slate-800">
            <div className="relative">
              <Search size={14} className="absolute left-2.5 top-2.5 text-slate-400" />
              <Input value={local} onChange={(e) => setLocal(e.target.value)} placeholder="Search entity name or ID..." className="h-9 pl-8 bg-white dark:bg-[#0a1220]" />
            </div>
          </div>
          {top.isLoading ? <LoadingBlock /> : top.error ? <ErrorBlock message={(top.error as Error).message} onRetry={() => top.refetch()} /> : !rows.length ? <EmptyBlock detail="No entities match the search." /> : (
            <div className="overflow-auto max-h-[720px]">
              <Table>
                <TableHeader><TableRow className="border-slate-200 dark:border-slate-800 hover:bg-transparent"><TableHead className="text-[10px]">Entity</TableHead><TableHead className="text-[10px]">Risk</TableHead><TableHead className="text-[10px]">Flags</TableHead></TableRow></TableHeader>
                <TableBody>
                  {rows.map((e) => (
                    <TableRow key={e.entity_id} className={`border-slate-200/80 dark:border-slate-800/80 cursor-pointer ${activeId === e.entity_id ? 'bg-cyan-500/5' : ''}`} onClick={() => setSelectedEntityId(e.entity_id)}>
                      <TableCell>
                        <div className="text-[12px] font-medium text-slate-900 dark:text-slate-100 truncate">{e.name}</div>
                        <div className="text-[10px] font-mono text-slate-500 dark:text-slate-400 truncate">{e.entity_id}</div>
                      </TableCell>
                      <TableCell><RiskBadge level={e.classification} score={e.score} /></TableCell>
                      <TableCell>{e.suspected ? <span className="text-[10px] px-2 py-0.5 rounded border border-amber-500/30 bg-amber-500/10 text-amber-700 dark:text-amber-300">Suspected link</span> : <span className="text-[10px] text-slate-500">—</span>}</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </div>
          )}
        </Panel>

        <Panel title="Entity Profile" subtitle={activeId ? `Selected: ${activeId}` : 'Select an entity to view details.'} className="xl:col-span-7">
          {!activeId ? <EmptyBlock title="No entity selected" /> : detail.isLoading ? <LoadingBlock label="Loading entity intelligence…" /> : detail.error ? <ErrorBlock message={(detail.error as Error).message} onRetry={() => detail.refetch()} /> : detail.data && (
            <div className="space-y-4">
              <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-3">
                <div className="min-w-0">
                  <div className="flex items-center gap-2 flex-wrap">
                    <h3 className="text-base font-semibold text-slate-900 dark:text-slate-100">{detail.data.company?.company_name || detail.data.entity_id}</h3>
                    <RiskBadge level={detail.data.risk?.classification} score={detail.data.risk?.score} />
                    {complianceStage ? <ComplianceStageBadge stage={complianceStage} /> : null}
                    {detail.data.company?.suspected_gambling_link && <span className="text-[10px] px-2 py-0.5 rounded border border-amber-500/30 bg-amber-500/10 text-amber-700 dark:text-amber-300">Suspected gambling link</span>}
                  </div>
                  <div className="mt-1 text-[11px] text-slate-500 dark:text-slate-400 font-mono break-all">{detail.data.entity_id}</div>
                </div>
                <div className="flex items-center gap-2 flex-wrap">
                  <Button size="sm" variant="outline" className="h-8 text-[11px]" onClick={() => navigate('network')}><Network size={13} className="mr-1.5" />View in network</Button>
                  {caseForEntity ? <Button size="sm" className="h-8 text-[11px]" onClick={() => onOpenCase(caseForEntity.case_id)}>Open case</Button> : <Button size="sm" variant="outline" className="h-8 text-[11px]" onClick={() => navigate('cases')}>Case workspace</Button>}
                </div>
              </div>

              <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                <MetricCard label="Risk Score" value={detail.data.risk ? Math.round(detail.data.risk.score) : '—'} hint={detail.data.risk?.classification || 'Unassessed'} tone={detail.data.risk?.classification === 'HIGH' ? 'danger' : detail.data.risk?.classification === 'MEDIUM' ? 'warn' : 'default'} icon={<ShieldAlert size={16} />} />
                <MetricCard label="Transactions" value={fmtNum(detail.data.transaction_count || 0)} hint="Linked transactions" icon={<ArrowRight size={16} />} />
                <MetricCard label="Total Value" value={fmtMoney(detail.data.transaction_total || 0)} hint="Inflow/outflow observed" icon={<Building2 size={16} />} />
                <MetricCard label="Findings" value={fmtNum((detail.data.findings || []).length)} hint="Rule-triggered alerts" icon={<UserCircle2 size={16} />} />
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-900/40 p-4">
                  <div className="text-[11px] font-semibold text-slate-800 dark:text-slate-200 mb-3">Profile</div>
                  <dl className="space-y-2 text-[11px]">
                    {[
                      ['Business type', detail.data.company?.business_type],
                      ['Registration', detail.data.company?.registration_number],
                      ['Owner ID', detail.data.company?.owner_id],
                      ['Merchant ID', detail.data.company?.merchant_id],
                      ['Case ID', detail.data.case_id || caseForEntity?.case_id],
                    ].map(([k, v]) => (
                      <div key={String(k)} className="flex gap-3 justify-between"><dt className="text-slate-500 dark:text-slate-400">{k}</dt><dd className="font-mono text-slate-800 dark:text-slate-200 text-right break-all">{(v as string) || '—'}</dd></div>
                    ))}
                  </dl>
                </div>
                <div className="rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-900/40 p-4">
                  <div className="text-[11px] font-semibold text-slate-800 dark:text-slate-200 mb-3">Risk Explanation</div>
                  {detail.data.risk?.explanation && Object.keys(detail.data.risk.explanation).length > 0 ? (
                    <div className="space-y-2">
                      {Object.entries(detail.data.risk.explanation).slice(0, 8).map(([k, v]) => (
                        <div key={k} className="text-[11px]"><span className="text-slate-500 dark:text-slate-400">{k.replaceAll('_', ' ')}: </span><span className="font-mono text-slate-800 dark:text-slate-200 break-all">{typeof v === 'object' ? JSON.stringify(v) : String(v)}</span></div>
                      ))}
                    </div>
                  ) : <div className="text-[11px] text-slate-500 dark:text-slate-400">No explanation payload available. Score is based on configured rule outputs.</div>}
                </div>
              </div>

              <ExplainabilityPanel assessment={null} />
              <ComplianceTransitionHistory transitions={null} />
              <FindingList findings={null} />
              <DeviceLinkageCard linkages={null} />
              <DueDiligenceCard dd={null} />
              <ScreeningCard screening={null} />
              <SourceOfFundsCard sof={null} />
              <OperatorsCard operators={null} />
              <ExternalSignalsCard signals={null} />

              {canShowGate ? (
                <ConfirmationGate
                  entityId={activeId}
                  userRole={(user as any)?.role || (user as any)?.roles?.[0] || null}
                  complianceStage={complianceStage}
                  dueDiligence={null}
                  screening={null}
                  corroborationReference={corroborationRef}
                  onCorroborationReferenceChange={setCorroborationRef}
                  onSubmit={() => { /* BLOCKED: POST /api/entities/{id}/compliance-transitions not implemented */ alert('Backend compliance-transition endpoint is not available. No action was recorded.'); }}
                  isSubmitting={false}
                  strFiledConfirmedByBackend={false}
                />
              ) : null}

              <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                <div>
                  <div className="text-[11px] font-semibold text-slate-800 dark:text-slate-200 mb-2">Related Findings</div>
                  <div className="rounded-lg border border-slate-200 dark:border-slate-700 overflow-hidden">
                    <Table>
                      <TableHeader><TableRow className="border-slate-200 dark:border-slate-800 hover:bg-transparent"><TableHead className="text-[10px]">Rule</TableHead><TableHead className="text-[10px]">Status</TableHead><TableHead className="text-[10px]">Triage</TableHead></TableRow></TableHeader>
                      <TableBody>
                        {(detail.data.findings || []).length === 0 ? <TableRow><TableCell colSpan={3} className="text-[11px] text-slate-500 py-6 text-center">No findings.</TableCell></TableRow> : (detail.data.findings || []).slice(0, 8).map((f: any) => (
                          <TableRow key={f.id} className="border-slate-200/80 dark:border-slate-800/80"><TableCell className="font-mono text-[11px] text-cyan-700 dark:text-cyan-300">{f.rule_id}</TableCell><TableCell><StatusBadge status={f.status} /></TableCell><TableCell><StatusBadge status={f.triage_status || 'NEW'} /></TableCell></TableRow>
                        ))}
                      </TableBody>
                    </Table>
                  </div>
                </div>
                <div>
                  <div className="text-[11px] font-semibold text-slate-800 dark:text-slate-200 mb-2">Recent Transactions</div>
                  <div className="rounded-lg border border-slate-200 dark:border-slate-700 overflow-hidden">
                    <Table>
                      <TableHeader><TableRow className="border-slate-200 dark:border-slate-800 hover:bg-transparent"><TableHead className="text-[10px]">Tx</TableHead><TableHead className="text-[10px]">Flow</TableHead><TableHead className="text-[10px]">Amount</TableHead></TableRow></TableHeader>
                      <TableBody>
                        {(detail.data.recent_transactions || []).length === 0 ? <TableRow><TableCell colSpan={3} className="text-[11px] text-slate-500 py-6 text-center">No transactions.</TableCell></TableRow> : (detail.data.recent_transactions || []).slice(0, 8).map((t: any) => (
                          <TableRow key={t.id} className="border-slate-200/80 dark:border-slate-800/80">
                            <TableCell className="font-mono text-[10px]"><div>{shortId(t.id, 16)}</div><div className="text-slate-500">{fmtDate(t.time)}</div></TableCell>
                            <TableCell className="text-[10px] font-mono text-slate-600 dark:text-slate-400"><div className="truncate max-w-[160px]">{t.from} → {t.to}</div></TableCell>
                            <TableCell className="font-mono text-[11px]">{fmtMoney(t.amount)}</TableCell>
                          </TableRow>
                        ))}
                      </TableBody>
                    </Table>
                  </div>
                </div>
              </div>
            </div>
          )}
        </Panel>
      </div>
    </div>
  )
}
