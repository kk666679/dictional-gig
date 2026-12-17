import { Panel, EmptyBlock } from '@/components/dashboard/primitives'
import type { ScreeningResults, ScreeningHit } from '@/types/aml'
import { fmtDate } from '@/lib/format'

function Group({ title, hits }: { title: string; hits: ScreeningHit[] }) {
  return (
    <div className="rounded-lg border border-slate-200 dark:border-slate-700 p-3">
      <div className="flex items-center justify-between gap-2 mb-2">
        <div className="text-[11px] font-semibold text-slate-800 dark:text-slate-200">{title}</div>
        <div className="text-[10px] text-slate-500">{hits.length} hit(s)</div>
      </div>
      {hits.length === 0 ? <div className="text-[11px] text-slate-500">No recorded hits.</div> : (
        <div className="space-y-2">
          {hits.map((h) => (
            <div key={h.hit_id} className="rounded-md border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-900/40 p-2">
              <div className="flex flex-wrap items-center gap-2">
                <span className="text-[11px] font-medium text-slate-800 dark:text-slate-200">{h.matched_name}</span>
                <span className={`text-[10px] px-2 py-0.5 rounded border ${h.status === 'uncleared' ? 'border-red-500/30 text-red-700 dark:text-red-300 bg-red-500/10' : 'border-emerald-500/30 text-emerald-700 dark:text-emerald-300 bg-emerald-500/10'}`}>{h.status.replace('_', ' ')}</span>
                <span className="ml-auto text-[10px] font-mono text-slate-500">confidence {Math.round(h.confidence * 100)}%</span>
              </div>
              <div className="mt-1 text-[10px] text-slate-500">Source: {h.source}</div>
              <div className="mt-1 text-[10px] text-slate-500">Cleared by: <span className="font-mono">{h.cleared_by || '—'}</span> {h.cleared_at ? `· ${fmtDate(h.cleared_at)}` : ''}</div>
              {h.clearance_rationale ? <div className="mt-1 text-[10px] text-slate-600 dark:text-slate-400">Rationale: {h.clearance_rationale}</div> : null}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export function ScreeningCard({ screening }: { screening: ScreeningResults | null | undefined }) {
  return (
    <Panel title="Screening Results" subtitle="Sanctions, PEP, litigation, bankruptcy, and adverse media matches. Uncleared hits remain visible.">
      {!screening ? (
        <EmptyBlock title="Screening data not available" detail="Backend screening/clearance endpoint not verified. // BLOCKED: GET /api/entities/{id}/screening" />
      ) : (
        <div className="space-y-3">
          <Group title="Sanctions" hits={screening.sanctions || []} />
          <Group title="Politically Exposed Persons (PEP)" hits={screening.pep || []} />
          <Group title="Litigation" hits={screening.litigation || []} />
          <Group title="Bankruptcy" hits={screening.bankruptcy || []} />
          <Group title="Adverse media" hits={screening.adverse_media || []} />
        </div>
      )}
    </Panel>
  );
}
