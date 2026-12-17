import { Handle, Position, type NodeProps } from '@xyflow/react';
import { ArrowRightLeft, AlertTriangle } from 'lucide-react';
import { useDroppable } from '@dnd-kit/core';
import { memo } from 'react';

const TransactionNode = ({ id, data, selected }: NodeProps<any>) => {
  const { setNodeRef, isOver } = useDroppable({ id: `evidence-drop:node:${id}` });
  const isSuspicious = data.isHighRisk;
  const amount = data.amount || 0;
  const currency = data.currency || 'USD';

  return (
    <div ref={setNodeRef} className="relative flex flex-col items-center group">
      <Handle type="target" position={Position.Left} className="!bg-transparent !border-0" />
      
      {isSuspicious && (
        <div className="absolute -top-2 left-1/2 -translate-x-1/2 bg-amber-500 rounded-full p-0.5 z-10 border border-[#050A15] shadow-[0_0_10px_amber]">
          <AlertTriangle size={10} className="text-black" />
        </div>
      )}

      <div className={`
        w-36 h-12 rounded-lg bg-[#0A1428]/60 backdrop-blur-md flex items-center px-3 gap-3
        border ${isSuspicious ? 'border-amber-500/60 shadow-[0_0_20px_rgba(245,158,11,0.3)]' : 'border-cyan-500/40 shadow-[0_0_20px_rgba(6,182,212,0.2)]'}
        ${selected ? 'ring-2 ring-cyan-300 ring-offset-2 ring-offset-[#050A15]' : ''}
        ${isOver ? 'ring-2 ring-amber-400' : ''}
        transition-all duration-300 group-hover:scale-105
      `}>
        <div className={`p-1.5 rounded-full ${isSuspicious ? 'bg-amber-900/40' : 'bg-cyan-900/40'}`}>
          <ArrowRightLeft size={14} className={isSuspicious ? 'text-amber-400' : 'text-cyan-400'} />
        </div>
        <div className="flex flex-col">
          <span className="text-[11px] text-white font-mono font-bold tracking-wider drop-shadow-[0_0_4px_white]">
            {currency} {amount.toLocaleString()}
          </span>
          <span className="text-[8px] text-cyan-300/70 uppercase tracking-widest">{data.channel || 'Wire'}</span>
        </div>
      </div>

      <div className="mt-1 bg-[#0A1428]/80 border border-cyan-500/20 px-2 py-0.5 rounded text-[8px] text-cyan-200 font-mono tracking-widest shadow-md">
        {data.label}
      </div>

      <Handle type="source" position={Position.Right} className="!bg-transparent !border-0" />
    </div>
  );
};

export default memo(TransactionNode);
