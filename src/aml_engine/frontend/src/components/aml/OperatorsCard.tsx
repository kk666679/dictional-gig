import { Panel, EmptyBlock } from '@/components/dashboard/primitives'
import type { Operator } from '@/types/aml'

export function OperatorsCard({ operators }: { operators: Operator[] | null | undefined }) {
  const rows = Array.isArray(operators) ? operators : [];
  return (
    <Panel title="Operators / Linked Persons" subtitle="Known operators associated with the entity (where backend-provided).">
      {rows.length === 0 ? <EmptyBlock title="No operator data available" detail="No backend-provided operator records for this entity. // BLOCKED: operator model/endpoint not verified." /> : (
        <div className="space-y-2">
          {rows.map((o) => (
            <div key={o.operator_id} className="rounded-md border border-slate-200 dark:border-slate-700 p-3 bg-slate-50 dark:bg-slate-900/40 text-[11px]">
              <div className="font-medium text-slate-800 dark:text-slate-200">{o.name}</div>
              <div className="text-slate-500 font-mono">{o.operator_id}{o.role ? ` · ${o.role}` : ''}</div>
            </div>
          ))}
        </div>
      )}
    </Panel>
  );
}
