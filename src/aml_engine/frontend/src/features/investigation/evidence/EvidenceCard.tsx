import { useDraggable } from '@dnd-kit/core';
import { 
  FileText, ArrowRightLeft, Globe, Image as ImageIcon, StickyNote, GripVertical 
} from 'lucide-react';
import type { Evidence } from './EvidenceTypes';

interface Props {
  ev: Evidence;
}

export const EvidenceCard = ({ ev }: Props) => {
  const { attributes, listeners, setNodeRef, transform } = useDraggable({
    id: `ev-${ev.id}`,
    data: { evidenceId: ev.id, raw: ev },
  });

  const style = transform ? {
    transform: `translate3d(${transform.x}px, ${transform.y}px, 0)`,
    zIndex: 999,
  } : undefined;

  // Configuration based on the 5 types
  const getConfig = () => {
    switch (ev.kind) {
      case 'document':
        return {
          icon: <FileText size={14} />,
          color: 'text-cyan-400',
          bg: 'bg-cyan-900/20',
          border: 'border-cyan-500/30',
          hover: 'hover:border-cyan-400',
          label: `${ev.fileType} • ${ev.fileSize}`
        };
      case 'transaction':
        return {
          icon: <ArrowRightLeft size={14} />,
          color: 'text-amber-400',
          bg: 'bg-amber-900/20',
          border: 'border-amber-500/30',
          hover: 'hover:border-amber-400',
          label: `${ev.currency} ${ev.amount.toLocaleString()}`
        };
      case 'web':
        return {
          icon: <Globe size={14} />,
          color: 'text-fuchsia-400',
          bg: 'bg-fuchsia-900/20',
          border: 'border-fuchsia-500/30',
          hover: 'hover:border-fuchsia-400',
          label: ev.source
        };
      case 'media':
        return {
          icon: <ImageIcon size={14} />,
          color: 'text-emerald-400',
          bg: 'bg-emerald-900/20',
          border: 'border-emerald-500/30',
          hover: 'hover:border-emerald-400',
          label: ev.mediaType.toUpperCase()
        };
      case 'note':
        return {
          icon: <StickyNote size={14} />,
          color: 'text-red-400',
          bg: 'bg-red-900/20',
          border: 'border-red-500/30',
          hover: 'hover:border-red-400',
          label: ev.tags.map(t => `#${t}`).join(' ')
        };
    }
  };

  const config = getConfig();

  return (
    <div
      ref={setNodeRef}
      style={style}
      {...listeners}
      {...attributes}
      className={`
        relative flex items-start gap-2.5 p-2.5 rounded-lg cursor-grab
        bg-[#0A1428]/80 backdrop-blur-md border ${config.border} ${config.hover}
        transition-all duration-200 shadow-lg group
      `}
    >
      <div className="mt-0.5 text-gray-600 group-hover:text-white transition-colors cursor-grab">
        <GripVertical size={12} />
      </div>
      
      <div className={`p-1.5 rounded-md ${config.bg} ${config.color} shrink-0 shadow-[0_0_10px_currentColor]`}>
        {config.icon}
      </div>
      
      <div className="flex-1 min-w-0">
        <p className="text-xs text-white font-medium truncate">{ev.name}</p>
        <div className="flex justify-between items-center mt-1">
          <p className={`text-[9px] font-mono truncate ${config.color} opacity-80`}>{config.label}</p>
          <p className="text-[9px] text-gray-500">{new Date(ev.timestamp).toLocaleDateString()}</p>
        </div>
      </div>
    </div>
  );
};
