path = r"src/pages/CommandCenterPage.tsx"
content = r"""import { useMemo, useState } from 'react';
import { Bell, ChevronDown, Search, Shield, Radar } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Badge } from '@/components/ui/badge';
import { TransactionFlow } from '@/features/transaction-graph/components/TransactionFlow';
import { RelationshipTable } from '@/features/relationship-table/components/RelationshipTable';
import { EntityRiskSidebar } from '@/features/entity-risk/components/EntityRiskSidebar';
import { AmlCopilotPanel } from '@/features/ai-investigation/components/AmlCopilotPanel';
import { ExecutiveKpiStrip, TypologyFunnel, ProductivityChart } from '@/features/command-center/components/CommandCenterWidgets';
import { CorridorShareDonuts, NetworkTreeCenterpiece } from '@/features/command-center/components/CommandCenterVisuals';
import { mockNodes } from '@/features/transaction-graph/lib/mock-graph';

const nav = ['Alert Triage', 'Entity 360', 'Transaction Graph', 'Typologies', 'SAR/STR Reporting', 'Model Performance'];

export default function CommandCenterPage() {
  const [activeNav, setActiveNav] = useState('Entity 360');
  const [selectedNodeId, setSelectedNodeId] = useState<string | null>('n-center');
  const selected = useMemo(() => mockNodes.find((n) => n.id === (selectedNodeId || 'n-center')) ?? mockNodes[0], [selectedNodeId]);

  return (
    <div className="h-screen w-screen overflow-hidden bg-[#0a0f1c] text-slate-100 flex flex-col">
      <header className="h-14 shrink-0 border-b border-slate-800/80 bg-[#0b1220]/95 backdrop-blur flex items-center px-4 gap-4">
        <div className="flex items-center gap-2 mr-4">
          <div className="h-8 w-8 rounded bg-cyan-500/15 border border-cyan-400/40 flex items-center justify-center shadow-[0_0_18px_rgba(34,211,238,0.25)]">
            <Shield size={16} className="text-cyan-300" />
          </div>
          <div>
            <div className="text-sm font-bold tracking-[0.18em] text-cyan-200">AML-INTEL</div>
            <div className="text-[9px] tracking-[0.2em] text-slate-400 -mt-0.5">COMMAND CENTER</div>
          </div>
        </div>

        <nav className="flex items-center gap-1">
          {nav.map((item) => (
            <button key={item} onClick={() => setActiveNav(item)}
              className={`px-3 py-1.5 text-[11px] rounded-md transition-colors ${activeNav === item ? 'bg-cyan-500/10 text-cyan-200 border border-cyan-500/30' : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/60'}`}>
              {item}
            </button>
          ))}
        </nav>

        <div className="ml-auto flex items-center gap-2">
          <div className="relative">
            <Search size={14} className="absolute left-2.5 top-2 text-slate-500" />
            <Input placeholder="Search entity, account, alert..." className="w-72 h-8 pl-8 bg-[#0a1220] border-slate-700 text-xs" />
          </div>
          <Button variant="outline" className="h-8 text-[11px] border-slate-700 bg-transparent text-slate-200 hover:bg-slate-800">Last 30 days <ChevronDown size={13} className="ml-1" /></Button>
          <Button className="h-8 text-[11px] bg-cyan-500 text-[#041018] hover:bg-cyan-400 font-semibold"><Radar size={13} className="mr-1.5" />Run Risk Scan</Button>
          <button className="relative h-8 w-8 rounded-md border border-slate-700 bg-[#0a1220] flex items-center justify-center text-slate-300 hover:text-white">
            <Bell size={14} />
            <span className="absolute -top-1 -right-1 h-4 min-w-4 px-1 rounded-full bg-red-500 text-[9px] leading-4 text-white text-center">7</span>
          </button>
          <div className="h-8 w-8 rounded-full bg-gradient-to-br from-cyan-500 to-blue-600 flex items-center justify-center text-[10px] font-bold">AR</div>
        </div>
      </header>

      <div className="px-3 pt-3">
        <ExecutiveKpiStrip />
      </div>

      <div className="flex-1 min-h-0 p-3 grid grid-cols-12 gap-3">
        <div className="col-span-3 min-h-0 flex flex-col gap-3">
          <div className="flex-[1.1] min-h-0">
            <EntityRiskSidebar selectedLabel={String(selected.data.label)} />
          </div>
          <div className="flex-1 min-h-0">
            <TypologyFunnel />
          </div>
        </div>

        <div className="col-span-6 min-h-0 flex flex-col gap-3">
          <div className="flex-[1.2] min-h-0 rounded-xl border border-slate-700/60 bg-[#0b1220]/60 overflow-hidden relative">
            <div className="absolute top-3 left-3 z-10 flex items-center gap-2">
              <Badge className="bg-cyan-500/15 text-cyan-200 border border-cyan-500/30">Transaction Graph</Badge>
              <span className="text-[10px] text-slate-400">Entity-to-entity / account fund flows</span>
            </div>
            <TransactionFlow selectedNodeId={selectedNodeId} onSelectNode={setSelectedNodeId} />
          </div>
          <div className="flex-1 min-h-0">
            <RelationshipTable selectedNodeId={selectedNodeId} onSelectNode={setSelectedNodeId} />
          </div>
        </div>

        <div className="col-span-3 min-h-0 flex flex-col gap-3">
          <div className="flex-[1.2] min-h-0">
            <AmlCopilotPanel selectedNodeId={selectedNodeId} />
          </div>
          <div className="flex-1 min-h-0">
            <CorridorShareDonuts />
          </div>
        </div>
      </div>

      <div className="px-3 pb-3 grid grid-cols-12 gap-3 h-[240px] shrink-0">
        <div className="col-span-5 min-h-0"><ProductivityChart /></div>
        <div className="col-span-4 min-h-0"><NetworkTreeCenterpiece /></div>
        <div className="col-span-3 min-h-0 rounded-xl border border-slate-700/60 bg-[#101a2b]/80 p-4">
          <div className="text-xs font-semibold tracking-wider text-slate-200 mb-3">COST / EFFICIENCY</div>
          {[
            { label: 'False Positive Rate', value: 42, color: 'bg-amber-500', suffix: '%' },
            { label: 'Cost per Alert', value: 68, color: 'bg-cyan-500', suffix: '$68' },
            { label: 'Time-to-SAR (days)', value: 55, color: 'bg-red-500', suffix: '5.5d' },
          ].map((r) => (
            <div key={r.label} className="mb-3">
              <div className="flex justify-between text-[11px] mb-1"><span className="text-slate-300">{r.label}</span><span className="font-mono text-slate-400">{r.suffix}</span></div>
              <div className="h-2 rounded bg-slate-800 overflow-hidden"><div className={`h-full ${r.color}`} style={{ width: `${r.value}%` }} /></div>
            </div>
          ))}
          <div className="mt-4 flex items-center gap-2 text-[10px] text-emerald-300"><span className="inline-block w-1.5 h-1.5 rounded-full bg-emerald-400"></span>Model drift within threshold</div>
        </div>
      </div>
    </div>
  );
}
"""
open(path, 'w', encoding='utf-8').write(content)
print('ok')
