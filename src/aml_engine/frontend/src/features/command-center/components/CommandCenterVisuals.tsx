import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';

export interface ShareDonut {
  a: number | null;
  b: number | null;
  labelA: string;
  labelB: string;
  colorA: string;
  colorB: string;
}

function Donut({ a, b, labelA, labelB, colorA, colorB }: ShareDonut) {
  const total = (a ?? 0) + (b ?? 0);
  const p = total > 0 && a !== null ? (a / total) * 100 : null;
  const r = 34;
  const c = 2 * Math.PI * r;
  return (
    <div className="flex items-center gap-3 min-w-0">
      <svg viewBox="0 0 80 80" className="w-16 h-16 sm:w-20 sm:h-20 -rotate-90 shrink-0">
        <circle cx="40" cy="40" r={r} fill="none" stroke={colorB} strokeWidth="10" />
        <circle cx="40" cy="40" r={r} fill="none" stroke={colorA} strokeWidth="10" strokeDasharray={`${((p ?? 0) / 100) * c} ${c}`} strokeLinecap="butt" />
      </svg>
      <div className="text-[11px] space-y-1 min-w-0">
        <div className="flex items-center gap-2 min-w-0"><span className="w-2 h-2 rounded-full shrink-0" style={{ background: colorA }}></span><span className="text-slate-700 dark:text-slate-300 truncate">{labelA}</span><span className="font-mono text-slate-800 dark:text-slate-200 ml-auto">{a === null ? '—' : `${Math.round(a)}%`}</span></div>
        <div className="flex items-center gap-2 min-w-0"><span className="w-2 h-2 rounded-full shrink-0" style={{ background: colorB }}></span><span className="text-slate-700 dark:text-slate-300 truncate">{labelB}</span><span className="font-mono text-slate-800 dark:text-slate-200 ml-auto">{b === null ? '—' : `${Math.round(b)}%`}</span></div>
      </div>
    </div>
  );
}

export function CorridorShareDonuts({ donuts = [], title = 'CHANNEL / RISK SHARE' }: { donuts?: ShareDonut[]; title?: string }) {
  return (
    <Card className="border-slate-200 dark:border-slate-700/60 bg-white/80 dark:bg-[#101a2b]/80 backdrop-blur h-full min-h-0 flex flex-col">
      <CardHeader className="pb-2 pt-4 px-4">
        <CardTitle className="text-xs font-semibold tracking-wider text-slate-800 dark:text-slate-200">{title}</CardTitle>
      </CardHeader>
      <CardContent className="px-4 pb-4 grid grid-cols-1 sm:grid-cols-2 gap-4 flex-1 content-start">
        {donuts.length === 0 && <div className="text-[11px] text-slate-500">No share data available.</div>}
        {donuts.map((d) => <Donut key={`${d.labelA}/${d.labelB}`} {...d} />)}
      </CardContent>
    </Card>
  );
}

export interface FocusItem { label: string; value: string | number }

/** Real operational-focus list (counts supplied by the page); replaces the decorative topology diagram. */
export function NetworkTreeCenterpiece({ title = 'OPERATIONAL FOCUS', items = [] }: { title?: string; items?: FocusItem[] }) {
  return (
    <Card className="border-slate-200 dark:border-slate-700/60 bg-white/80 dark:bg-[#0c1524]/90 backdrop-blur h-full min-h-[200px] flex flex-col">
      <CardHeader className="pb-2 pt-4 px-4">
        <CardTitle className="text-xs font-semibold tracking-wider text-slate-800 dark:text-cyan-200">{title}</CardTitle>
      </CardHeader>
      <CardContent className="px-4 pb-4 flex-1">
        {items.length === 0 ? (
          <div className="text-[11px] text-slate-500">No focus data available.</div>
        ) : (
          <div className="space-y-2">
            {items.map((it) => (
              <div key={it.label} className="flex items-center justify-between gap-3 rounded-md border border-slate-200 dark:border-slate-700/70 bg-slate-50 dark:bg-slate-900/40 px-3 py-2">
                <span className="text-[11px] text-slate-700 dark:text-slate-300 truncate">{it.label}</span>
                <span className="font-mono text-[12px] font-semibold text-cyan-700 dark:text-cyan-200 shrink-0">{it.value}</span>
              </div>
            ))}
          </div>
        )}
      </CardContent>
    </Card>
  );
}
