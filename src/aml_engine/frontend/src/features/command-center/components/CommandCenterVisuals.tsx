import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';

function Donut({ a, b, labelA, labelB, colorA, colorB }: { a: number; b: number; labelA: string; labelB: string; colorA: string; colorB: string }) {
  const total = a + b;
  const p = (a / total) * 100;
  const r = 34;
  const c = 2 * Math.PI * r;
  return (
    <div className="flex items-center gap-3 min-w-0">
      <svg viewBox="0 0 80 80" className="w-16 h-16 sm:w-20 sm:h-20 -rotate-90 shrink-0">
        <circle cx="40" cy="40" r={r} fill="none" stroke={colorB} strokeWidth="10" />
        <circle cx="40" cy="40" r={r} fill="none" stroke={colorA} strokeWidth="10" strokeDasharray={`${(p/100)*c} ${c}`} strokeLinecap="butt" />
      </svg>
      <div className="text-[11px] space-y-1 min-w-0">
        <div className="flex items-center gap-2 min-w-0"><span className="w-2 h-2 rounded-full shrink-0" style={{ background: colorA }}></span><span className="text-slate-300 truncate">{labelA}</span><span className="font-mono text-slate-200 ml-auto">{a}%</span></div>
        <div className="flex items-center gap-2 min-w-0"><span className="w-2 h-2 rounded-full shrink-0" style={{ background: colorB }}></span><span className="text-slate-300 truncate">{labelB}</span><span className="font-mono text-slate-200 ml-auto">{b}%</span></div>
      </div>
    </div>
  );
}

export function CorridorShareDonuts() {
  return (
    <Card className="bg-[#101a2b]/80 border-slate-700/60 backdrop-blur h-full min-h-0 flex flex-col">
      <CardHeader className="pb-2 pt-4 px-4">
        <CardTitle className="text-xs font-semibold tracking-wider text-slate-200">CORRIDOR / RISK SHARE</CardTitle>
      </CardHeader>
      <CardContent className="px-4 pb-4 grid grid-cols-1 sm:grid-cols-2 gap-4 flex-1 content-start">
        <Donut a={51.2} b={48.8} labelA="Cross-Border" labelB="Domestic" colorA="#22d3ee" colorB="#334155" />
        <Donut a={65} b={35} labelA="High-Risk" labelB="Standard" colorA="#ef4444" colorB="#334155" />
      </CardContent>
    </Card>
  );
}

export function NetworkTreeCenterpiece() {
  const nodes = [
    { label: 'Placement', x: 20, y: 25 }, { label: 'Layering / Shells', x: 50, y: 12 },
    { label: 'Counterparty Network', x: 80, y: 25 }, { label: 'Cross-Border Flows', x: 20, y: 75 },
    { label: 'Sanctions / PEP', x: 50, y: 88 }, { label: 'Alert Triage', x: 80, y: 75 },
  ];
  return (
    <Card className="bg-[#0c1524]/90 border-cyan-900/40 backdrop-blur h-full overflow-hidden relative min-h-[260px] flex flex-col">
      <CardHeader className="pb-0 pt-4 px-4 relative z-10">
        <CardTitle className="text-xs font-semibold tracking-wider text-cyan-200">FINANCIAL CRIME NETWORK TOPOLOGY</CardTitle>
      </CardHeader>
      <CardContent className="p-0 flex-1 min-h-[220px] sm:min-h-[260px] relative">
        <div className="absolute inset-0" style={{ background: 'radial-gradient(ellipse at center, rgba(34,211,238,0.12), transparent 60%)' }} />
        <svg viewBox="0 0 100 100" className="absolute inset-0 w-full h-full" preserveAspectRatio="xMidYMid meet">
          <defs>
            <filter id="glow"><feGaussianBlur stdDeviation="1.5" result="coloredBlur"/><feMerge><feMergeNode in="coloredBlur"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
          </defs>
          {nodes.map((n) => (
            <line key={n.label} x1="50" y1="50" x2={n.x} y2={n.y} stroke="#22d3ee" strokeOpacity="0.35" strokeWidth="0.4" />
          ))}
          <circle cx="50" cy="50" r="8" fill="#07131f" stroke="#22d3ee" strokeWidth="0.8" filter="url(#glow)" />
          <text x="50" y="49" textAnchor="middle" fontSize="2.6" fill="#a5f3fc" fontWeight="700">SAR</text>
          <text x="50" y="53" textAnchor="middle" fontSize="2.2" fill="#67e8f9">FILING</text>
          {nodes.map((n) => (
            <g key={n.label} filter="url(#glow)">
              <circle cx={n.x} cy={n.y} r="4.5" fill="#081522" stroke="#22d3ee" strokeWidth="0.5" />
              <text x={n.x} y={n.y + 1} textAnchor="middle" fontSize="1.8" fill="#c7f9ff">{n.label.length > 12 ? n.label.slice(0, 12) + '…' : n.label}</text>
            </g>
          ))}
        </svg>
        <div className="absolute bottom-3 left-4 right-4 text-[10px] text-cyan-300/70 font-mono">Live topology · 16 entities · 6 typologies</div>
      </CardContent>
    </Card>
  );
}
