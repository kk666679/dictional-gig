import { Handle, Position, type NodeProps } from '@xyflow/react';
import { ShieldAlert, Zap } from 'lucide-react';
import { useDroppable } from '@dnd-kit/core';
import { memo } from 'react';

const AlertNode = ({ id, data, selected }: NodeProps<any>) => {
  const { setNodeRef, isOver } = useDroppable({ id: `evidence-drop:node:${id}` });
  const isCritical = data.severity === 'Critical';

  return (
    <div ref={setNodeRef} className="relative flex flex-col items-center group">
      <Handle type="target" position={Position.Top} className="!bg-transparent !border-0" />
      
      <div className={`
        relative w-16 h-16 rounded-full bg-red-950/30 backdrop-blur-md flex items-center justify-center
        border-2 ${isCritical ? 'border-red-500 shadow-[0_0_30px_rgba(239,68,68,0.6)]' : 'border-amber-500 shadow-[0_0_20px_rgba(245,158,11,0.4)]'}
        ${selected ? 'ring-2 ring-red-300 ring-offset-2 ring-offset-[#050A15]' : ''}
        ${isOver ? 'ring-2 ring-amber-400' : ''}
        transition-all duration-300 group-hover:scale-110
      `}>
        {/* Animated Pulse Ring */}
        {isCritical && (
          <div className="absolute inset-0 rounded-full border border-red-500/50 animate-ping opacity-75"></div>
        )}

        <ShieldAlert size={22} className={`${isCritical ? 'text-red-400' : 'text-amber-400'} drop-shadow-[0_0_8px_currentColor]`} />
        {isCritical && <Zap size={12} className="absolute top-1 right-1 text-red-400 animate-pulse drop-shadow-[0_0_5px_red]" />}
      </div>

      <div className={`mt-3 bg-[#0A1428]/80 backdrop-blur-sm border ${isCritical ? 'border-red-500/40' : 'border-amber-500/40'} px-2 py-1 rounded-md text-center shadow-lg w-24`}>
        <p className="text-[8px] text-cyan-200/50 uppercase tracking-widest mb-0.5">Alert</p>
        <p className={`text-[9px] font-bold truncate tracking-wider ${isCritical ? 'text-red-300 drop-shadow-[0_0_3px_red]' : 'text-amber-300 drop-shadow-[0_0_3px_amber]'}`}>
          {data.ruleId || data.label}
        </p>
      </div>

      <Handle type="source" position={Position.Bottom} className="!bg-transparent !border-0" />
    </div>
  );
};

export default memo(AlertNode);
