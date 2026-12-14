import { memo } from 'react';
import { Handle, Position, type NodeProps } from '@xyflow/react';
import { Globe, UserX } from 'lucide-react';
import type { AmlNodeData } from '../../lib/graph.types';

export const HighRiskCountryNode = memo(function HighRiskCountryNode({ data, selected }: NodeProps) {
  const d = data as unknown as AmlNodeData;
  const ring = selected ? 'ring-2 ring-amber-300' : '';
  return (
    <div className={`w-40 rounded-lg border border-amber-500/50 bg-[#2a1f0a]/90 backdrop-blur px-3 py-2 text-white ${ring}`}>
      <Handle type="target" position={Position.Left} className="!bg-amber-400 !w-2 !h-2" />
      <Handle type="source" position={Position.Right} className="!bg-amber-400 !w-2 !h-2" />
      <div className="flex items-center gap-2">
        <Globe size={14} className="text-amber-300" />
        <div className="min-w-0">
          <div className="text-[9px] uppercase tracking-wider text-amber-300/80">High-Risk</div>
          <div className="text-[11px] font-semibold truncate">{d.label}</div>
        </div>
      </div>
      <div className="mt-1 text-[10px] text-amber-200/80 font-mono">Risk {d.riskScore}</div>
    </div>
  );
});

export const PepNode = memo(function PepNode({ data, selected }: NodeProps) {
  const d = data as unknown as AmlNodeData;
  const ring = selected ? 'ring-2 ring-yellow-300' : '';
  return (
    <div className={`w-40 rounded-lg border border-yellow-500/50 bg-[#25210a]/90 backdrop-blur px-3 py-2 text-white ${ring}`}>
      <Handle type="target" position={Position.Left} className="!bg-yellow-400 !w-2 !h-2" />
      <Handle type="source" position={Position.Right} className="!bg-yellow-400 !w-2 !h-2" />
      <div className="flex items-center gap-2">
        <UserX size={14} className="text-yellow-300" />
        <div className="min-w-0">
          <div className="text-[9px] uppercase tracking-wider text-yellow-300/80">PEP</div>
          <div className="text-[11px] font-semibold truncate">{d.label}</div>
        </div>
      </div>
      <div className="mt-1 flex items-center justify-between text-[10px]">
        <span className="text-slate-400">{d.jurisdiction}</span>
        <span className="font-mono text-yellow-300">{d.riskScore}</span>
      </div>
    </div>
  );
});

