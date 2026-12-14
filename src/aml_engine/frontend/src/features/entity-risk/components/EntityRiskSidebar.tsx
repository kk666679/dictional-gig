import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Progress } from '@/components/ui/progress';
import { Users, FileText, MapPin, Flag, Link2, Network, Newspaper } from 'lucide-react';

const nav = [
  { label: 'Risk Summary', count: null, icon: Flag, active: true },
  { label: 'KYC / CDD Profile', count: null, icon: FileText },
  { label: 'UBO / Beneficial Owners', count: 25, icon: Users },
  { label: 'Identifiers', count: 18, icon: FileText },
  { label: 'High-Risk Locations', count: 7, icon: MapPin },
  { label: 'Red Flags / Indicators', count: 11, icon: Flag },
  { label: 'Associations / Counterparties', count: 46, icon: Link2 },
  { label: 'Indirect Ownership', count: 7, icon: Network },
  { label: 'Adverse Media / News', count: 29, icon: Newspaper },
];

export function EntityRiskSidebar({ selectedLabel }: { selectedLabel: string }) {
  const score = 100;
  return (
    <Card className="bg-[#101a2b]/80 border-slate-700/60 backdrop-blur h-full">
      <CardHeader className="pb-3 pt-4 px-4">
        <div className="flex items-center justify-between">
          <CardTitle className="text-xs font-semibold tracking-wider text-slate-200">ENTITY 360</CardTitle>
          <Badge className="bg-red-500/20 text-red-300 border border-red-500/40">HIGH RISK</Badge>
        </div>
      </CardHeader>
      <CardContent className="px-4 pb-4 space-y-4">
        <div className="flex items-start sm:items-center gap-4">
          <div className="relative w-20 h-20 sm:w-24 sm:h-24 shrink-0">
            <svg viewBox="0 0 100 100" className="w-full h-full -rotate-90">
              <circle cx="50" cy="50" r="42" fill="none" stroke="#1f2b3d" strokeWidth="10" />
              <circle cx="50" cy="50" r="42" fill="none" stroke="#ef4444" strokeWidth="10" strokeDasharray={`${(score/100) * 264} 264`} strokeLinecap="round" style={{ filter: 'drop-shadow(0 0 6px rgba(239,68,68,0.7))' }} />
            </svg>
            <div className="absolute inset-0 flex flex-col items-center justify-center">
              <span className="text-xl sm:text-2xl font-bold font-mono text-red-300">{score}</span>
              <span className="text-[9px] text-slate-400 uppercase">Risk</span>
            </div>
          </div>
          <div className="min-w-0">
            <div className="text-sm font-semibold text-white leading-tight break-words">{selectedLabel || 'AL RASHID HOLDING LLC'}</div>
            <div className="text-[10px] text-slate-400 mt-1 font-mono break-all">REG: AE-LLC-884219</div>
            <div className="mt-2 flex gap-1 flex-wrap">
              <Badge variant="outline" className="text-[9px] border-red-500/40 text-red-300">SAN</Badge>
              <Badge variant="outline" className="text-[9px] border-yellow-500/40 text-yellow-200">PEP</Badge>
              <Badge variant="outline" className="text-[9px] border-orange-500/40 text-orange-300">JUR</Badge>
            </div>
          </div>
        </div>

        <div className="space-y-1.5">
          <div className="flex justify-between text-[10px] text-slate-400"><span>Composite Risk</span><span className="text-red-300 font-mono">100 / 100</span></div>
          <Progress value={100} className="h-1.5 bg-slate-800 [&>div]:bg-red-500" />
          <div className="flex justify-between text-[10px] text-slate-500"><span>Jurisdiction Exposure</span><span>High</span></div>
          <Progress value={92} className="h-1.5 bg-slate-800 [&>div]:bg-amber-500" />
        </div>

        <div className="border-t border-slate-700/60 pt-3 space-y-1">
          {nav.map((item) => (
            <div key={item.label} className={`flex items-center justify-between gap-3 px-2 py-1.5 rounded text-[11px] ${item.active ? 'bg-cyan-500/10 text-cyan-200 border border-cyan-500/20' : 'text-slate-300 hover:bg-slate-800/60'}`}>
              <span className="flex items-center gap-2 min-w-0"><item.icon size={13} className={`${item.active ? 'text-cyan-300' : 'text-slate-500'} shrink-0`} /><span className="truncate">{item.label}</span></span>
              {item.count !== null && <span className="text-[10px] font-mono text-slate-400 shrink-0">{item.count}</span>}
            </div>
          ))}
        </div>
      </CardContent>
    </Card>
  );
}

