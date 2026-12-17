import { useDraggable } from '@dnd-kit/core';
import { GripVertical, User, CreditCard, AlertTriangle, ArrowRightLeft } from 'lucide-react';

interface Props {
  payload: {
    kind: string;
    entityId: string;
    label: string;
    raw?: any;
  };
  iconType?: 'customer' | 'account' | 'transaction' | 'alert';
}

export const EntityDragSource = ({ payload, iconType }: Props) => {
  const { attributes, listeners, setNodeRef, transform } = useDraggable({
    id: `drag-${payload.kind}-${payload.entityId}`,
    data: { payload },
  });

  const style = transform ? {
    transform: `translate3d(${transform.x}px, ${transform.y}px, 0)`,
  } : undefined;

  const getIcon = () => {
    switch (iconType) {
      case 'customer': return <User size={14} className="text-aml-cyan" />;
      case 'account': return <CreditCard size={14} className="text-aml-success" />;
      case 'alert': return <AlertTriangle size={14} className="text-aml-danger" />;
      default: return <ArrowRightLeft size={14} className="text-aml-warning" />;
    }
  };

  return (
    <div
      ref={setNodeRef}
      style={style}
      {...listeners}
      {...attributes}
      className="flex items-center gap-2 p-2 bg-aml-bg border border-aml-border rounded cursor-grab hover:border-aml-cyan transition-colors group"
    >
      <GripVertical size={12} className="text-aml-muted group-hover:text-aml-cyan" />
      {getIcon()}
      <span className="text-xs text-white truncate flex-1">{payload.label}</span>
    </div>
  );
};
