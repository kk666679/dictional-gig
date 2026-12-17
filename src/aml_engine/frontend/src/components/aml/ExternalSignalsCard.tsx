import { Panel, EmptyBlock } from '@/components/dashboard/primitives'
import type { ExternalIntelligenceSignal } from '@/types/aml'
import { fmtDate } from '@/lib/format'

export function ExternalSignalsCard({ signals }: { signals: ExternalIntelligenceSignal[] | null | undefined }) {
  const rows = Array.isArray(signals) ? signals : [];
  return (
    <Panel title="External Intelligence Signals" subtitle="External/adverse signals for analyst context. Not proof of wrongdoing.">
      {rows.length === 0 ? <EmptyBlock title="No external signals available" detail="No backend-provided external intelligence signals for this entity." /> : (
        <div className="space-y-2">
          {rows.map((s) => (
            <div key={s.id} className="rounded-md border border-slate-200 dark:border-slate-700 p-3 bg-slate-50 dark:bg-slate-900/40">
              <div className="flex items-center justify-between gap-2"><div className="text-[12px] font-medium text-slate-900 dark:text-slate-100">{s.title}</div><span className="text-[10px] font-mono text-slate-500">{s.severity || '—'}</span></div>
              <div className="mt-1 text-[10px] text-slate-500">{s.source} · {s.category} · {fmtDate(s.received_at)}</div>
              {s.summary ? <div className="mt-1 text-[11px] text-slate-600 dark:text-slate-400">{s.summary}</div> : null}
              {s.reference ? <div className="mt-1 text-[10px] font-mono text-slate-500 break-all">{s.reference}</div> : null}
            </div>
          ))}
        </div>
      )}
    </Panel>
  );
}
