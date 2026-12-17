import { Clock, User, ArrowRightLeft, ShieldAlert, FileText, CheckCircle2, Link2 } from 'lucide-react';

export type TimelineEventType = 'transaction' | 'alert' | 'note' | 'status_change' | 'evidence' | 'link';

export interface TimelineEvent {
  id: string;
  timestamp: string;
  type: TimelineEventType;
  actor: string;
  title: string;
  description?: string;
}

interface Props {
  events: TimelineEvent[];
  onEventClick?: (event: TimelineEvent) => void;
}

export const InvestigationTimeline = ({ events, onEventClick }: Props) => {
  const getIcon = (type: TimelineEventType) => {
    switch (type) {
      case 'transaction': return <ArrowRightLeft size={14} />;
      case 'alert': return <ShieldAlert size={14} />;
      case 'note': return <FileText size={14} />;
      case 'status_change': return <CheckCircle2 size={14} />;
      case 'evidence': return <FileText size={14} />;
      case 'link': return <Link2 size={14} />;
      default: return <Clock size={14} />;
    }
  };

  const getColorConfig = (type: TimelineEventType) => {
    switch (type) {
      case 'transaction': return { text: 'text-cyan-400', bg: 'bg-cyan-900/30', border: 'border-cyan-500/50' };
      case 'alert': return { text: 'text-red-400', bg: 'bg-red-900/30', border: 'border-red-500/50' };
      case 'note': return { text: 'text-amber-400', bg: 'bg-amber-900/30', border: 'border-amber-500/50' };
      case 'status_change': return { text: 'text-emerald-400', bg: 'bg-emerald-900/30', border: 'border-emerald-500/50' };
      case 'evidence': return { text: 'text-fuchsia-400', bg: 'bg-fuchsia-900/30', border: 'border-fuchsia-500/50' };
      case 'link': return { text: 'text-purple-400', bg: 'bg-purple-900/30', border: 'border-purple-500/50' };
      default: return { text: 'text-gray-400', bg: 'bg-gray-900/30', border: 'border-gray-500/50' };
    }
  };

  return (
    <div className="flex flex-col h-full bg-[#050A15]">
      <div className="p-3 border-b border-cyan-900/30 flex items-center justify-between shrink-0 bg-[#0A1428]/60 backdrop-blur-md">
        <h3 className="text-xs font-semibold text-white uppercase tracking-wider flex items-center gap-2 drop-shadow-[0_0_5px_rgba(255,255,255,0.5)]">
          <Clock size={12} className="text-cyan-400" /> Investigation Timeline
        </h3>
        <span className="text-[10px] text-cyan-400/70 font-mono bg-cyan-900/30 px-2 py-0.5 rounded-full border border-cyan-800/50">
          {events.length} events
        </span>
      </div>

      <div className="flex-1 overflow-y-auto p-5 custom-scrollbar">
        <div className="relative border-l border-cyan-900/50 ml-4 space-y-6">
          {events.length === 0 ? (
            <p className="text-xs text-gray-500 ml-6 italic">No events recorded yet.</p>
          ) : (
            events.map((event) => {
              const config = getColorConfig(event.type);
              return (
                <div key={event.id} className="ml-6 relative group">
                  {/* Glowing Dot */}
                  <div className={`
                    absolute -left-[37px] top-1 p-1.5 rounded-full border 
                    ${config.bg} ${config.border} ${config.text}
                    shadow-[0_0_10px_currentColor] transition-transform group-hover:scale-110
                  `}>
                    {getIcon(event.type)}
                  </div>
                  
                  {/* Event Card */}
                  <div 
                    onClick={() => onEventClick?.(event)}
                    className={`
                      bg-[#0A1428]/60 backdrop-blur-md border border-cyan-900/30 rounded-lg p-3 
                      transition-all duration-200 
                      ${onEventClick ? 'cursor-pointer hover:border-cyan-500/50 hover:shadow-[0_0_15px_rgba(6,182,212,0.1)]' : ''}
                    `}
                  >
                    <div className="flex justify-between items-start mb-1">
                      <span className={`text-xs font-semibold ${config.text}`}>{event.title}</span>
                      <span className="text-[9px] text-gray-400 flex items-center gap-1 whitespace-nowrap font-mono">
                        {new Date(event.timestamp).toLocaleString()}
                      </span>
                    </div>
                    
                    {event.description && (
                      <p className="text-[11px] text-gray-300 mt-1 mb-2 leading-relaxed">{event.description}</p>
                    )}
                    
                    <div className="flex items-center gap-1.5 text-[9px] text-gray-500 uppercase tracking-wider mt-2 pt-2 border-t border-cyan-900/20">
                      <User size={10} />
                      <span>Actor: {event.actor}</span>
                    </div>
                  </div>
                </div>
              );
            })
          )}
        </div>
      </div>
    </div>
  );
};
