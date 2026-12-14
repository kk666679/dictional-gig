import { memo } from 'react';
import { Handle, Position, type NodeProps } from '@xyflow/react';
import { Network } from 'lucide-react';
import type { AmlNodeData } from '../../lib/graph.types';

export const ShellCompanyNode = memo(function ShellCompanyNode({ data, selected }: NodeProps) {
  const d = data as unknown as AmlNodeData;
  const ring = selected ? 'ring-2 ring-red-300 shadow-[0_0_20px_rgba(239,68,68,0.5)]' : 'shadow-[0_0_14px_rgba(239,68,68,0.25)]';
  return (
    <div className={`w-40 rounded-lg border border-red-500/50 bg-[#2a1218]/90 backdrop-blur px-3 py-2 text-white ${ring}`}>
      <Handle type="target" position={Position.Left} className="!bg-red-400 !w-2 !h-2" />
      <Handle type="source" position={Position.Right} className="!bg-red-400 !w-2 !h-2" />
      <div className="flex items-center gap-2">
        <Network size={14} className="text-red-300" />
        <div className="min-w-0">
          <div className="text-[9px] uppercase tracking-wider text-red-300/80">Shell Co.</div>
          <div className="text-[11px] font-semibold truncate">{d.label}</div>
        </div>
      </div>
      <div className="mt-1 flex items-center justify-between text-[10px]">
        <span className="text-slate-400">{d.jurisdiction}</span>
        <span className="font-mono text-red-300">{d.riskScore}</span>
      </div>
    </div>
  );
});

