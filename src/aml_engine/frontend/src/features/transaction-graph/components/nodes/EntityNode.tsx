import { memo } from 'react';
import { Handle, Position, type NodeProps } from '@xyflow/react';
import { Building2, ShieldAlert } from 'lucide-react';
import type { AmlNodeData } from '../../lib/graph.types';

export const EntityNode = memo(function EntityNode({ data, selected }: NodeProps) {
  const d = data as unknown as AmlNodeData;
  const ring = selected ? 'ring-2 ring-cyan-300 shadow-[0_0_25px_rgba(0,229,255,0.6)]' : 'shadow-[0_0_18px_rgba(0,229,255,0.35)]';
  return (
    <div className={`relative w-44 rounded-xl border border-cyan-400/50 bg-[#0b1f33]/90 backdrop-blur px-3 py-2 text-white ${ring}`}>
      <Handle type="target" position={Position.Left} className="!bg-cyan-400 !w-2 !h-2" />
      <Handle type="source" position={Position.Right} className="!bg-cyan-400 !w-2 !h-2" />
      <div className="flex items-center gap-2">
        <div className="h-8 w-8 rounded-lg bg-cyan-500/20 border border-cyan-400/40 flex items-center justify-center">
          <Building2 size={16} className="text-cyan-300" />
        </div>
        <div className="min-w-0">
          <div className="text-[10px] uppercase tracking-wider text-cyan-300/80">Entity</div>
          <div className="text-xs font-semibold truncate">{d.label}</div>
        </div>
      </div>
      <div className="mt-2 flex items-center justify-between text-[10px]">
        <span className="text-slate-400">{d.jurisdiction}</span>
        <span className={`px-1.5 py-0.5 rounded font-mono ${d.riskScore >= 80 ? 'bg-red-500/20 text-red-300' : d.riskScore >= 60 ? 'bg-amber-500/20 text-amber-300' : 'bg-emerald-500/20 text-emerald-300'}`}>{d.riskScore}</span>
      </div>
      {d.indicators.includes('SAN') && <ShieldAlert size={12} className="absolute -top-1.5 -right-1.5 text-red-400" />}
    </div>
  );
});

