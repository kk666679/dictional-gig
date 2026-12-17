import { RISK_DISCLAIMER, type RiskAssessment } from '@/types/aml'
import { Panel, EmptyBlock } from '@/components/dashboard/primitives'
import { cn } from '@/lib/utils'
import { assertSafeComplianceTerm } from '@/lib/terminology'

export function ExplainabilityPanel({ assessment }: { assessment: RiskAssessment | null | undefined }) {
  return (
    <Panel title="Risk Explainability" subtitle="Rule contributions and available legal basis.">
      <div className="space-y-3">
        <p className="text-[11px] text-amber-700 dark:text-amber-300 bg-amber-500/10 border border-amber-500/20 rounded-md px-3 py-2">
          {RISK_DISCLAIMER}
        </p>
        {!assessment ? (
          <EmptyBlock title="No structured risk assessment available" detail="Backend does not provide rule-level contribution breakdown for this entity. // BLOCKED: structured RiskAssessment contributions endpoint/field not verified." />
        ) : (
          <>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-[11px]">
              <div><div className="text-slate-500">Overall score</div><div className="font-mono text-slate-900 dark:text-slate-100">{assessment.score}</div></div>
              <div><div className="text-slate-500">Risk tier</div><div className="font-mono text-slate-900 dark:text-slate-100">{assessment.tier}</div></div>
              <div><div className="text-slate-500">Computed at</div><div className="font-mono text-slate-900 dark:text-slate-100 break-all">{assessment.computed_at}</div></div>
              <div><div className="text-slate-500">Contributions</div><div className="font-mono text-slate-900 dark:text-slate-100">{assessment.contributions?.length || 0}</div></div>
            </div>
            <div className="space-y-2">
              {(assessment.contributions || []).map((c) => {
                assertSafeComplianceTerm(c.summary, 'ExplainabilityPanel.summary');
                return (
                  <div key={`${c.rule_id}-${c.rule_name}`} className="rounded-lg border border-slate-200 dark:border-slate-700 p-3 bg-slate-50 dark:bg-slate-900/40">
                    <div className="flex items-center justify-between gap-2">
                      <div className="flex items-center gap-2 min-w-0">
                        <span className="font-mono text-[11px] text-cyan-700 dark:text-cyan-300">{c.rule_id}</span>
                        <span className="text-[12px] font-medium text-slate-900 dark:text-slate-100 truncate">{c.rule_name}</span>
                      </div>
                      <div className="flex items-center gap-2 shrink-0">
                        <span className={cn('text-[10px] px-2 py-0.5 rounded border', c.severity === 'HIGH' ? 'border-red-500/30 text-red-700 dark:text-red-300 bg-red-500/10' : c.severity === 'MEDIUM' ? 'border-amber-500/30 text-amber-700 dark:text-amber-300 bg-amber-500/10' : 'border-slate-300 dark:border-slate-600 text-slate-600 dark:text-slate-300')}>{c.severity}</span>
                        <span className="font-mono text-[11px] text-slate-700 dark:text-slate-300">+{c.contribution}</span>
                      </div>
                    </div>
                    <p className="mt-2 text-[11px] text-slate-600 dark:text-slate-400">{c.summary}</p>
                    {c.legal_basis && (
                      <div className="mt-2 text-[10px] text-slate-500 dark:text-slate-400">
                        Legal basis: {c.legal_basis.statute} §{c.legal_basis.section} ({c.legal_basis.jurisdiction}) — {c.legal_basis.status}
                        {c.legal_basis.authority ? ` · ${c.legal_basis.authority}` : ''}
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          </>
        )}
      </div>
    </Panel>
  );
}
