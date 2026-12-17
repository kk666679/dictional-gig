import { Handle, Position, type NodeProps } from '@xyflow/react';
import { CreditCard, AlertCircle } from 'lucide-react';
import { useDroppable } from '@dnd-kit/core';
import { memo } from 'react';

const AccountNode = ({ id, data, selected }: NodeProps<any>) => {
  const { setNodeRef, isOver } = useDroppable({ id: `evidence-drop:node:${id}` });
  const isHighRisk = data.isHighRisk;
  const isFrozen = data.isFrozen;

  return (
    <div ref={setNodeRef} className="relative flex flex-col items-center group">
      <Handle type="target" position={Position.Top} className="!bg-transparent !border-0" />
      
      {isHighRisk && (
        <div className="absolute -top-2 -right-2 bg-red-500 rounded-full p-0.5 z-10 border border-[#050A15] animate-pulse shadow-[0_0_10px_red]">
          <AlertCircle size={10} className="text-white" />
        </div>
      )}

      {/* Hexagon Shape */}
      <div className={`
        w-20 h-20 relative flex items-center justify-center
        bg-emerald-900/20 backdrop-blur-md
        ${selected ? 'ring-2 ring-emerald-300 ring-offset-2 ring-offset-[#050A15]' : ''}
        ${isOver ? 'ring-2 ring-amber-400' : ''}
        transition-all duration-300 group-hover:scale-105
      `}>
        <div className={`
          absolute inset-0 border-2 ${isHighRisk ? 'border-red-500/60 shadow-[0_0_20px_rgba(239,68,68,0.4)]' : 'border-emerald-400/60 shadow-[0_0_20px_rgba(16,185,129,0.4)]'}
          [clip-path:polygon(50%_0%,100%_25%,100%_75%,50%_100%,0%_75%,0%_25%)]
        `}></div>
        
        <div className="flex flex-col items-center z-10">
          <CreditCard size={18} className={`mb-1 ${isHighRisk ? 'text-red-400' : 'text-emerald-300'} drop-shadow-[0_0_8px_currentColor]`} />
          <span className="text-[9px] text-white font-mono leading-none drop-shadow-[0_0_3px_white]">****{data.accountId?.slice(-4) || '0000'}</span>
          {isFrozen && <span className="text-[7px] text-red-400 font-bold uppercase tracking-widest mt-0.5 animate-pulse">Frozen</span>}
        </div>
      </div>

      <div className="mt-2 bg-[#0A1428]/80 backdrop-blur-sm border border-emerald-500/30 px-2 py-0.5 rounded shadow-[0_0_10px_rgba(16,185,129,0.2)]">
        <span className="text-[9px] uppercase tracking-widest text-emerald-100">{data.label}</span>
      </div>

      <Handle type="source" position={Position.Bottom} className="!bg-transparent !border-0" />
    </div>
  );
};

export default memo(AccountNode);
