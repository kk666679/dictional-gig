import { Panel, EmptyBlock } from '@/components/dashboard/primitives'
import type { TransactionalFinding } from '@/types/aml'
import { fmtDate, fmtMoney } from '@/lib/format'

function MetricRow({ k, v }: { k: string; v: string }) {
  return <div className="flex justify-between gap-3 text-[11px]"><dt className="text-slate-500">{k}</dt><dd className="font-mono text-slate-800 dark:text-slate-200 text-right break-all">{v}</dd></div>;
}

export function FindingList({ findings }: { findings: TransactionalFinding[] | null | undefined }) {
  const rows = Array.isArray(findings) ? findings : [];
  return (
    <Panel title="Transactional Findings" subtitle="Type-specific detection findings with metrics and evidence references.">
      {rows.length === 0 ? (
        <EmptyBlock title="No structured transactional findings" detail="No backend-provided typed findings available. // BLOCKED: typed findings endpoint/field not verified." />
      ) : (
        <div className="space-y-3">
          {rows.map((f, idx) => (
            <div key={`${f.type}-${f.entity_id}-${idx}`} className="rounded-lg border border-slate-200 dark:border-slate-700 p-3 bg-slate-50 dark:bg-slate-900/40">
              <div className="flex flex-wrap items-center gap-2">
                <span className="text-[10px] uppercase tracking-wide px-2 py-0.5 rounded border border-cyan-500/30 text-cyan-700 dark:text-cyan-300 bg-cyan-500/10">{f.type.replaceAll('_', ' ')}</span>
                <span className="text-[10px] px-2 py-0.5 rounded border border-slate-300 dark:border-slate-600 text-slate-600 dark:text-slate-300">{f.severity}</span>
                <span className="ml-auto text-[10px] text-slate-500 font-mono">{fmtDate(f.detected_at)}</span>
              </div>
              <dl className="mt-3 space-y-1.5">
                {f.type === 'pass_through' && (<>
                  <MetricRow k="Inflow amount" v={fmtMoney(f.metrics.inflow_amount)} />
                  <MetricRow k="Outflow amount" v={fmtMoney(f.metrics.outflow_amount)} />
                  <MetricRow k="Retention ratio" v={String(f.metrics.retention_ratio)} />
                  <MetricRow k="Window (hours)" v={String(f.metrics.window_hours)} />
                  <MetricRow k="Counterparties" v={String(f.metrics.counterparties)} />
                </>)}
                {f.type === 'structuring' && (<>
                  <MetricRow k="Transaction count" v={String(f.metrics.transaction_count)} />
                  <MetricRow k="Total amount" v={fmtMoney(f.metrics.total_amount)} />
                  <MetricRow k="Threshold amount" v={fmtMoney(f.metrics.threshold_amount)} />
                  <MetricRow k="Window (hours)" v={String(f.metrics.window_hours)} />
                  <MetricRow k="Average amount" v={fmtMoney(f.metrics.average_amount)} />
                </>)}
                {f.type === 'profile_mismatch' && (<>
                  <MetricRow k="Declared profile" v={f.metrics.declared_profile} />
                  <MetricRow k="Observed pattern" v={f.metrics.observed_pattern} />
                  <MetricRow k="Mismatch score" v={String(f.metrics.mismatch_score)} />
                  <MetricRow k="Anomaly count" v={String(f.metrics.anomaly_count)} />
                </>)}
                {f.type === 'high_risk_counterparty' && (<>
                  <MetricRow k="Counterparty" v={f.metrics.counterparty_id} />
                  <MetricRow k="Counterparty risk tier" v={f.metrics.counterparty_risk_tier} />
                  <MetricRow k="Exposure amount" v={fmtMoney(f.metrics.exposure_amount)} />
                  <MetricRow k="Transaction count" v={String(f.metrics.transaction_count)} />
                </>)}
              </dl>
              <div className="mt-2 text-[11px]"><span className="text-slate-500">Evidence IDs:</span> <span className="font-mono text-slate-800 dark:text-slate-200 break-all">{f.evidence_ids?.length ? f.evidence_ids.join(', ') : '—'}</span></div>
            </div>
          ))}
        </div>
      )}
    </Panel>
  );
}
