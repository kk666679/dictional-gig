import { Handle, Position, type NodeProps } from '@xyflow/react';
import { useDroppable } from '@dnd-kit/core';
import { User, Building, ShieldAlert } from 'lucide-react';
import { memo } from 'react';

const EntityNode = ({ id, data, selected }: NodeProps<any>) => {
  const { setNodeRef, isOver } = useDroppable({ id: `evidence-drop:node:${id}` });
  const isHighRisk = data.isHighRisk;
  
  const getIcon = () => {
    if (data.kind === 'customer') return <User size={18} />;
    if (data.kind === 'alert') return <ShieldAlert size={18} />;
    return <Building size={18} />;
  };

  return (
    <div ref={setNodeRef} className={`relative flex flex-col items-center justify-center group transition-all duration-300 ${isOver ? 'scale-110' : ''}`}>
      <Handle type="target" position={Position.Top} className="!bg-transparent !border-0" />
      
      {/* Holographic Glow Container */}
      <div className={`
        w-24 h-24 rounded-[40%] flex flex-col items-center justify-center
        bg-cyan-900/20 backdrop-blur-md
        border ${isHighRisk ? 'border-red-500/60 shadow-[0_0_30px_rgba(239,68,68,0.4)]' : 'border-cyan-400/60 shadow-[0_0_30px_rgba(6,182,212,0.3)]'}
        ${selected ? 'ring-2 ring-cyan-300 ring-offset-2 ring-offset-[#050A15]' : ''}
        ${isOver ? 'ring-2 ring-amber-400' : ''}
        transition-all duration-300 group-hover:shadow-[0_0_40px_rgba(6,182,212,0.6)]
      `}>
        {/* Inner glowing rings */}
        <div className={`absolute inset-1 rounded-[40%] border ${isHighRisk ? 'border-red-500/20' : 'border-cyan-400/20'} pointer-events-none`}></div>
        <div className={`absolute inset-2 rounded-[40%] border ${isHighRisk ? 'border-red-500/10' : 'border-cyan-400/10'} pointer-events-none`}></div>
        
        <div className={`${isHighRisk ? 'text-red-400' : 'text-cyan-300'} mb-1 drop-shadow-[0_0_8px_currentColor]`}>
          {getIcon()}
        </div>
        <span className={`text-[9px] uppercase tracking-widest font-bold text-center px-2 leading-tight ${isHighRisk ? 'text-red-300 drop-shadow-[0_0_5px_rgba(239,68,68,0.8)]' : 'text-cyan-100 drop-shadow-[0_0_5px_rgba(6,182,212,0.8)]'}`}>
          {data.label}
        </span>
      </div>

      <Handle type="source" position={Position.Bottom} className="!bg-transparent !border-0" />
    </div>
  );
};

export default memo(EntityNode);
