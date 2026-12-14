import { useState } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Tabs, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Activity, AlertTriangle, DollarSign, ShieldAlert, TrendingDown } from 'lucide-react';

function GaugeRing({ value, label, sub, color }: { value: number; label: string; sub: string; color: string }) {
  const r = 44;
  const c = 2 * Math.PI * r;
  const pct = Math.max(0, Math.min(100, value));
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
          <span className="text-xl sm:text-2xl font-bold font-mono text-white">{value}%</span>
        </div>
      </div>
      <div className="min-w-0">
        <div className="text-xs text-slate-400 uppercase tracking-wider leading-tight">{label}</div>
        <div className="text-sm text-slate-200 mt-1 leading-snug">{sub}</div>
      </div>
    </div>
  );
}

export function ExecutiveKpiStrip() {
  return (
    <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-12">
      <Card className="sm:col-span-1 xl:col-span-3 bg-[#101a2b]/80 border-slate-700/60 backdrop-blur">
        <CardContent className="p-4">
          <GaugeRing value={85} label="SAR Conversion Rate" sub="Target 90% · Q4 2026" color="#22d3ee" />
        </CardContent>
      </Card>
      <Card className="sm:col-span-1 xl:col-span-3 bg-[#101a2b]/80 border-slate-700/60 backdrop-blur">
        <CardContent className="p-4">
          <GaugeRing value={33} label="High-Risk Exposure" sub="Model precision 67% · monitored" color="#f59e0b" />
        </CardContent>
      </Card>
      <Card className="sm:col-span-2 xl:col-span-6 bg-[#101a2b]/80 border-slate-700/60 backdrop-blur">
        <CardContent className="p-4 grid grid-cols-2 gap-4 h-full md:grid-cols-4">
          {[
            { label: 'Transactions Monitored', value: '$2.4B', icon: DollarSign, tone: 'text-cyan-300' },
            { label: 'Open Alerts', value: '1,284', icon: AlertTriangle, tone: 'text-amber-300' },
            { label: 'Confirmed SARs', value: '312', icon: ShieldAlert, tone: 'text-red-300' },
            { label: 'False Positive Reduction', value: '‑18%', icon: TrendingDown, tone: 'text-emerald-300' },
          ].map((k) => (
            <div key={k.label} className="flex flex-col justify-center min-w-0">
              <div className="flex items-center gap-2 text-slate-400 text-[11px] uppercase tracking-wide">
                <k.icon size={13} className={`${k.tone} shrink-0`} /><span className="min-w-0 leading-tight">{k.label}</span>
              </div>
              <div className={`mt-2 text-2xl font-bold font-mono ${k.tone}`}>{k.value}</div>
              <div className="mt-2 h-1 rounded bg-slate-800 overflow-hidden"><div className="h-full bg-cyan-500/60" style={{ width: k.value.includes('%') ? '82%' : '65%' }} /></div>
            </div>
          ))}
        </CardContent>
      </Card>
    </div>
  );
}

export function TypologyFunnel() {
  const rows = [
    { name: 'Shell Company Layering', pct: 50, color: 'bg-red-500' },
    { name: 'Trade-Based ML', pct: 40, color: 'bg-amber-500' },
    { name: 'Structuring / Smurfing', pct: 10, color: 'bg-cyan-500' },
    { name: 'Crypto / Travel Rule', pct: 7, color: 'bg-violet-500' },
    { name: 'Round-Tripping', pct: 5, color: 'bg-orange-500' },
  ];
  return (
    <Card className="bg-[#101a2b]/80 border-slate-700/60 backdrop-blur h-full min-h-0 flex flex-col">
      <CardHeader className="pb-2 pt-4 px-4">
        <CardTitle className="text-xs font-semibold tracking-wider text-slate-200 flex items-center gap-2 min-w-0">
          <Activity size={14} className="text-cyan-300 shrink-0"/>
          <span className="truncate">TYPOLOGY DETECTION MIX</span>
        </CardTitle>
      </CardHeader>
      <CardContent className="px-4 pb-4 space-y-2 flex-1">
        {rows.map((r) => (
          <div key={r.name}>
            <div className="flex justify-between text-[11px] mb-1 gap-3"><span className="text-slate-300 min-w-0 truncate">{r.name}</span><span className="font-mono text-slate-400 shrink-0">{r.pct}%</span></div>
            <div className="h-2 rounded bg-slate-800 overflow-hidden"><div className={`h-full ${r.color}`} style={{ width: `${r.pct}%` }} /></div>
          </div>
        ))}
      </CardContent>
    </Card>
  );
}

export function ProductivityChart() {
  const [tab, setTab] = useState('disposition');
  const data = [
    { year: '2019', v: 88 }, { year: '2020', v: 86 }, { year: '2021', v: 92 }, { year: '2022', v: 91 }, { year: '2023', v: 96 }, { year: '2024', v: 94 }, { year: '2025', v: 97 },
  ];
  const max = Math.max(...data.map(d => d.v));
  return (
    <Card className="bg-[#101a2b]/80 border-slate-700/60 backdrop-blur h-full min-h-0 flex flex-col">
      <CardHeader className="pb-2 pt-4 px-4 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <CardTitle className="text-xs font-semibold tracking-wider text-slate-200 min-w-0">INVESTIGATION PRODUCTIVITY</CardTitle>
        <Tabs value={tab} onValueChange={setTab} className="w-full sm:w-auto">
          <TabsList className="h-8 bg-slate-900/80 w-full sm:w-auto">
            <TabsTrigger value="disposition" className="text-[10px] h-6 px-2 flex-1 sm:flex-none">Disposition</TabsTrigger>
            <TabsTrigger value="precision" className="text-[10px] h-6 px-2 flex-1 sm:flex-none">Precision</TabsTrigger>
            <TabsTrigger value="coverage" className="text-[10px] h-6 px-2 flex-1 sm:flex-none">Coverage</TabsTrigger>
          </TabsList>
        </Tabs>
      </CardHeader>
      <CardContent className="px-4 pb-4 flex-1 min-h-0">
        <div className="flex items-end gap-2 sm:gap-3 h-40 sm:h-44 xl:h-full min-h-[140px] overflow-x-auto pb-1">
          {data.map((d) => (
            <div key={d.year} className="flex-1 min-w-[34px] flex flex-col items-center gap-1 h-full justify-end">
              <span className="text-[10px] font-mono text-cyan-200 shrink-0">{d.v}%</span>
              <div className="w-full max-w-10 rounded-t bg-gradient-to-t from-cyan-700/40 to-cyan-400/80" style={{ height: `${Math.max(8, (d.v / max) * 100)}%` }} />
              <span className="text-[10px] text-slate-500 shrink-0">{d.year}</span>
            </div>
          ))}
        </div>
      </CardContent>
    </Card>
  );
}




