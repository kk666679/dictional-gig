import { useEffect, useMemo, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { FilePlus2, FileSearch } from 'lucide-react'
import { amlApi } from '@/services/amlApi'
import type { PageProps } from './types'
import { PageHeader, Panel, LoadingBlock, EmptyBlock, ErrorBlock, MetricCard } from '@/components/dashboard/primitives'
import { Button } from '@/components/ui/button'
import { WorkflowStepper } from '@/features/investigation/workflow/WorkflowStepper'
import { CaseStatusBadge } from '@/features/investigation/workflow/CaseStatusBadge'
import { Textarea } from '@/components/ui/textarea'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { shortId } from '@/lib/format'

export default function StrPage({ selectedCaseId, setSelectedCaseId, onOpenCase, onOpenEntity }: PageProps) {
  const qc = useQueryClient()
  const cases = useQuery({ queryKey: ['cases'], queryFn: amlApi.investigations })
  const filings = useQuery({ queryKey: ['str-filings'], queryFn: amlApi.strFilings })
  const funnel = useQuery({ queryKey: ['str-funnel'], queryFn: amlApi.strFunnel })
  const [caseId, setCaseId] = useState('')
  const [narrative, setNarrative] = useState('')

  const activeCaseId = selectedCaseId || caseId || cases.data?.[0]?.case_id || ''
  useEffect(() => { if (!selectedCaseId && cases.data?.[0]?.case_id) setSelectedCaseId(cases.data[0].case_id) }, [cases.data, selectedCaseId, setSelectedCaseId])
  const activeCase = (cases.data || []).find((c) => c.case_id === activeCaseId)
  const draft = useQuery({ queryKey: ['case-str', activeCaseId], queryFn: () => amlApi.caseStr(activeCaseId), enabled: !!activeCaseId, retry: false })

  const createDraft = useMutation({
    mutationFn: () => amlApi.createStrDraft({ case_id: activeCaseId, narrative }),
    onSuccess: () => { setNarrative(''); qc.invalidateQueries({ queryKey: ['str-filings'] }); qc.invalidateQueries({ queryKey: ['str-funnel'] }) },
  })
  const generate = useMutation({
    mutationFn: () => amlApi.jobs.generateStr(activeCaseId, activeCase?.entity_id || ''),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['case-str', activeCaseId] }); qc.invalidateQueries({ queryKey: ['str-filings'] }) },
  })

  const invalidateStr = () => { qc.invalidateQueries({ queryKey: ['str-filings'] }); qc.invalidateQueries({ queryKey: ['str-funnel'] }) }
  const ackStr = useMutation({ mutationFn: (id: number) => amlApi.acknowledgeStr(id), onSuccess: invalidateStr })
  const decideStr = useMutation({ mutationFn: (v: { id: number; approved: boolean }) => amlApi.decideStr(v.id, { approved: v.approved }), onSuccess: invalidateStr })
  const submitStr = useMutation({ mutationFn: (v: { id: number; ref: string }) => amlApi.submitStr(v.id, v.ref), onSuccess: invalidateStr })
  const outcomeStr = useMutation({ mutationFn: (v: { id: number; outcome: 'PROSECUTED' | 'CLOSED_NO_ACTION' | 'UNDER_INVESTIGATION' }) => amlApi.recordStrOutcome(v.id, { outcome: v.outcome }), onSuccess: invalidateStr })

  const selectedFiling = (filings.data || []).find((f) => f.case_id === activeCaseId)
  const workflowStep = (() => {
    const st = (selectedFiling?.status || '').toUpperCase()
    if (selectedFiling?.outcome) return 4
    if (st === 'ACKNOWLEDGED' || st === 'UNDER_INVESTIGATION') return 3
    if (st === 'SUBMITTED' || st === 'FILED') return 2
    if (selectedFiling || draft.data) return 1
    return 0
  })()

  const funnelEntries = Object.entries(funnel.data || {})
  const draftJson = useMemo(() => draft.data ? JSON.stringify(draft.data, null, 2) : '', [draft.data])

  return (
    <div className="p-3 sm:p-4 space-y-4">
      <PageHeader title="Suspicious Transaction Reporting" subtitle="Prepare and review STR/SAR drafts with supporting evidence and analyst determination. Reporting actions require human review and authorized submission." />

      <div className="grid grid-cols-2 xl:grid-cols-4 gap-3">
        <MetricCard label="STR Filings" value={(filings.data || []).length} hint="Tracked filing records" />
        <MetricCard label="Draft/Tracked Cases" value={(cases.data || []).length} hint="Cases available for reporting" />
        <MetricCard label="Funnel States" value={funnelEntries.length} hint="Lifecycle counts" />
        <MetricCard label="Selected Case" value={activeCaseId ? shortId(activeCaseId, 14) : '—'} hint={activeCase?.entity_id || 'No case selected'} />
      </div>

      <WorkflowStepper currentStep={workflowStep} />

      <div className="grid grid-cols-1 xl:grid-cols-12 gap-4">
        <Panel title="Reporting Workspace" subtitle="Select a case, generate/review draft, and record a draft filing entry." className="xl:col-span-5">
          <div className="space-y-3">
            <div>
              <label className="text-[11px] text-slate-500 dark:text-slate-400">Case</label>
              <select value={activeCaseId} onChange={(e) => { setCaseId(e.target.value); setSelectedCaseId(e.target.value) }} className="mt-1 h-9 w-full rounded-md border border-slate-200 dark:border-slate-700 bg-white dark:bg-[#0a1220] px-3 text-sm">
                <option value="">Select case...</option>
                {(cases.data || []).map((c) => <option key={c.case_id} value={c.case_id}>{c.case_id} · {c.entity_id}</option>)}
              </select>
            </div>
            {activeCase && <div className="text-[11px] text-slate-600 dark:text-slate-400">Entity: <button className="font-mono text-cyan-700 dark:text-cyan-300 hover:underline" onClick={() => onOpenEntity(activeCase.entity_id)}>{activeCase.entity_id}</button> <span className="mx-2">·</span> Status: <CaseStatusBadge status={activeCase.status} size="sm" /></div>}
            <div className="flex gap-2 flex-wrap">
              <Button size="sm" variant="outline" className="h-8 text-[11px]" disabled={!activeCaseId || !activeCase?.entity_id || generate.isPending} onClick={() => generate.mutate()}><FileSearch size={13} className="mr-1.5" />Generate STR draft</Button>
              <Button size="sm" variant="outline" className="h-8 text-[11px]" disabled={!activeCaseId} onClick={() => onOpenCase(activeCaseId)}>Open case</Button>
            </div>
            {generate.error && <div className="text-[11px] text-red-600 dark:text-red-300">{(generate.error as Error).message}</div>}

            <div>
              <label className="text-[11px] text-slate-500 dark:text-slate-400">Draft filing narrative (creates STR tracker record)</label>
              <Textarea value={narrative} onChange={(e) => setNarrative(e.target.value)} placeholder="Analyst-reviewed narrative for STR draft record..." className="mt-1 min-h-[140px] bg-white dark:bg-[#0a1220] text-xs" />
            </div>
            {createDraft.error && <div className="text-[11px] text-red-600 dark:text-red-300">{(createDraft.error as Error).message.includes('401') ? 'Sign in required to create STR drafts.' : (createDraft.error as Error).message}</div>}
            <Button size="sm" className="h-8 text-[11px]" disabled={!activeCaseId || !narrative.trim() || createDraft.isPending} onClick={() => createDraft.mutate()}><FilePlus2 size={13} className="mr-1.5" />Create draft record</Button>
            <p className="text-[10px] text-slate-500 dark:text-slate-400">This records an internal draft. External regulator submission/acknowledgement remains a controlled, authorized action.</p>
          </div>
        </Panel>

        <Panel title="STR Draft Preview" subtitle={activeCaseId ? `Draft payload for ${activeCaseId}` : 'Select a case'} className="xl:col-span-7">
          {!activeCaseId ? <EmptyBlock title="No case selected" /> : draft.isLoading ? <LoadingBlock /> : draft.error ? <EmptyBlock title="No draft available" detail="Generate a draft or save case STR content from the Investigations workspace." /> : (
            <pre className="text-[11px] leading-relaxed whitespace-pre-wrap break-words max-h-[520px] overflow-auto rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950/40 p-4 text-slate-700 dark:text-slate-300">{draftJson}</pre>
          )}
        </Panel>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-12 gap-4">
        <Panel title="STR Filing Tracker" subtitle="Tracked filing records and lifecycle status." className="xl:col-span-8" contentClassName="p-0">
          {filings.isLoading ? <LoadingBlock /> : filings.error ? <ErrorBlock message={(filings.error as Error).message} onRetry={() => filings.refetch()} /> : !(filings.data || []).length ? <EmptyBlock detail="No STR filing records yet." /> : (
            <Table>
              <TableHeader><TableRow className="border-slate-200 dark:border-slate-800 hover:bg-transparent"><TableHead className="text-[10px]">ID</TableHead><TableHead className="text-[10px]">Case</TableHead><TableHead className="text-[10px]">Status</TableHead><TableHead className="text-[10px]">Regulator Ref</TableHead><TableHead className="text-[10px]">Outcome</TableHead><TableHead className="text-[10px]">Lifecycle Actions</TableHead></TableRow></TableHeader>
              <TableBody>
                {(filings.data || []).map((f) => (
                  <TableRow key={f.id} className="border-slate-200/80 dark:border-slate-800/80 cursor-pointer" onClick={() => onOpenCase(f.case_id)}>
                    <TableCell className="font-mono text-[11px]">{f.id}</TableCell>
                    <TableCell className="font-mono text-[11px] text-cyan-700 dark:text-cyan-300">{shortId(f.case_id, 24)}</TableCell>
                    <TableCell><CaseStatusBadge status={f.status} size="sm" /></TableCell>
                    <TableCell className="text-[11px] text-slate-600 dark:text-slate-400">{f.regulator_ref || '—'}</TableCell>
                    <TableCell className="text-[11px] text-slate-600 dark:text-slate-400">{f.outcome || '—'}</TableCell>
                    <TableCell>
                      <div className="flex flex-wrap gap-1" onClick={(e) => e.stopPropagation()}>
                        <Button size="sm" variant="outline" className="h-6 text-[9px] px-1.5" disabled={ackStr.isPending} onClick={() => ackStr.mutate(f.id)}>Acknowledge</Button>
                        <Button size="sm" variant="outline" className="h-6 text-[9px] px-1.5" disabled={decideStr.isPending} onClick={() => decideStr.mutate({ id: f.id, approved: true })}>Approve</Button>
                        <Button size="sm" variant="outline" className="h-6 text-[9px] px-1.5" disabled={decideStr.isPending} onClick={() => decideStr.mutate({ id: f.id, approved: false })}>Reject</Button>
                        <Button size="sm" variant="outline" className="h-6 text-[9px] px-1.5" disabled={submitStr.isPending} onClick={() => { const ref = window.prompt('Regulator reference for submission:'); if (ref) submitStr.mutate({ id: f.id, ref }) }}>Submit</Button>
                        <Button size="sm" variant="outline" className="h-6 text-[9px] px-1.5" disabled={outcomeStr.isPending} onClick={() => { const o = window.prompt('Outcome: PROSECUTED | CLOSED_NO_ACTION | UNDER_INVESTIGATION'); if (o === 'PROSECUTED' || o === 'CLOSED_NO_ACTION' || o === 'UNDER_INVESTIGATION') outcomeStr.mutate({ id: f.id, outcome: o }) }}>Outcome</Button>
                      </div>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
        </Panel>

        <Panel title="Reporting Funnel" subtitle="Current counts by STR lifecycle stage." className="xl:col-span-4">
          {funnel.isLoading ? <LoadingBlock /> : funnel.error ? <ErrorBlock message={(funnel.error as Error).message} onRetry={() => funnel.refetch()} /> : funnelEntries.length === 0 ? <EmptyBlock detail="No funnel data." /> : (
            <div className="space-y-3">
              {funnelEntries.map(([k, v]) => (
                <div key={k} className="flex items-center justify-between gap-3">
                  <div className="text-[11px] text-slate-700 dark:text-slate-300">{k.replaceAll('_', ' ')}</div>
                  <div className="flex items-center gap-2">
                    <div className="w-28 h-2 rounded-full bg-slate-200 dark:bg-slate-800 overflow-hidden"><div className="h-full bg-cyan-500 rounded-full" style={{ width: `${Math.min(100, (Number(v) / Math.max(1, ...funnelEntries.map(([,n]) => Number(n)))) * 100)}%` }} /></div>
                    <span className="font-mono text-[11px] text-slate-600 dark:text-slate-400 w-8 text-right">{Number(v)}</span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </Panel>
      </div>
    </div>
  )
}
