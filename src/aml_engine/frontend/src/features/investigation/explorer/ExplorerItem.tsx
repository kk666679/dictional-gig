import { useDraggable } from '@dnd-kit/core';
import { 
  User, CreditCard, ShieldAlert, ArrowRightLeft, GripVertical, 
  AlertTriangle
} from 'lucide-react';

export interface ExplorerPayload {
  kind: 'customer' | 'account' | 'transaction' | 'alert';
  entityId: string;
  label: string;
  subLabel?: string;
  riskScore?: number;
  isHighRisk?: boolean;
  raw?: any;
}

interface Props {
  payload: ExplorerPayload;
}

export const ExplorerItem = ({ payload }: Props) => {
  const { attributes, listeners, setNodeRef, transform } = useDraggable({
    id: `drag-${payload.kind}-${payload.entityId}`,
    data: { payload },
  });

  const style = transform ? {
    transform: `translate3d(${transform.x}px, ${transform.y}px, 0)`,
    zIndex: 999,
  } : undefined;

  const getConfig = () => {
    switch (payload.kind) {
      case 'customer':
        return { 
          icon: <User size={14} />, 
          color: 'text-cyan-400', 
          bg: 'bg-cyan-900/20', 
          border: 'border-cyan-500/30', 
          hover: 'hover:border-cyan-400',
          glow: 'group-hover:shadow-[0_0_15px_rgba(6,182,212,0.3)]'
        };
      case 'account':
        return { 
          icon: <CreditCard size={14} />, 
          color: 'text-emerald-400', 
          bg: 'bg-emerald-900/20', 
          border: 'border-emerald-500/30', 
          hover: 'hover:border-emerald-400',
          glow: 'group-hover:shadow-[0_0_15px_rgba(16,185,129,0.3)]'
        };
      case 'transaction':
        return { 
          icon: <ArrowRightLeft size={14} />, 
          color: 'text-amber-400', 
          bg: 'bg-amber-900/20', 
          border: 'border-amber-500/30', 
          hover: 'hover:border-amber-400',
          glow: 'group-hover:shadow-[0_0_15px_rgba(245,158,11,0.3)]'
        };
      case 'alert':
        return { 
          icon: <ShieldAlert size={14} />, 
          color: 'text-red-400', 
          bg: 'bg-red-900/20', 
          border: 'border-red-500/30', 
          hover: 'hover:border-red-400',
          glow: 'group-hover:shadow-[0_0_15px_rgba(239,68,68,0.3)]'
        };
    }
  };

  const config = getConfig();
  const isHighRisk = payload.isHighRisk || (payload.riskScore && payload.riskScore >= 80);

  return (
    <div
      ref={setNodeRef}
      style={style}
      {...listeners}
      {...attributes}
      className={`
        relative flex items-center gap-2 p-2 rounded-lg cursor-grab
        bg-[#0A1428]/60 backdrop-blur-md border ${config.border} ${config.hover} ${config.glow}
        transition-all duration-200 group
      `}
    >
      <div className="text-gray-600 group-hover:text-white transition-colors cursor-grab px-0.5">
        <GripVertical size={12} />
      </div>
      
      <div className={`p-1.5 rounded-md ${config.bg} ${config.color} shrink-0`}>
        {config.icon}
      </div>
      
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-1">
          <p className="text-xs text-white font-medium truncate">{payload.label}</p>
          {isHighRisk && (
            <AlertTriangle size={10} className="text-red-500 animate-pulse shrink-0" />
          )}
        </div>
        {payload.subLabel && (
          <p className="text-[9px] text-gray-400 font-mono truncate">{payload.subLabel}</p>
        )}
      </div>

      {payload.riskScore !== undefined && (
        <div className={`text-[9px] font-mono px-1.5 py-0.5 rounded border ${
          payload.riskScore >= 80 ? 'text-red-400 border-red-500/30 bg-red-900/20' : 
          payload.riskScore >= 60 ? 'text-amber-400 border-amber-500/30 bg-amber-900/20' : 
          'text-emerald-400 border-emerald-500/30 bg-emerald-900/20'
        }`}>
          {payload.riskScore}
        </div>
      )}
    </div>
  );
};
