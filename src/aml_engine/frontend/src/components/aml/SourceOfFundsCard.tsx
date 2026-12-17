import { Panel, EmptyBlock } from '@/components/dashboard/primitives'
import type { SourceOfFunds } from '@/types/aml'
import { fmtDate } from '@/lib/format'

export function SourceOfFundsCard({ sof }: { sof: SourceOfFunds | null | undefined }) {
  return (
    <Panel title="Source of Funds" subtitle="Declared/verified source, verification outcome, evidence, actor, and timestamp.">
      {!sof ? (
        <EmptyBlock title="Source-of-funds data not available" detail="Backend does not expose source-of-funds verification records. // BLOCKED: GET /api/entities/{id}/source-of-funds" />
      ) : (
        <dl className="space-y-2 text-[11px]">
          <div className="flex justify-between gap-3"><dt className="text-slate-500">Declared source</dt><dd className="text-slate-800 dark:text-slate-200 text-right">{sof.declared_source || '—'}</dd></div>
          <div className="flex justify-between gap-3"><dt className="text-slate-500">Verified source</dt><dd className="text-slate-800 dark:text-slate-200 text-right">{sof.verified_source || '—'}</dd></div>
          <div className="flex justify-between gap-3"><dt className="text-slate-500">Verification status</dt><dd className="font-mono text-slate-800 dark:text-slate-200 text-right">{sof.verification_status}</dd></div>
          <div className="flex justify-between gap-3"><dt className="text-slate-500">Verified by</dt><dd className="font-mono text-slate-800 dark:text-slate-200 text-right">{sof.verified_by || '—'}</dd></div>
          <div className="flex justify-between gap-3"><dt className="text-slate-500">Verified at</dt><dd className="font-mono text-slate-800 dark:text-slate-200 text-right">{sof.verified_at ? fmtDate(sof.verified_at) : '—'}</dd></div>
          <div className="flex justify-between gap-3"><dt className="text-slate-500">Evidence IDs</dt><dd className="font-mono text-slate-800 dark:text-slate-200 text-right break-all">{(sof.evidence_ids || []).length ? sof.evidence_ids.join(', ') : '—'}</dd></div>
          {sof.outcome ? <div className="flex justify-between gap-3"><dt className="text-slate-500">Outcome</dt><dd className="text-slate-800 dark:text-slate-200 text-right">{sof.outcome}</dd></div> : null}
          {sof.explanation ? <div><dt className="text-slate-500 mb-1">Explanation</dt><dd className="text-slate-800 dark:text-slate-200">{sof.explanation}</dd></div> : null}
        </dl>
      )}
    </Panel>
  );
}
