import { useEffect, useMemo, useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Download, Network, Search, ZoomIn } from 'lucide-react'
import { amlApi } from '@/services/amlApi'
import type { PageProps } from './types'
import { PageHeader, Panel, LoadingBlock, EmptyBlock, ErrorBlock, MetricCard } from '@/components/dashboard/primitives'
import { RiskBadge } from '@/components/dashboard/badges'
import { Input } from '@/components/ui/input'
import { Button } from '@/components/ui/button'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { fmtDate, fmtMoney, fmtNum, shortId } from '@/lib/format'
import { InvestigationCanvas } from '@/features/investigation/canvas/InvestigationCanvas'
import { flowGraphToXyflow } from '@/features/investigation/canvas/flowGraphAdapter'
import { layoutWithElk } from '@/features/investigation/canvas/layouts/elkLayout'
import { EntityInspector } from '@/features/investigation/panels/EntityInspector'
import { RelationshipTable, type RelationshipTableRow } from '@/features/relationship-table/components/RelationshipTable'
import { useGraphStore } from '@/stores/graphStore'

export default function NetworkPage({ query, selectedEntityId, setSelectedEntityId, onOpenEntity }: PageProps) {
  const graph = useQuery({ queryKey: ['flow-graph'], queryFn: amlApi.flowGraph })
  const txns = useQuery({ queryKey: ['transactions'], queryFn: amlApi.transactions })
  const [local, setLocal] = useState('')
  const [minRisk, setMinRisk] = useState(0)
  const canvasSelectedId = useGraphStore((s) => s.selectedNodeId)

  const q = `${query} ${local}`.trim().toLowerCase()
  const filtered = useMemo(() => {
    const nodes = (graph.data?.nodes || []).filter((n) => (n.risk || 0) >= minRisk && (!q || [n.id, n.label, n.type].join(' ').toLowerCase().includes(q)))
    const ids = new Set(nodes.map((n) => n.id))
    const edges = (graph.data?.edges || []).filter((e) => ids.has(e.source) && ids.has(e.target))
    return { nodes, edges }
  }, [graph.data, minRisk, q])

  // Seed the canonical canvas store from the real flow-graph payload (deterministic ELK layout).
  useEffect(() => {
    let cancelled = false
    const { nodes, edges } = flowGraphToXyflow(filtered)
    void layoutWithElk(nodes, edges).then((laid) => {
      if (cancelled) return
      const store = useGraphStore.getState()
      store.setGraph(laid, edges)
      const wanted = selectedEntityId && laid.some((n) => n.id === selectedEntityId) ? selectedEntityId : laid[0]?.id ?? null
      store.selectNode(wanted)
    })
    return () => {
      cancelled = true
    }
    // selectedEntityId handled by the sync effect below; reseed only on filter/data change.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [filtered])

  // Two-way selection sync between PageProps state and the canvas store.
  useEffect(() => {
    if (canvasSelectedId && canvasSelectedId !== selectedEntityId) setSelectedEntityId(canvasSelectedId)
  }, [canvasSelectedId, selectedEntityId, setSelectedEntityId])
  useEffect(() => {
    if (selectedEntityId && selectedEntityId !== canvasSelectedId && filtered.nodes.some((n) => n.id === selectedEntityId)) {
      useGraphStore.getState().selectNode(selectedEntityId)
    }
  }, [selectedEntityId, canvasSelectedId, filtered.nodes])

  const nodeLabel = useMemo(() => new Map((graph.data?.nodes || []).map((n) => [n.id, n.label])), [graph.data])
  const activeId = canvasSelectedId || selectedEntityId || filtered.nodes[0]?.id || null
  const active = activeId ? filtered.nodes.find((n) => n.id === activeId) : undefined
  const activeEdges = useMemo(
    () => filtered.edges.filter((e) => e.source === activeId || e.target === activeId).sort((a, b) => b.amount - a.amount),
    [filtered.edges, activeId],
  )
  const maxAmount = Math.max(1, ...filtered.edges.map((e) => e.amount || 0))

  const relationshipRows: RelationshipTableRow[] = useMemo(() => {
    if (!activeId) return []
    return (txns.data || [])
      .filter((t) => t.source_account === activeId || t.destination_account === activeId)
      .map((t) => {
        const other = t.source_account === activeId ? t.destination_account : t.source_account
        return {
          id: t.transaction_id,
          counterparty: nodeLabel.get(other) || other,
          channel: t.payment_channel,
          amount: t.amount,
          currency: t.currency,
          time: fmtDate(t.transaction_time),
          nodeId: other,
        }
      })
  }, [txns.data, activeId, nodeLabel])

  return (
    <div className="p-3 sm:p-4 space-y-4">
      <PageHeader
        title="Fund Flow Network"
        subtitle="Interactive transaction relationship view across accounts/entities. Use this to inspect flows, counterparties, and risk concentration. Graph is evidence for investigation, not proof by itself."
        actions={
          <Button variant="outline" size="sm" className="h-9 text-[11px]" asChild>
            <a href={amlApi.flowGraphExportUrl()} download>
              <Download size={13} className="mr-1.5" />Export graph
            </a>
          </Button>
        }
      />

      <div className="grid grid-cols-2 xl:grid-cols-4 gap-3">
        <MetricCard label="Visible Nodes" value={fmtNum(filtered.nodes.length)} hint={`of ${(graph.data?.nodes || []).length}`} icon={<Network size={16} />} />
        <MetricCard label="Visible Edges" value={fmtNum(filtered.edges.length)} hint="Directed transfer relationships" />
        <MetricCard label="Max Edge Amount" value={fmtMoney(maxAmount)} hint="Largest visible transfer" tone="warn" />
        <MetricCard label="Selected Node Risk" value={active ? Math.round(active.risk || 0) : '—'} hint={active?.label || 'No selection'} tone={(active?.risk || 0) >= 75 ? 'danger' : 'default'} />
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-12 gap-4">
        <Panel title="Network Graph" subtitle="Click a node to inspect details. Use filters to focus; pan/zoom with the controls." className="xl:col-span-8" contentClassName="p-0">
          <div className="p-3 border-b border-slate-200 dark:border-slate-800 grid grid-cols-1 md:grid-cols-3 gap-2">
            <div className="relative md:col-span-2">
              <Search size={14} className="absolute left-2.5 top-2.5 text-slate-400" />
              <Input value={local} onChange={(e) => setLocal(e.target.value)} placeholder="Filter nodes by name/id..." className="h-9 pl-8 bg-white dark:bg-[#0a1220]" />
            </div>
            <div>
              <label className="text-[10px] text-slate-500 dark:text-slate-400">Min risk: <span className="font-mono">{minRisk}</span></label>
              <input type="range" min={0} max={100} value={minRisk} onChange={(e) => setMinRisk(Number(e.target.value))} className="w-full" />
            </div>
          </div>
          {graph.isLoading ? <LoadingBlock /> : graph.error ? <ErrorBlock message={(graph.error as Error).message} onRetry={() => graph.refetch()} /> : !filtered.nodes.length ? <EmptyBlock detail="No graph nodes match the current filter." /> : (
            <div className="h-[560px]">
              <InvestigationCanvas />
            </div>
          )}
        </Panel>

        <Panel title="Selected Node" subtitle={active ? active.label : 'Select a node'} className="xl:col-span-4">
          {!active && !canvasSelectedId ? <EmptyBlock title="No node selected" /> : (
            <div className="space-y-4">
              <div>
                <div className="text-sm font-semibold text-slate-900 dark:text-slate-100 break-words">{active?.label}</div>
                <div className="mt-1 text-[11px] font-mono text-slate-500 dark:text-slate-400 break-all">{activeId}</div>
                <div className="mt-2 flex items-center gap-2 flex-wrap">
                  <RiskBadge score={active?.risk} />
                  {active && <span className="text-[10px] px-2 py-0.5 rounded border border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-300">{active.type}</span>}
                  {active?.suspected && <span className="text-[10px] px-2 py-0.5 rounded border border-amber-500/30 bg-amber-500/10 text-amber-700 dark:text-amber-300">Suspected</span>}
                </div>
              </div>
              <div className="flex gap-2 flex-wrap">
                {activeId && (
                  <Button size="sm" className="h-8 text-[11px]" onClick={() => onOpenEntity(activeId)}>
                    <ZoomIn size={13} className="mr-1.5" />Open entity profile
                  </Button>
                )}
              </div>
              <div className="h-[300px] rounded-lg border border-slate-200 dark:border-slate-700 overflow-hidden">
                <EntityInspector />
              </div>
              <div>
                <div className="text-[11px] font-semibold text-slate-800 dark:text-slate-200 mb-2">Connected Flows</div>
                <div className="rounded-lg border border-slate-200 dark:border-slate-700 overflow-hidden">
                  <Table>
                    <TableHeader><TableRow className="border-slate-200 dark:border-slate-800 hover:bg-transparent"><TableHead className="text-[10px]">Counterparty</TableHead><TableHead className="text-[10px]">Amount</TableHead><TableHead className="text-[10px]">Count</TableHead></TableRow></TableHeader>
                    <TableBody>
                      {activeEdges.length === 0 ? <TableRow><TableCell colSpan={3} className="text-[11px] text-slate-500 py-6 text-center">No edges.</TableCell></TableRow> : activeEdges.slice(0, 10).map((e, i) => {
                        const other = e.source === activeId ? e.target : e.source
                        const dir = e.source === activeId ? 'Out to' : 'In from'
                        return (
                          <TableRow key={i} className="border-slate-200/80 dark:border-slate-800/80 cursor-pointer" onClick={() => { setSelectedEntityId(other); useGraphStore.getState().selectNode(other) }}>
                            <TableCell className="text-[10px]"><div className="text-slate-500">{dir}</div><div className="font-mono text-slate-800 dark:text-slate-200 truncate max-w-[170px]">{shortId(nodeLabel.get(other) || other, 20)}</div></TableCell>
                            <TableCell className="font-mono text-[11px]">{fmtMoney(e.amount)}</TableCell>
                            <TableCell className="font-mono text-[11px]">{e.count}</TableCell>
                          </TableRow>
                        )
                      })}
                    </TableBody>
                  </Table>
                </div>
              </div>
            </div>
          )}
        </Panel>
      </div>

      <Panel title="Selected Entity Transactions" subtitle={activeId ? `Transactions incident to ${active?.label || activeId}` : 'Select a node to list its transactions.'} contentClassName="p-0">
        {txns.isLoading ? <LoadingBlock /> : txns.error ? <ErrorBlock message={(txns.error as Error).message} onRetry={() => txns.refetch()} /> : (
          <RelationshipTable
            rows={relationshipRows}
            selectedNodeId={activeId}
            onSelectNode={(id) => { setSelectedEntityId(id); useGraphStore.getState().selectNode(id) }}
            query={query}
          />
        )}
      </Panel>
    </div>
  )
}
