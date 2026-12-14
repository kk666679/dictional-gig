import { memo } from 'react';
import { Handle, Position, type NodeProps } from '@xyflow/react';
import { CreditCard } from 'lucide-react';
import type { AmlNodeData } from '../../lib/graph.types';

export const AccountNode = memo(function AccountNode({ data, selected }: NodeProps) {
  const d = data as unknown as AmlNodeData;
  const ring = selected ? 'ring-2 ring-cyan-300 shadow-[0_0_20px_rgba(0,229,255,0.5)]' : '';
  return (
    <div className={`w-40 rounded-lg border border-slate-500/50 bg-[#111b2d]/90 backdrop-blur px-3 py-2 text-white ${ring}`}>
      <Handle type="target" position={Position.Left} className="!bg-slate-300 !w-2 !h-2" />
      <Handle type="source" position={Position.Right} className="!bg-slate-300 !w-2 !h-2" />
      <div className="flex items-center gap-2">
        <CreditCard size={14} className="text-slate-300" />
        <div className="min-w-0">
          <div className="text-[9px] uppercase tracking-wider text-slate-400">Account</div>
          <div className="text-[11px] font-mono truncate">{d.label}</div>
        </div>
      </div>
      <div className="mt-1 flex items-center justify-between text-[10px]">
        <span className="text-slate-500">{d.jurisdiction}</span>
        <span className={`font-mono ${d.riskScore >= 70 ? 'text-amber-300' : 'text-emerald-300'}`}>{d.riskScore}</span>
      </div>
    </div>
  );
});

