import { useQuery } from '@tanstack/react-query'
import { AlertTriangle, ArrowUpRight, ShieldAlert } from 'lucide-react'
import { amlApi } from '@/services/amlApi'
import type { PageProps } from './types'
import { PageHeader, Panel, LoadingBlock, EmptyBlock, ErrorBlock } from '@/components/dashboard/primitives'
import { RiskBadge } from '@/components/dashboard/badges'
import { GuidanceBanner } from '@/components/dashboard/GuidanceBanner'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { fmtMoney, fmtNum } from '@/lib/format'

export default function RiskIntelligencePage({ onOpenEntity }: PageProps) {
  const distribution = useQuery({ queryKey: ['risk-dist'], queryFn: amlApi.riskDistribution })
  const entities = useQuery({ queryKey: ['top-entities', 15], queryFn: () => amlApi.topEntities(15) })
  const merchants = useQuery({ queryKey: ['merchant-aggregates', 50], queryFn: () => amlApi.merchantAggregates(50) })
  const failed = distribution.error || entities.error || merchants.error

  return <div className="p-3 sm:p-4 space-y-4">
    <PageHeader title="Risk Intelligence" subtitle="Review configured indicators, entity risk rankings, and merchant aggregates from backend data." />
    <GuidanceBanner title="Compliance interpretation">
      Risk scores and merchant patterns are investigative indicators. They do not establish wrongdoing or replace a human compliance determination. Legal authority is not inferred from statistical patterns.
    </GuidanceBanner>
    {failed ? <ErrorBlock message={(failed as Error).message} onRetry={() => { void distribution.refetch(); void entities.refetch(); void merchants.refetch() }} /> : null}
    <div className="grid grid-cols-1 xl:grid-cols-2 gap-4">
      <Panel title="Risk distribution" subtitle="Backend-reported entity counts by risk tier.">
        {distribution.isLoading ? <LoadingBlock /> : distribution.data?.length ? <div className="space-y-3">{distribution.data.map((item) => {
          const row = item as any
          const label = String(row.name ?? row.classification ?? row.tier ?? row.risk_tier ?? 'Unspecified')
          const count = Number(row.value ?? row.count ?? row.entity_count ?? 0)
          const total = Math.max(1, distribution.data!.reduce((sum, value) => sum + Number((value as any).value ?? (value as any).count ?? (value as any).entity_count ?? 0), 0))
          return <div key={label} className="space-y-1"><div className="flex justify-between text-xs"><span>{label.replaceAll('_', ' ')}</span><span className="font-mono">{fmtNum(count)}</span></div><div className="h-2 rounded bg-slate-100 dark:bg-slate-800"><div className="h-full rounded bg-cyan-500" style={{ width: `${Math.min(100, count / total * 100)}%` }} /></div></div>
        })}</div> : <EmptyBlock title="No risk distribution available" />}
      </Panel>
      <Panel title="Interpretation" subtitle="How to use the indicators in an investigation.">
        <div className="space-y-3 text-xs text-slate-600 dark:text-slate-300">
          <p className="flex gap-2"><AlertTriangle size={15} className="shrink-0 text-amber-500" /> A risk tier prioritizes review; it is not a finding of legal liability.</p>
          <p className="flex gap-2"><ShieldAlert size={15} className="shrink-0 text-cyan-600" /> Review rule explanations and transaction evidence in the entity and alert workspaces.</p>
          <p>Merchant aggregate ratios describe observed data within the backend supplied window. They do not establish intent or a legal threshold.</p>
        </div>
      </Panel>
    </div>
    <Panel title="Top entities by risk score" subtitle="Ranked by the backend response. Select an entity to review its profile and available evidence.">
      {entities.isLoading ? <LoadingBlock /> : entities.data?.length ? <div className="overflow-auto"><Table><TableHeader><TableRow><TableHead>Entity</TableHead><TableHead>Risk</TableHead><TableHead>Score</TableHead><TableHead>Flags</TableHead></TableRow></TableHeader><TableBody>{entities.data.slice(0, 15).map((entity) => <TableRow key={entity.entity_id} className="cursor-pointer" onClick={() => onOpenEntity(entity.entity_id)}><TableCell><div className="font-medium">{entity.name || 'Unnamed entity'}</div><div className="font-mono text-[10px] text-slate-500">{entity.entity_id}</div></TableCell><TableCell><RiskBadge level={entity.classification} score={entity.score} /></TableCell><TableCell className="font-mono">{Number.isFinite(entity.score) ? entity.score.toFixed(1) : '—'}</TableCell><TableCell><span className="inline-flex items-center gap-1 text-xs">Open profile <ArrowUpRight size={12} /></span></TableCell></TableRow>)}</TableBody></Table></div> : <EmptyBlock title="No entity risk data available" />}
    </Panel>
    <Panel title="Rule contribution comparison" subtitle="Structured per-rule contributions are required for a defensible comparison.">
      <EmptyBlock title="Structured rule contributions are not available" detail="// BLOCKED: the entity risk endpoint returns an aggregate score and explanation only. A backend RiskAssessment contract with rule IDs, contribution values, timestamps, and applicable legal basis is required." />
    </Panel>
    <Panel title="Merchant aggregates" subtitle="Backend-derived transaction aggregates. Ratios are descriptive and require analyst review.">
      {merchants.isLoading ? <LoadingBlock /> : merchants.data?.items?.length ? <div className="overflow-auto"><Table><TableHeader><TableRow><TableHead>Merchant</TableHead><TableHead>MCC</TableHead><TableHead>Transactions</TableHead><TableHead>Volume</TableHead><TableHead>Avg ticket</TableHead><TableHead>Category median</TableHead><TableHead>Night activity</TableHead></TableRow></TableHeader><TableBody>{merchants.data.items.map((merchant) => <TableRow key={merchant.merchant_id}><TableCell><div className="font-medium">{merchant.name || 'Unnamed merchant'}</div><div className="font-mono text-[10px] text-slate-500">{merchant.merchant_id}</div><div className="text-[10px] text-slate-500">Window: {merchant.window}</div></TableCell><TableCell>{merchant.mcc || '—'}</TableCell><TableCell>{fmtNum(merchant.transaction_count)}</TableCell><TableCell>{fmtMoney(merchant.total_volume)}</TableCell><TableCell>{fmtMoney(merchant.avg_ticket_size)}</TableCell><TableCell>{fmtMoney(merchant.category_median_ticket)}</TableCell><TableCell>{(merchant.night_transaction_ratio * 100).toFixed(1)}%</TableCell></TableRow>)}</TableBody></Table></div> : <EmptyBlock title="No merchant aggregate data available" detail="The backend returned no merchant aggregates for the selected window." />}
    </Panel>
  </div>
}
