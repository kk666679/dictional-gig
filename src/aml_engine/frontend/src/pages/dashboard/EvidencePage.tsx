import { useState, useEffect } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { FileText, Link2, Search, Upload } from 'lucide-react'
import { amlApi } from '@/services/amlApi'
import type { PageProps } from './types'
import { PageHeader, Panel, LoadingBlock, EmptyBlock, ErrorBlock, MetricCard } from '@/components/dashboard/primitives'
import { Input } from '@/components/ui/input'
import { Button } from '@/components/ui/button'
import { Textarea } from '@/components/ui/textarea'
import { shortId } from '@/lib/format'
import { DndContext } from '@dnd-kit/core'
import { EvidenceDrawer } from '@/features/investigation/evidence/EvidenceDrawer'
import { mapCaseEvidence, useInvestigationStore } from '@/stores/investigationStore'

export default function EvidencePage({ selectedCaseId, setSelectedCaseId, selectedEntityId }: PageProps) {
  const qc = useQueryClient()
  const cases = useQuery({ queryKey: ['cases'], queryFn: amlApi.investigations })
  const [casePick, setCasePick] = useState('')
  const [noteName, setNoteName] = useState('')
  const [search, setSearch] = useState('')
  const [searchQuery, setSearchQuery] = useState('')
  const [file, setFile] = useState<File | null>(null)
  const [linkEntity, setLinkEntity] = useState(selectedEntityId || '')

  useEffect(() => { setLinkEntity(selectedEntityId || '') }, [selectedEntityId])
  const activeCaseId = selectedCaseId || casePick || cases.data?.[0]?.case_id || ''
  useEffect(() => { if (!selectedCaseId && cases.data?.[0]?.case_id) setSelectedCaseId(cases.data[0].case_id) }, [cases.data, selectedCaseId, setSelectedCaseId])

  const items = useQuery({ queryKey: ['case-evidence', activeCaseId], queryFn: () => amlApi.caseEvidence(activeCaseId), enabled: !!activeCaseId })

  // Sync case evidence into the feature store backing EvidenceDrawer/EvidenceCard.
  useEffect(() => {
    const store = useInvestigationStore.getState()
    store.setActiveCase(activeCaseId || null)
    store.setEvidence((items.data || []).map(mapCaseEvidence))
  }, [items.data, activeCaseId])
  const searchRes = useQuery({ queryKey: ['evidence-search', activeCaseId, searchQuery], queryFn: () => amlApi.searchEvidence(activeCaseId, searchQuery), enabled: !!activeCaseId && !!searchQuery })

  const addNote = useMutation({
    mutationFn: () => amlApi.addCaseNote(activeCaseId, { name: noteName, kind: 'note', source: 'analyst', linked_entity_ids: linkEntity ? [linkEntity] : [] }),
    onSuccess: () => { setNoteName(''); qc.invalidateQueries({ queryKey: ['case-evidence', activeCaseId] }) },
  })
  const upload = useMutation({
    mutationFn: () => { if (!file) throw new Error('Choose a file first'); return amlApi.uploadCaseEvidence(activeCaseId, file, linkEntity || undefined) },
    onSuccess: () => { setFile(null); qc.invalidateQueries({ queryKey: ['case-evidence', activeCaseId] }) },
  })

  const selectedCase = (cases.data || []).find((c) => c.case_id === activeCaseId)

  return (
    <div className="p-3 sm:p-4 space-y-4">
      <PageHeader title="Evidence & Documents" subtitle="Manage case evidence, analyst notes, and semantic document search. Link evidence to entities for explainable investigation context." />

      <div className="grid grid-cols-2 xl:grid-cols-4 gap-3">
        <MetricCard label="Cases" value={(cases.data || []).length} hint="Available case repositories" />
        <MetricCard label="Evidence Items" value={(items.data || []).length} hint={activeCaseId || 'No case selected'} />
        <MetricCard label="Selected Case" value={selectedCase ? shortId(selectedCase.case_id, 14) : '—'} hint={selectedCase?.entity_id || 'None'} />
        <MetricCard label="Search Results" value={searchQuery ? (searchRes.data?.results?.length || 0) : 0} hint={searchQuery ? 'Current query' : 'Run a search'} />
      </div>

      <Panel title="Case Evidence Workspace" subtitle="Choose a case, upload documents, add notes, and search indexed evidence.">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          <div>
            <label className="text-[11px] text-slate-500 dark:text-slate-400">Case</label>
            <select value={activeCaseId} onChange={(e) => { setCasePick(e.target.value); setSelectedCaseId(e.target.value) }} className="mt-1 h-9 w-full rounded-md border border-slate-200 dark:border-slate-700 bg-white dark:bg-[#0a1220] px-3 text-sm">
              <option value="">Select case...</option>
              {(cases.data || []).map((c) => <option key={c.case_id} value={c.case_id}>{c.case_id} · {c.entity_id}</option>)}
            </select>
          </div>
          <div>
            <label className="text-[11px] text-slate-500 dark:text-slate-400">Link entity (optional)</label>
            <Input value={linkEntity} onChange={(e) => setLinkEntity(e.target.value)} placeholder="entity/account id" className="mt-1 h-9 bg-white dark:bg-[#0a1220]" />
          </div>
          <div>
            <label className="text-[11px] text-slate-500 dark:text-slate-400">Semantic search</label>
            <div className="mt-1 flex gap-2">
              <Input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search evidence content..." className="h-9 bg-white dark:bg-[#0a1220]" />
              <Button variant="outline" className="h-9" onClick={() => setSearchQuery(search.trim())}><Search size={14} /></Button>
            </div>
          </div>
        </div>

        <div className="mt-4 grid grid-cols-1 lg:grid-cols-2 gap-4">
          <div className="rounded-lg border border-slate-200 dark:border-slate-700 p-4 bg-slate-50 dark:bg-slate-900/40 space-y-3">
            <div className="text-[11px] font-semibold text-slate-800 dark:text-slate-200">Add Investigator Note</div>
            <Textarea value={noteName} onChange={(e) => setNoteName(e.target.value)} placeholder="Note / observation / interview summary..." className="min-h-[100px] bg-white dark:bg-[#0a1220] text-xs" />
            {addNote.error && <div className="text-[11px] text-red-600 dark:text-red-300">{(addNote.error as Error).message}</div>}
            <Button size="sm" className="h-8 text-[11px]" disabled={!activeCaseId || !noteName.trim() || addNote.isPending} onClick={() => addNote.mutate()}><FileText size={13} className="mr-1.5" />Save note</Button>
          </div>
          <div className="rounded-lg border border-slate-200 dark:border-slate-700 p-4 bg-slate-50 dark:bg-slate-900/40 space-y-3">
            <div className="text-[11px] font-semibold text-slate-800 dark:text-slate-200">Upload Document</div>
            <input type="file" accept=".pdf,.docx,.html,.htm,.txt" onChange={(e) => setFile(e.target.files?.[0] || null)} className="block w-full text-xs text-slate-600 dark:text-slate-300 file:mr-3 file:rounded-md file:border file:border-slate-200 dark:file:border-slate-700 file:bg-white dark:file:bg-slate-900 file:px-3 file:py-2 file:text-xs" />
            <div className="text-[10px] text-slate-500 dark:text-slate-400">Supported: PDF, DOCX, HTML, TXT. Files are stored and indexed for semantic search (when configured).</div>
            {upload.error && <div className="text-[11px] text-red-600 dark:text-red-300">{(upload.error as Error).message}</div>}
            <Button size="sm" variant="outline" className="h-8 text-[11px]" disabled={!activeCaseId || !file || upload.isPending} onClick={() => upload.mutate()}><Upload size={13} className="mr-1.5" />Upload evidence</Button>
          </div>
        </div>
      </Panel>

      <div className="grid grid-cols-1 xl:grid-cols-12 gap-4">
        <Panel title="Evidence Locker" subtitle={activeCaseId ? `Case ${activeCaseId}` : 'Select a case'} className="xl:col-span-7" contentClassName="p-0">
          {!activeCaseId ? <EmptyBlock title="Select a case" /> : items.error ? <ErrorBlock message={(items.error as Error).message} onRetry={() => items.refetch()} /> : (
            <DndContext>
              <div className="h-[560px]">
                <EvidenceDrawer />
              </div>
            </DndContext>
          )}
        </Panel>

        <Panel title="Semantic Search Results" subtitle={searchQuery ? `Query: "${searchQuery}"` : 'Run a query to search indexed case evidence.'} className="xl:col-span-5">
          {!searchQuery ? <EmptyBlock title="No search run" detail="Enter a query and press search." /> : searchRes.isLoading ? <LoadingBlock /> : searchRes.error ? <ErrorBlock message={(searchRes.error as Error).message} onRetry={() => searchRes.refetch()} /> : !(searchRes.data?.results || []).length ? <EmptyBlock detail="No matching evidence chunks." /> : (
            <div className="space-y-3">
              {(searchRes.data?.results || []).map((r, i) => (
                <div key={i} className="rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-900/40 p-3">
                  <div className="flex items-center justify-between gap-2 text-[10px] text-slate-500">
                    <span className="inline-flex items-center gap-1"><Link2 size={11} />{r.source_name || 'evidence'}</span>
                    <span>{r.score != null ? `score ${Number(r.score).toFixed(3)}` : ''}</span>
                  </div>
                  <div className="mt-2 text-[11px] text-slate-700 dark:text-slate-300 whitespace-pre-wrap leading-relaxed">{r.content}</div>
                </div>
              ))}
            </div>
          )}
        </Panel>
      </div>
    </div>
  )
}
