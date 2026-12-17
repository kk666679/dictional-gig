import { useState } from 'react';
import { Search, Users, ArrowRightLeft, ShieldAlert, CreditCard, ChevronDown, ChevronRight } from 'lucide-react';
import { ExplorerItem } from './ExplorerItem'
import type { ExplorerPayload } from './ExplorerItem'

interface EntityExplorerProps {
  customers?: ExplorerPayload[];
  accounts?: ExplorerPayload[];
  transactions?: ExplorerPayload[];
  alerts?: ExplorerPayload[];
}

export const EntityExplorer = ({ customers = [], accounts = [], transactions = [], alerts = [] }: EntityExplorerProps) => {
  const [search, setSearch] = useState('');
  const [expanded, setExpanded] = useState<Record<string, boolean>>({
    customers: true,
    accounts: true,
    transactions: false,
    alerts: false,
  });

  const toggleSection = (section: string) => {
    setExpanded(prev => ({ ...prev, [section]: !prev[section] }));
  };

  const filterItems = (items: ExplorerPayload[]) => {
    if (!search) return items;
    const lowerSearch = search.toLowerCase();
    return items.filter(i => 
      i.label.toLowerCase().includes(lowerSearch) || 
      i.entityId.toLowerCase().includes(lowerSearch) ||
      (i.subLabel && i.subLabel.toLowerCase().includes(lowerSearch))
    );
  };

  const SectionHeader = ({ id, title, icon: Icon, count, color }: any) => (
    <button 
      onClick={() => toggleSection(id)}
      className="w-full flex items-center justify-between py-2 text-[10px] uppercase tracking-wider font-semibold text-gray-400 hover:text-white transition-colors group"
    >
      <div className="flex items-center gap-1.5">
        {expanded[id] ? <ChevronDown size={12} /> : <ChevronRight size={12} />}
        <Icon size={12} className={color} />
        {title}
      </div>
      <span className={`px-1.5 py-0.5 rounded-full bg-[#0A1428] border border-gray-800 ${color}`}>
        {count}
      </span>
    </button>
  );

  return (
    <div className="flex flex-col h-full bg-[#050A15] border-r border-cyan-900/30 w-full min-w-0">
      
      {/* Header & Search */}
      <div className="p-4 border-b border-cyan-900/30">
        <h3 className="text-xs font-semibold text-white uppercase tracking-wider mb-3 flex items-center gap-2 drop-shadow-[0_0_5px_rgba(255,255,255,0.5)]">
          <Search size={12} className="text-cyan-400" /> Entity Explorer
        </h3>
        <div className="relative">
          <Search className="w-3 h-3 absolute left-2 top-1/2 -translate-y-1/2 text-cyan-500/50" />
          <input 
            type="text" 
            placeholder="Search entities..." 
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-full bg-[#0A1428]/80 border border-cyan-900/50 rounded pl-7 pr-2 py-1.5 text-xs text-white placeholder:text-gray-600 focus:border-cyan-500 focus:shadow-[0_0_10px_rgba(6,182,212,0.2)] outline-none transition-all"
          />
        </div>
      </div>

      {/* Scrollable List Area */}
      <div className="flex-1 overflow-y-auto p-3 space-y-4 custom-scrollbar">
        
        {/* Customers */}
        <div>
          <SectionHeader id="customers" title="Customers" icon={Users} count={customers.length} color="text-cyan-400" />
          {expanded['customers'] && (
            <div className="space-y-1.5 mt-1">
              {filterItems(customers).map(item => <ExplorerItem key={item.entityId} payload={item} />)}
            </div>
          )}
        </div>

        {/* Accounts */}
        <div>
          <SectionHeader id="accounts" title="Accounts" icon={CreditCard} count={accounts.length} color="text-emerald-400" />
          {expanded['accounts'] && (
            <div className="space-y-1.5 mt-1">
              {filterItems(accounts).map(item => <ExplorerItem key={item.entityId} payload={item} />)}
            </div>
          )}
        </div>

        {/* Transactions */}
        <div>
          <SectionHeader id="transactions" title="Transactions" icon={ArrowRightLeft} count={transactions.length} color="text-amber-400" />
          {expanded['transactions'] && (
            <div className="space-y-1.5 mt-1">
              {filterItems(transactions).map(item => <ExplorerItem key={item.entityId} payload={item} />)}
            </div>
          )}
        </div>

        {/* Alerts */}
        <div>
          <SectionHeader id="alerts" title="High Risk Alerts" icon={ShieldAlert} count={alerts.length} color="text-red-400" />
          {expanded['alerts'] && (
            <div className="space-y-1.5 mt-1">
              {filterItems(alerts).map(item => <ExplorerItem key={item.entityId} payload={item} />)}
            </div>
          )}
        </div>

      </div>
      
      {/* Footer Hint */}
      <div className="p-3 border-t border-cyan-900/30 text-[9px] text-center text-cyan-500/50 font-mono uppercase tracking-widest">
        Drag items to canvas
      </div>
    </div>
  );
};
