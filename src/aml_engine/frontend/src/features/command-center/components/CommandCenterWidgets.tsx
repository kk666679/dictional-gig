import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Activity } from 'lucide-react';

/**
 * Props-driven command-center widgets. All values come from the caller
 * (dashboard pages backed by /api/dashboard/* and /api/scans/*); absent
 * data renders as an explicit empty state, never invented numbers.
 */

export interface KpiGauge { value: number | null; label: string; sub: string; color: string }
export interface KpiTile { label: string; value: string; tone?: string; widthPct?: number }

function GaugeRing({ value, label, sub, color }: KpiGauge) {
  const r = 44;
  const c = 2 * Math.PI * r;
  const pct = value === null ? 0 : Math.max(0, Math.min(100, value));
  const dash = (pct / 100) * c * 0.75;
  const track = c * 0.75;
  return (
    <div className="flex items-center gap-4 min-w-0">
      <div className="relative w-24 h-24 sm:w-28 sm:h-28 shrink-0">
        <svg viewBox="0 0 100 100" className="w-full h-full -rotate-[135deg]">
          <circle cx="50" cy="50" r={r} fill="none" stroke="#1f2b3d" strokeWidth="10" strokeDasharray={`${track} ${c}`} strokeLinecap="round" />
          <circle cx="50" cy="50" r={r} fill="none" stroke={color} strokeWidth="10" strokeDasharray={`${dash} ${c}`} strokeLinecap="round" style={{ filter: `drop-shadow(0 0 6px ${color})` }} />
        </svg>
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <span className="text-xl sm:text-2xl font-bold font-mono text-slate-900 dark:text-white">{value === null ? '—' : `${Math.round(value)}%`}</span>
        </div>
      </div>
      <div className="min-w-0">
        <div className="text-xs text-slate-500 dark:text-slate-400 uppercase tracking-wider leading-tight">{label}</div>
        <div className="text-sm text-slate-700 dark:text-slate-200 mt-1 leading-snug">{sub}</div>
      </div>
    </div>
  );
}

export function ExecutiveKpiStrip({ gauges = [], tiles = [] }: { gauges?: KpiGauge[]; tiles?: KpiTile[] }) {
  const cardCls = 'border-slate-200 dark:border-slate-700/60 bg-white/80 dark:bg-[#101a2b]/80 backdrop-blur';
  return (
    <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-12">
      {gauges.slice(0, 2).map((g) => (
        <Card key={g.label} className={`sm:col-span-1 xl:col-span-3 ${cardCls}`}>
          <CardContent className="p-4">
            <GaugeRing {...g} />
          </CardContent>
        </Card>
      ))}
      <Card className={`sm:col-span-2 xl:col-span-6 ${cardCls}`}>
        <CardContent className="p-4 grid grid-cols-2 gap-4 h-full md:grid-cols-4">
          {tiles.length === 0 && <div className="text-[11px] text-slate-500 col-span-full self-center">No KPI data supplied.</div>}
          {tiles.map((k) => (
            <div key={k.label} className="flex flex-col justify-center min-w-0">
              <div className="flex items-center gap-2 text-slate-500 dark:text-slate-400 text-[11px] uppercase tracking-wide">
                <span className="min-w-0 leading-tight">{k.label}</span>
              </div>
              <div className={`mt-2 text-2xl font-bold font-mono ${k.tone || 'text-slate-800 dark:text-slate-100'}`}>{k.value}</div>
              {typeof k.widthPct === 'number' && (
                <div className="mt-2 h-1 rounded bg-slate-200 dark:bg-slate-800 overflow-hidden"><div className="h-full bg-cyan-500/60" style={{ width: `${Math.max(0, Math.min(100, k.widthPct))}%` }} /></div>
              )}
            </div>
          ))}
        </CardContent>
      </Card>
    </div>
  );
}

export interface TypologyRow { name: string; value: number; pct: number; color: string }

export function TypologyFunnel({ rows = [], title = 'TYPOLOGY DETECTION MIX' }: { rows?: TypologyRow[]; title?: string }) {
  return (
    <Card className="border-slate-200 dark:border-slate-700/60 bg-white/80 dark:bg-[#101a2b]/80 backdrop-blur h-full min-h-0 flex flex-col">
      <CardHeader className="pb-2 pt-4 px-4">
        <CardTitle className="text-xs font-semibold tracking-wider text-slate-800 dark:text-slate-200 flex items-center gap-2 min-w-0">
          <Activity size={14} className="text-cyan-600 dark:text-cyan-300 shrink-0" />
          <span className="truncate">{title}</span>
        </CardTitle>
      </CardHeader>
      <CardContent className="px-4 pb-4 space-y-2 flex-1">
        {rows.length === 0 && <div className="text-[11px] text-slate-500">No typology scan data available.</div>}
        {rows.map((r) => (
          <div key={r.name}>
            <div className="flex justify-between text-[11px] mb-1 gap-3"><span className="text-slate-700 dark:text-slate-300 min-w-0 truncate">{r.name}</span><span className="font-mono text-slate-500 dark:text-slate-400 shrink-0">{r.value} · {Math.round(r.pct)}%</span></div>
            <div className="h-2 rounded bg-slate-200 dark:bg-slate-800 overflow-hidden"><div className={`h-full ${r.color}`} style={{ width: `${Math.max(0, Math.min(100, r.pct))}%` }} /></div>
          </div>
        ))}
      </CardContent>
    </Card>
  );
}

export function ProductivityChart({ labels = [], values = [], title = 'ACTIVITY' }: { labels?: string[]; values?: number[]; title?: string }) {
  const max = Math.max(1, ...values);
  return (
    <Card className="border-slate-200 dark:border-slate-700/60 bg-white/80 dark:bg-[#101a2b]/80 backdrop-blur h-full min-h-0 flex flex-col">
      <CardHeader className="pb-2 pt-4 px-4">
        <CardTitle className="text-xs font-semibold tracking-wider text-slate-800 dark:text-slate-200 min-w-0">{title}</CardTitle>
      </CardHeader>
      <CardContent className="px-4 pb-4 flex-1 min-h-0">
        {labels.length === 0 ? (
          <div className="text-[11px] text-slate-500">No activity data available.</div>
        ) : (
          <div className="flex items-end gap-2 sm:gap-3 h-40 sm:h-44 xl:h-full min-h-[140px] overflow-x-auto pb-1">
            {labels.map((label, i) => {
              const v = values[i] || 0;
              return (
                <div key={`${label}-${i}`} className="flex-1 min-w-[34px] flex flex-col items-center gap-1 h-full justify-end">
                  <span className="text-[10px] font-mono text-cyan-700 dark:text-cyan-200 shrink-0">{v.toLocaleString()}</span>
                  <div className="w-full max-w-10 rounded-t bg-gradient-to-t from-cyan-700/40 to-cyan-400/80" style={{ height: `${Math.max(4, (v / max) * 100)}%` }} />
                  <span className="text-[10px] text-slate-500 shrink-0">{label}</span>
                </div>
              );
            })}
          </div>
        )}
      </CardContent>
    </Card>
  );
}
