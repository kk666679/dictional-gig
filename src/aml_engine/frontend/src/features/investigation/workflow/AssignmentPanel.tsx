import { User, Clock, ArrowRight, ShieldAlert } from 'lucide-react';
import { CaseStatusBadge } from './CaseStatusBadge';
import type { CaseStatus } from './CaseStatusBadge';

interface Props {
  caseId: string;
  status: CaseStatus;
  assignedTo: string | null;
  priority: 'Low' | 'Medium' | 'High' | 'Critical';
  onClaim: () => void;
  onEscalate: () => void;
}

export const AssignmentPanel = ({ caseId, status, assignedTo, priority, onClaim, onEscalate }: Props) => {
  const getPriorityConfig = () => {
    switch (priority) {
      case 'Critical': return 'text-red-400 border-red-500/50 bg-red-900/20 shadow-[0_0_10px_rgba(239,68,68,0.3)]';
      case 'High': return 'text-amber-400 border-amber-500/50 bg-amber-900/20';
      case 'Medium': return 'text-cyan-400 border-cyan-500/50 bg-cyan-900/20';
      default: return 'text-emerald-400 border-emerald-500/50 bg-emerald-900/20';
    }
  };

  return (
    <div className="bg-[#0A1428]/60 backdrop-blur-md border border-cyan-900/30 rounded-xl p-4 space-y-4">
      <div className="flex justify-between items-start">
        <div>
          <h3 className="text-sm font-bold text-white tracking-wider">{caseId}</h3>
          <div className="mt-2"><CaseStatusBadge status={status} size="sm" /></div>
        </div>
        <div className={`px-2 py-1 rounded text-[10px] font-bold uppercase tracking-widest border flex items-center gap-1 ${getPriorityConfig()}`}>
          {priority === 'Critical' && <ShieldAlert size={10} className="animate-pulse" />}
          {priority}
        </div>
      </div>

      <div className="border-t border-cyan-900/30 pt-3 space-y-3">
        <div className="flex items-center justify-between">
          <span className="text-xs text-gray-400 flex items-center gap-1.5"><User size={12} /> Analyst</span>
          <span className={`text-xs font-mono ${assignedTo ? 'text-white' : 'text-amber-400 italic'}`}>
            {assignedTo || 'Unassigned'}
          </span>
        </div>
        
        <div className="flex items-center justify-between">
          <span className="text-xs text-gray-400 flex items-center gap-1.5"><Clock size={12} /> SLA Remaining</span>
          <span className="text-xs text-red-400 font-mono font-bold animate-pulse">02:14:59</span>
        </div>
      </div>

      <div className="flex gap-2 pt-2">
        <button 
          onClick={onClaim}
          className="flex-1 bg-cyan-500/20 text-cyan-300 border border-cyan-500/50 font-semibold text-xs py-2 rounded hover:bg-cyan-500/30 hover:shadow-[0_0_15px_rgba(6,182,212,0.3)] transition-all flex items-center justify-center gap-2"
        >
          Claim <ArrowRight size={12} />
        </button>
        <button 
          onClick={onEscalate}
          className="flex-1 bg-red-500/20 text-red-300 border border-red-500/50 font-semibold text-xs py-2 rounded hover:bg-red-500/30 hover:shadow-[0_0_15px_rgba(239,68,68,0.3)] transition-all flex items-center justify-center gap-2"
        >
          Escalate
        </button>
      </div>
    </div>
  );
};
