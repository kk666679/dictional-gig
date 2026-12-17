import { Panel, EmptyBlock } from '@/components/dashboard/primitives'
import type { DeviceLinkage } from '@/types/aml'
import { DEVICE_LINKAGE_DISCLAIMER } from '@/types/aml'
import { fmtDate } from '@/lib/format'

export function DeviceLinkageCard({ linkages }: { linkages: DeviceLinkage[] | null | undefined }) {
  const rows = Array.isArray(linkages) ? linkages : [];
  return (
    <Panel title="Device / Session Linkages" subtitle="Supporting linkage signals across entities.">
      <p className="text-[11px] text-slate-600 dark:text-slate-400 bg-slate-100 dark:bg-slate-900/50 border border-slate-200 dark:border-slate-700 rounded-md px-3 py-2 mb-3">{DEVICE_LINKAGE_DISCLAIMER}</p>
      {rows.length === 0 ? (
        <EmptyBlock title="No device linkage data available" detail="Backend device-linkage endpoint not verified. // BLOCKED: GET /api/entities/{id}/device-linkages" />
      ) : (
        <div className="space-y-2">
          {rows.map((d) => (
            <div key={d.device_id} className="rounded-md border border-slate-200 dark:border-slate-700 p-3 bg-slate-50 dark:bg-slate-900/40 text-[11px]">
              <div className="font-mono text-slate-800 dark:text-slate-200">{d.device_id}</div>
              <div className="mt-1 text-slate-500">IP: <span className="font-mono">{d.ip_address || '—'}</span> · Geo: {d.geolocation || '—'}</div>
              <div className="mt-1 text-slate-500">Linked entities: <span className="font-mono break-all">{(d.linked_entity_ids || []).join(', ') || '—'}</span></div>
              <div className="mt-1 text-slate-500">First seen: {fmtDate(d.first_seen)} · Last seen: {fmtDate(d.last_seen)}</div>
              {d.concurrent_sessions != null ? <div className="mt-1 text-slate-500">Concurrent sessions: {d.concurrent_sessions}</div> : null}
              {d.notes ? <div className="mt-1 text-slate-600 dark:text-slate-400">{d.notes}</div> : null}
            </div>
          ))}
        </div>
      )}
    </Panel>
  );
}
