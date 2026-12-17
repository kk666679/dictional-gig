import { Panel, EmptyBlock } from '@/components/dashboard/primitives'
import type { DueDiligenceState } from '@/types/aml'
import { fmtDate } from '@/lib/format'

export function DueDiligenceCard({ dd }: { dd: DueDiligenceState | null | undefined }) {
  return (
    <Panel title="Due Diligence" subtitle="SDD/CDD/EDD procedures, evidence references, actors, and timestamps.">
      {!dd ? (
        <EmptyBlock title="Due diligence data not available" detail="Backend does not expose structured DD checklist/procedure records for this entity. // BLOCKED: due-diligence state endpoint/fields not verified." />
      ) : (
        <div className="space-y-3">
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-[11px]">
            <div><div className="text-slate-500">Tier</div><div className="font-mono text-slate-900 dark:text-slate-100">{dd.tier}</div></div>
            <div><div className="text-slate-500">Completed at</div><div className="font-mono text-slate-900 dark:text-slate-100">{dd.completed_at ? fmtDate(dd.completed_at) : '—'}</div></div>
            <div><div className="text-slate-500">Reviewer</div><div className="font-mono text-slate-900 dark:text-slate-100">{dd.reviewer || '—'}</div></div>
            <div><div className="text-slate-500">Assignment basis</div><div className="text-slate-900 dark:text-slate-100">{dd.assignment_basis || '—'}</div></div>
          </div>
          <div className="space-y-2">
            {(dd.items || []).map((item) => (
              <div key={item.id} className="rounded-md border border-slate-200 dark:border-slate-700 p-3 bg-slate-50 dark:bg-slate-900/40">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="text-[11px] font-medium text-slate-800 dark:text-slate-200">{item.label}</span>
                  <span className="text-[10px] uppercase px-2 py-0.5 rounded border border-slate-300 dark:border-slate-600 text-slate-600 dark:text-slate-300">{item.procedure.replace('_', ' ')}</span>
                  <span className={`text-[10px] px-2 py-0.5 rounded border ${item.status === 'completed' ? 'border-emerald-500/30 text-emerald-700 dark:text-emerald-300 bg-emerald-500/10' : item.status === 'failed' ? 'border-red-500/30 text-red-700 dark:text-red-300 bg-red-500/10' : 'border-amber-500/30 text-amber-700 dark:text-amber-300 bg-amber-500/10'}`}>{item.status.replace('_', ' ')}</span>
                </div>
                <div className="mt-2 text-[10px] text-slate-500">Completed by: <span className="font-mono">{item.completed_by || '—'}</span> {item.completed_at ? `· ${fmtDate(item.completed_at)}` : ''}</div>
                <div className="mt-1 text-[10px] text-slate-500">Evidence IDs: <span className="font-mono break-all">{(item.evidence_ids || []).length ? item.evidence_ids.join(', ') : '—'}</span></div>
                {item.notes ? <div className="mt-1 text-[10px] text-slate-600 dark:text-slate-400">Notes: {item.notes}</div> : null}
              </div>
            ))}
          </div>
        </div>
      )}
    </Panel>
  );
}
