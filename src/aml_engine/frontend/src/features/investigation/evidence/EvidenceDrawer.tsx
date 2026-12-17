import { useState } from 'react';
import { useDroppable } from '@dnd-kit/core';
import { useInvestigationStore } from '../../../stores/investigationStore';
import { FileText, ArrowRightLeft, Globe, Image as ImageIcon, StickyNote, Inbox } from 'lucide-react';
import { EvidenceCard } from './EvidenceCard';
import type { EvidenceKind } from './EvidenceTypes';

const FILTERS: { label: string, value: EvidenceKind | 'all', icon: any }[] = [
  { label: 'All', value: 'all', icon: Inbox },
  { label: 'Docs', value: 'document', icon: FileText },
  { label: 'Txns', value: 'transaction', icon: ArrowRightLeft },
  { label: 'Web', value: 'web', icon: Globe },
  { label: 'Media', value: 'media', icon: ImageIcon },
  { label: 'Notes', value: 'note', icon: StickyNote },
];

export const EvidenceDrawer = () => {
  const evidence = useInvestigationStore((s) => s.evidence) as any[]; // Cast for now, assuming store is populated
  const activeCaseId = useInvestigationStore((s) => s.activeCaseId);
  const [activeFilter, setActiveFilter] = useState<EvidenceKind | 'all'>('all');

  // Drop zone to attach evidence directly to the case (not a specific node)
  const { setNodeRef, isOver } = useDroppable({
    id: 'evidence-drop:case',
  });

  const filteredEvidence = activeFilter === 'all' 
    ? evidence 
    : evidence.filter(ev => ev.kind === activeFilter);

  return (
    <div className="flex flex-col border-t border-aml-border bg-[#050A15] h-full min-h-0">
      <div className="p-3 border-b border-cyan-900/30 flex items-center justify-between">
        <h3 className="text-xs font-semibold text-white flex items-center gap-1.5 drop-shadow-[0_0_5px_rgba(255,255,255,0.5)]">
          <Inbox size={14} className="text-cyan-400" /> Case Evidence Locker
        </h3>
        <span className="text-[10px] text-cyan-400/70 font-mono bg-cyan-900/30 px-2 py-0.5 rounded-full border border-cyan-800/50">
          {evidence.length} items
        </span>
      </div>

      {/* Filter Tabs */}
      <div className="flex px-2 pt-2 gap-1 border-b border-cyan-900/30 overflow-x-auto pb-2">
        {FILTERS.map(f => (
          <button
            key={f.value}
            onClick={() => setActiveFilter(f.value)}
            className={`
              flex items-center gap-1 px-2 py-1 rounded text-[10px] font-medium transition-colors whitespace-nowrap
              ${activeFilter === f.value 
                ? 'bg-cyan-900/50 text-cyan-300 border border-cyan-500/50 shadow-[0_0_10px_rgba(6,182,212,0.2)]' 
                : 'text-gray-400 hover:text-white hover:bg-[#0A1428]'}
            `}
          >
            <f.icon size={10} /> {f.label}
          </button>
        ))}
      </div>

      <div 
        ref={setNodeRef}
        className={`flex-1 p-3 space-y-2 overflow-y-auto transition-colors ${
          isOver ? 'bg-amber-900/10 ring-2 ring-amber-500/50 inset-0' : ''
        }`}
      >
        {!activeCaseId && (
          <div className="h-full flex flex-col items-center justify-center text-center text-[10px] text-gray-500">
            <Inbox size={24} className="mb-2 opacity-30" />
            Select a case to view or attach evidence.
          </div>
        )}
        
        {activeCaseId && filteredEvidence.length === 0 && (
          <div className="h-full flex flex-col items-center justify-center text-center text-[10px] text-gray-500 border border-dashed border-cyan-900/50 rounded-lg">
            <p>No {activeFilter !== 'all' ? activeFilter : ''} evidence found.</p>
            <p className="mt-1 opacity-70">Drag files from your system or link entities.</p>
          </div>
        )}

        {filteredEvidence.map((ev) => (
          <EvidenceCard key={ev.id} ev={ev} />
        ))}
      </div>
    </div>
  );
};
