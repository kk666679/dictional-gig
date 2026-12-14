import { CheckCircle2, Clock, AlertOctagon, FileSearch, XCircle, ShieldCheck } from 'lucide-react';

export type CaseStatus = 'New' | 'Under Review' | 'Escalated' | 'Investigation' | 'Closed' | 'False Positive';

interface Props {
  status: CaseStatus;
  size?: 'sm' | 'md';
}

export const CaseStatusBadge = ({ status, size = 'md' }: Props) => {
  const config = {
    'New': { color: 'text-cyan-400 bg-cyan-900/30 border-cyan-500/50', icon: Clock },
    'Under Review': { color: 'text-amber-400 bg-amber-900/30 border-amber-500/50', icon: FileSearch },
    'Escalated': { color: 'text-red-400 bg-red-900/30 border-red-500/50', icon: AlertOctagon },
    'Investigation': { color: 'text-fuchsia-400 bg-fuchsia-900/30 border-fuchsia-500/50', icon: ShieldCheck },
    'Closed': { color: 'text-emerald-400 bg-emerald-900/30 border-emerald-500/50', icon: CheckCircle2 },
    'False Positive': { color: 'text-gray-400 bg-gray-900/30 border-gray-600/50', icon: XCircle },
  };

  const { color, icon: Icon } = config[status] || config['New'];

  return (
    <span className={`
      inline-flex items-center gap-1.5 rounded-md border font-semibold uppercase tracking-wider shadow-[0_0_10px_currentColor]
      ${size === 'sm' ? 'px-2 py-0.5 text-[9px]' : 'px-2.5 py-1 text-[11px]'}
      ${color}
    `}>
      <Icon size={size === 'sm' ? 10 : 12} />
      {status}
    </span>
  );
};
