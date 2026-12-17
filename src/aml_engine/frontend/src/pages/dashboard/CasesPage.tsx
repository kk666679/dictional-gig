import { useMemo, useState, useEffect } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { FileText, Gavel, Plus, Shield } from 'lucide-react'
import { amlApi } from '@/services/amlApi'
import type { PageProps } from './types'
import { PageHeader, Panel, LoadingBlock, EmptyBlock, ErrorBlock, MetricCard } from '@/components/dashboard/primitives'
import { Input } from '@/components/ui/input'
import { Button } from '@/components/ui/button'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { Textarea } from '@/components/ui/textarea'
import { fmtDate, fmtMoney, shortId } from '@/lib/format'
import { DndContext, type DragEndEvent } from '@dnd-kit/core'
import { InvestigationCanvas } from '@/features/investigation/canvas/InvestigationCanvas'
import { flowGraphToXyflow, gridPosition } from '@/features/investigation/canvas/flowGraphAdapter'
import { layoutWithElk } from '@/features/investigation/canvas/layouts/elkLayout'
import { nodeFromPayload, type DragPayload } from '@/features/investigation/canvas/graphMapping'
import { EntityExplorer } from '@/features/investigation/explorer/EntityExplorer'
import { EvidenceDrawer } from '@/features/investigation/evidence/EvidenceDrawer'
import { WorkflowStepper } from '@/features/investigation/workflow/WorkflowStepper'
import { CaseStatusBadge } from '@/features/investigation/workflow/CaseStatusBadge'
import { InvestigationTimeline, type TimelineEvent } from '@/features/investigation/timeline/InvestigationTimeline'
import { useGraphStore } from '@/stores/graphStore'
import { mapCaseEvidence, useInvestigationStore } from '@/stores/investigationStore'

export default function CasesPage({ query, selectedCaseId, setSelectedCaseId, onOpenEntity, navigate }: PageProps) {
  const qc = useQueryClient()
  const cases = useQuery({ queryKey: ['cases'], queryFn: amlApi.investigations })
  const [local, setLocal] = useState('')
  const [status, setStatus] = useState('all')
  const [note, setNote] = useState('')
  const [strText, setStrText] = useState('')
  const [strAction, setStrAction] = useState('')
  const [strDetermination, setStrDetermination] = useState('')

  const rows = useMemo(() => {
    const q = `${query} ${local}`.trim().toLowerCase()
    return (cases.data || []).filter((c) => {
      if (status !== 'all' && c.status !== status) return false
      if (q && ![c.case_id, c.entity_id, c.status, c.notes].join(' ').toLowerCase().includes(q)) return false
      return true
    })
  }, [cases.data, query, local, status])

  const activeId = selectedCaseId || rows[0]?.case_id || null
  useEffect(() => { if (!selectedCaseId && rows[0]?.case_id) setSelectedCaseId(rows[0].case_id) }, [rows, selectedCaseId, setSelectedCaseId])
  const active = (cases.data || []).find((c) => c.case_id === activeId) || null

  const audit = useQuery({ queryKey: ['case-audit', activeId], queryFn: () => amlApi.caseAudit(activeId!), enabled: !!activeId })
  const evidence = useQuery({ queryKey: ['case-evidence', activeId], queryFn: () => amlApi.caseEvidence(activeId!), enabled: !!activeId })
  const strDraft = useQuery({ queryKey: ['case-str', activeId], queryFn: () => amlApi.caseStr(activeId!), enabled: !!activeId, retry: false })
  const flowGraph = useQuery({ queryKey: ['flow-graph'], queryFn: amlApi.flowGraph })
  const topEntitiesQ = useQuery({ queryKey: ['top-entities', 20], queryFn: () => amlApi.topEntities(20) })
  const alertsQ = useQuery({ queryKey: ['alerts'], queryFn: amlApi.alerts })
  const txnsQ = useQuery({ queryKey: ['transactions'], queryFn: amlApi.transactions })

  // Sync case evidence into the feature store backing EvidenceDrawer/EvidenceCard.
  useEffect(() => {
    const store = useInvestigationStore.getState()
    store.setActiveCase(activeId)
    store.setEvidence((evidence.data || []).map(mapCaseEvidence))
  }, [evidence.data, activeId])

  // Seed the investigation canvas with the active case entity's real ego-network (2 hops).
  const activeEntityId = active?.entity_id
  useEffect(() => {
    if (!flowGraph.data || !activeEntityId) return
    let cancelled = false
    const keep = new Set<string>([activeEntityId])
    let frontier = [activeEntityId]
    for (let hop = 0; hop < 2; hop++) {
      const next: string[] = []
      for (const e of flowGraph.data.edges) {
        if (frontier.includes(e.source) && !keep.has(e.target)) { keep.add(e.target); next.push(e.target) }
        if (frontier.includes(e.target) && !keep.has(e.source)) { keep.add(e.source); next.push(e.source) }
      }
      frontier = next
      if (!frontier.length) break
    }
    const sub = {
      nodes: flowGraph.data.nodes.filter((n) => keep.has(n.id)),
      edges: flowGraph.data.edges.filter((e) => keep.has(e.source) && keep.has(e.target)),
    }
    const { nodes, edges } = flowGraphToXyflow(sub)
    void layoutWithElk(nodes, edges).then((laid) => {
      if (cancelled) return
      const store = useGraphStore.getState()
      store.setGraph(laid, edges)
      store.selectNode(keep.has(activeEntityId) ? activeEntityId : laid[0]?.id ?? null)
    })
    return () => { cancelled = true }
  }, [flowGraph.data, activeEntityId])

  const explorerPayloads = useMemo(() => ({
    customers: (topEntitiesQ.data || []).map((e) => ({
      kind: 'customer' as const,
      entityId: e.entity_id,
      label: e.name,
      subLabel: e.classification || undefined,
      riskScore: e.score,
      isHighRisk: e.score >= 75,
    })),
    accounts: (flowGraph.data?.nodes || []).filter((n) => n.type === 'account').slice(0, 20).map((n) => ({
      kind: 'account' as const,
      entityId: n.id,
      label: n.label || n.id,
      subLabel: 'Account',
      riskScore: typeof n.risk === 'number' && Number.isFinite(n.risk) ? n.risk : undefined,
    })),
    transactions: (txnsQ.data || []).slice(0, 20).map((t) => ({
      kind: 'transaction' as const,
      entityId: t.transaction_id,
      label: shortId(t.transaction_id, 22),
      subLabel: `${fmtMoney(t.amount, t.currency)} · ${t.source_account} → ${t.destination_account}`,
    })),
    alerts: (alertsQ.data || []).slice(0, 20).map((a) => ({
      kind: 'alert' as const,
      entityId: String(a.id),
      label: a.rule_id,
      subLabel: a.entity_id || a.transaction_id || undefined,
      isHighRisk: a.triage_status === 'NEW' || a.triage_status === 'ESCALATED',
    })),
  }), [topEntitiesQ.data, flowGraph.data, txnsQ.data, alertsQ.data])

  const onCanvasDragEnd = (event: DragEndEvent) => {
    const payload = event.active.data.current?.payload as DragPayload | undefined
    if (!payload) return
    const store = useGraphStore.getState()
    const node = nodeFromPayload(payload, gridPosition(store.nodes.length, store.nodes.length + 1))
    store.upsertNodes([node])
    store.selectNode(node.id)
  }

  const workflowStep = useMemo(() => {
    if (!active) return 0
    if (active.status === 'CLOSED') return 4
    if (strDraft.data) return 3
    const escalated = /ESCALAT/i.test(active.status) || (audit.data || []).some((a) => /ESCALAT/i.test(a.action))
    if (escalated) return 2
    if ((audit.data || []).length > 0 || (evidence.data || []).length > 0) return 1
    return 0
  }, [active, strDraft.data, audit.data, evidence.data])

  const timelineEvents: TimelineEvent[] = useMemo(() => (audit.data || []).map((a) => {
    const act = a.action.toLowerCase()
    const type: TimelineEvent['type'] = act.includes('note') ? 'note' : act.includes('evidence') || act.includes('upload') ? 'evidence' : act.includes('link') ? 'link' : act.includes('triage') || act.includes('alert') ? 'alert' : 'status_change'
    const detail = a.detail ? JSON.stringify(a.detail) : ''
    return {
      id: String(a.id),
      timestamp: a.created_at ?? '',
      type,
      actor: a.actor,
      title: a.action,
      description: detail.length > 180 ? `${detail.slice(0, 180)}…` : detail || undefined,
    }
  }), [audit.data])

  useEffect(() => {
    if (strDraft.data) {
      const d = strDraft.data
      const summary = d?.narrative?.summary || d?.summary || d?.officer_rationale || ''
      setStrText(typeof summary === 'string' ? summary : JSON.stringify(summary, null, 2))
    } else {
      setStrText('')
    }
  }, [strDraft.data, activeId])

  const addNote = useMutation({
    mutationFn: async () => { if (!activeId) throw new Error('No case selected'); return amlApi.addCaseNote(activeId, { name: note, kind: 'note', source: 'analyst' }) },
    onSuccess: () => { setNote(''); qc.invalidateQueries({ queryKey: ['case-evidence', activeId] }); qc.invalidateQueries({ queryKey: ['case-audit', activeId] }) },
  })
  const closeCase = useMutation({
    mutationFn: async () => { if (!activeId) throw new Error('No case selected'); return amlApi.closeCase(activeId) },
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['cases'] }); qc.invalidateQueries({ queryKey: ['case-audit', activeId] }) },
  })
  const saveStr = useMutation({
    mutationFn: async () => {
      if (!activeId) throw new Error('No case selected')
      return amlApi.updateCaseStr(activeId, { section: 'officer_rationale', text: strText, actor_comment: 'Workbench update', action_taken: strAction || null, officer_determination: strDetermination || null })
    },
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['case-str', activeId] }); qc.invalidateQueries({ queryKey: ['case-audit', activeId] }) },
  })
  const generateStr = useMutation({
    mutationFn: async () => { if (!activeId || !active) throw new Error('No case selected'); return amlApi.jobs.generateStr(activeId, active.entity_id) },
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['case-str', activeId] }) },
  })

  const openCount = (cases.data || []).filter((c) => c.status === 'OPEN').length

  return (
    <div className="p-3 sm:p-4 space-y-4">
      <PageHeader title="Investigations & Case Management" subtitle="Manage investigation workflow, evidence, decisions, and audit trail. Human review is required before any reporting or enforcement action." />

      <div className="grid grid-cols-2 xl:grid-cols-4 gap-3">
        <MetricCard label="Total Cases" value={(cases.data || []).length} hint="All investigation records" />
        <MetricCard label="Open Cases" value={openCount} hint="Require analyst attention" tone={openCount > 0 ? 'warn' : 'ok'} />
        <MetricCard label="Selected Case Evidence" value={(evidence.data || []).length} hint={activeId || 'No case selected'} />
        <MetricCard label="Audit Events" value={(audit.data || []).length} hint="For selected case" />
      </div>

      <DndContext onDragEnd={onCanvasDragEnd}>
        <div className="grid grid-cols-1 xl:grid-cols-12 gap-4">
          <Panel title="Entity Explorer" subtitle="Drag entities, accounts, transactions, or alerts onto the canvas." className="xl:col-span-3" contentClassName="p-0">
            <div className="h-[560px]">
              <EntityExplorer {...explorerPayloads} />
            </div>
          </Panel>
          <Panel title="Investigation Graph" subtitle={active ? `Ego-network for ${active.entity_id}` : 'Select a case to load its graph.'} className="xl:col-span-6" contentClassName="p-0">
            <div className="h-[560px]">
              <InvestigationCanvas />
            </div>
          </Panel>
          <Panel title="Evidence Locker" subtitle="Case evidence backing the drawer and cards." className="xl:col-span-3" contentClassName="p-0">
            <div className="h-[560px]">
              <EvidenceDrawer />
            </div>
          </Panel>
        </div>
      </DndContext>

      <div className="grid grid-cols-1 xl:grid-cols-12 gap-4">
        <Panel title="Case Queue" subtitle="Select a case to review details and take action." className="xl:col-span-5" contentClassName="p-0">
          <div className="p-3 border-b border-slate-200 dark:border-slate-800 grid grid-cols-1 md:grid-cols-2 gap-2">
            <Input value={local} onChange={(e) => setLocal(e.target.value)} placeholder="Search case or entity..." className="h-9 bg-white dark:bg-[#0a1220]" />
            <select value={status} onChange={(e) => setStatus(e.target.value)} className="h-9 rounded-md border border-slate-200 dark:border-slate-700 bg-white dark:bg-[#0a1220] px-3 text-sm">
              <option value="all">All statuses</option>
              <option value="OPEN">OPEN</option>
              <option value="CLOSED">CLOSED</option>
            </select>
          </div>
          {cases.isLoading ? <LoadingBlock /> : cases.error ? <ErrorBlock message={(cases.error as Error).message} onRetry={() => cases.refetch()} /> : !rows.length ? <EmptyBlock detail="No cases match filters." /> : (
            <div className="overflow-auto max-h-[700px]">
              <Table>
                <TableHeader><TableRow className="border-slate-200 dark:border-slate-800 hover:bg-transparent"><TableHead className="text-[10px]">Case</TableHead><TableHead className="text-[10px]">Entity</TableHead><TableHead className="text-[10px]">Status</TableHead></TableRow></TableHeader>
                <TableBody>
                  {rows.map((c) => (
                    <TableRow key={c.case_id} className={`border-slate-200/80 dark:border-slate-800/80 cursor-pointer ${activeId === c.case_id ? 'bg-cyan-500/5' : ''}`} onClick={() => setSelectedCaseId(c.case_id)}>
                      <TableCell><div className="font-mono text-[11px] text-cyan-700 dark:text-cyan-300">{shortId(c.case_id, 26)}</div><div className="text-[10px] text-slate-500 mt-0.5">{fmtDate(c.created_at)}</div></TableCell>
                      <TableCell className="text-[11px] text-slate-700 dark:text-slate-300 font-mono">{shortId(c.entity_id, 20)}</TableCell>
                      <TableCell><CaseStatusBadge status={c.status} size="sm" /></TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </div>
          )}
        </Panel>

        <Panel title="Case Workspace" subtitle={active ? `${active.case_id} · ${active.entity_id}` : 'Select a case'} className="xl:col-span-7">
          {!active ? <EmptyBlock title="No case selected" /> : (
            <div className="space-y-4">
              <WorkflowStepper currentStep={workflowStep} />
              <div className="flex flex-wrap items-center gap-2">
                <CaseStatusBadge status={active.status} />
                <Button size="sm" variant="outline" className="h-8 text-[11px]" onClick={() => onOpenEntity(active.entity_id)}><Shield size={13} className="mr-1.5" />Open entity</Button>
                <Button size="sm" variant="outline" className="h-8 text-[11px]" onClick={() => navigate('evidence')}><FileText size={13} className="mr-1.5" />Evidence workspace</Button>
                <Button size="sm" variant="outline" className="h-8 text-[11px]" disabled={closeCase.isPending || active.status === 'CLOSED'} onClick={() => closeCase.mutate()}><Gavel size={13} className="mr-1.5" />Close case</Button>
              </div>
              {closeCase.error && <div className="text-[11px] text-red-600 dark:text-red-300">{(closeCase.error as Error).message}</div>}

              <div className="rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-900/40 p-4">
                <div className="text-[11px] font-semibold text-slate-800 dark:text-slate-200 mb-2">Case Notes</div>
                <div className="text-[11px] text-slate-600 dark:text-slate-400 whitespace-pre-wrap">{active.notes || 'No case notes recorded.'}</div>
              </div>

              <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                <div className="space-y-3">
                  <div className="text-[11px] font-semibold text-slate-800 dark:text-slate-200">Add Investigator Note</div>
                  <Textarea value={note} onChange={(e) => setNote(e.target.value)} placeholder="Record review note, rationale, or next action..." className="min-h-[96px] bg-white dark:bg-[#0a1220] text-xs" />
                  {addNote.error && <div className="text-[11px] text-red-600 dark:text-red-300">{(addNote.error as Error).message.includes('401') ? 'Sign in required to add notes.' : (addNote.error as Error).message}</div>}
                  <Button size="sm" className="h-8 text-[11px]" disabled={!note.trim() || addNote.isPending} onClick={() => addNote.mutate()}><Plus size={13} className="mr-1.5" />Add note</Button>

                  <div className="pt-2">
                    <div className="text-[11px] font-semibold text-slate-800 dark:text-slate-200 mb-2">Evidence Items</div>
                    <div className="space-y-2 max-h-[220px] overflow-auto pr-1">
                      {(evidence.data || []).length === 0 ? <div className="text-[11px] text-slate-500">No evidence items yet.</div> : (evidence.data || []).slice(0, 8).map((ev) => (
                        <div key={ev.id} className="rounded-md border border-slate-200 dark:border-slate-700 p-2.5 bg-white dark:bg-[#0a1220]">
                          <div className="flex items-center justify-between gap-2"><div className="text-[11px] font-medium text-slate-800 dark:text-slate-200 truncate">{ev.name}</div><span className="text-[10px] text-slate-500 uppercase">{ev.kind}</span></div>
                          <div className="mt-1 text-[10px] text-slate-500">{fmtDate(ev.created_at)} {ev.created_by ? `· ${ev.created_by}` : ''}</div>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>

                <div className="space-y-3">
                  <div className="flex items-center justify-between gap-2">
                    <div className="text-[11px] font-semibold text-slate-800 dark:text-slate-200">STR Draft / Officer Determination</div>
                    <Button size="sm" variant="outline" className="h-7 text-[10px]" disabled={generateStr.isPending} onClick={() => generateStr.mutate()}>Generate/refresh</Button>
                  </div>
                  {strDraft.error && <div className="text-[11px] text-slate-500">No STR draft found yet. Generate one when the case is ready for reporting review.</div>}
                  <Textarea value={strText} onChange={(e) => setStrText(e.target.value)} placeholder="Officer rationale / SAR narrative summary..." className="min-h-[140px] bg-white dark:bg-[#0a1220] text-xs" />
                  <div className="grid grid-cols-2 gap-2">
                    <select value={strAction} onChange={(e) => setStrAction(e.target.value)} className="h-9 rounded-md border border-slate-200 dark:border-slate-700 bg-white dark:bg-[#0a1220] px-3 text-xs">
                      <option value="">Action (optional)</option>
                      <option value="MONITOR">MONITOR</option>
                      <option value="EDD">EDD</option>
                      <option value="RESTRICT">RESTRICT</option>
                      <option value="EXIT">EXIT</option>
                      <option value="STR_FILED">STR_FILED</option>
                    </select>
                    <select value={strDetermination} onChange={(e) => setStrDetermination(e.target.value)} className="h-9 rounded-md border border-slate-200 dark:border-slate-700 bg-white dark:bg-[#0a1220] px-3 text-xs">
                      <option value="">Determination (optional)</option>
                      <option value="ESCALATE">ESCALATE</option>
                      <option value="NO_ACTION">NO_ACTION</option>
                      <option value="FILE_STR">FILE_STR</option>
                    </select>
                  </div>
                  {(saveStr.error || generateStr.error) && <div className="text-[11px] text-red-600 dark:text-red-300">{((saveStr.error || generateStr.error) as Error).message}</div>}
                  <Button size="sm" className="h-8 text-[11px]" disabled={saveStr.isPending || !strText.trim()} onClick={() => saveStr.mutate()}>Save determination</Button>
                </div>
              </div>

              <div>
                <div className="text-[11px] font-semibold text-slate-800 dark:text-slate-200 mb-2">Audit History</div>
                {audit.isLoading ? <LoadingBlock label="Loading audit..." /> : <InvestigationTimeline events={timelineEvents} />}
              </div>
            </div>
          )}
        </Panel>
      </div>
    </div>
  )
}
