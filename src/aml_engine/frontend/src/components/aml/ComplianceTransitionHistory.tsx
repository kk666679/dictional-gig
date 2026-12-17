import { Panel, EmptyBlock } from '@/components/dashboard/primitives'
import { ComplianceStageBadge } from './ComplianceStageBadge'
import type { ComplianceStageTransition } from '@/types/aml'
import { fmtDate } from '@/lib/format'

export function ComplianceTransitionHistory({ transitions }: { transitions: ComplianceStageTransition[] | null | undefined }) {
  const rows = Array.isArray(transitions) ? transitions : [];
  return (
    <Panel title="Compliance Transition History" subtitle="Append-only record of stage changes (actor, timestamp, rationale, evidence).">
      {rows.length === 0 ? (
        <EmptyBlock title="No compliance transitions recorded" detail="No backend-confirmed compliance stage transitions available for this entity. // BLOCKED: transition history endpoint/fields not verified." />
      ) : (
        <div className="space-y-3">
          {rows.map((t) => (
            <div key={t.id} className="rounded-lg border border-slate-200 dark:border-slate-700 p-3 bg-slate-50 dark:bg-slate-900/40">
              <div className="flex flex-wrap items-center gap-2">
                <ComplianceStageBadge stage={t.previous_stage} />
                <span className="text-slate-400 text-xs">→</span>
                <ComplianceStageBadge stage={t.new_stage} />
                <span className="ml-auto text-[10px] text-slate-500 font-mono">{fmtDate(t.timestamp)}</span>
              </div>
              <div className="mt-2 grid grid-cols-1 md:grid-cols-2 gap-2 text-[11px]">
                <div><span className="text-slate-500">Actor:</span> <span className="font-mono text-slate-800 dark:text-slate-200">{t.actor_id}</span> <span className="text-slate-500">({t.actor_role})</span></div>
                <div><span className="text-slate-500">Case:</span> <span className="font-mono text-slate-800 dark:text-slate-200">{t.case_id || '—'}</span></div>
                <div><span className="text-slate-500">STR ref:</span> <span className="font-mono text-slate-800 dark:text-slate-200">{t.str_reference || '—'}</span></div>
                <div><span className="text-slate-500">Corroboration ref:</span> <span className="font-mono text-slate-800 dark:text-slate-200">{t.corroboration_reference || '—'}</span></div>
              </div>
              <div className="mt-2 text-[11px]"><span className="text-slate-500">Rationale:</span> <span className="text-slate-800 dark:text-slate-200">{t.rationale || '—'}</span></div>
              <div className="mt-1 text-[11px]"><span className="text-slate-500">Evidence IDs:</span> <span className="font-mono text-slate-800 dark:text-slate-200 break-all">{(t.evidence_ids || []).length ? t.evidence_ids.join(', ') : '—'}</span></div>
              {t.legal_or_policy_basis ? <div className="mt-1 text-[11px]"><span className="text-slate-500">Legal/policy basis:</span> <span className="text-slate-800 dark:text-slate-200">{t.legal_or_policy_basis}</span></div> : null}
            </div>
          ))}
        </div>
      )}
    </Panel>
  );
}
