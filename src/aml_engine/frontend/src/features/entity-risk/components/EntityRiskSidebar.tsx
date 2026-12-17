import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Progress } from '@/components/ui/progress';
import { FileText, Flag, Link2, Newspaper, ShieldAlert } from 'lucide-react';
import type { EntityDetail, IntelligenceEntry } from '../../../types/aml';

interface Props {
  entityId?: string;
  detail?: EntityDetail | null;
  intelligence?: IntelligenceEntry[];
  /** Legacy display label (pre-phase-3 callers); real data wins when present. */
  selectedLabel?: string;
}

function bandOf(detail?: EntityDetail | null): { label: string; cls: string; stroke: string; text: string } {
  const c = detail?.risk?.classification;
  if (c === 'HIGH') return { label: 'HIGH RISK', cls: 'bg-red-500/20 text-red-700 dark:text-red-300 border-red-500/40', stroke: '#ef4444', text: 'text-red-600 dark:text-red-300' };
  if (c === 'MEDIUM') return { label: 'MEDIUM RISK', cls: 'bg-amber-500/20 text-amber-700 dark:text-amber-300 border-amber-500/40', stroke: '#f59e0b', text: 'text-amber-600 dark:text-amber-300' };
  if (c === 'LOW') return { label: 'LOW RISK', cls: 'bg-emerald-500/20 text-emerald-700 dark:text-emerald-300 border-emerald-500/40', stroke: '#10b981', text: 'text-emerald-600 dark:text-emerald-300' };
  if (c === 'MINIMAL') return { label: 'MINIMAL RISK', cls: 'bg-cyan-500/20 text-cyan-700 dark:text-cyan-300 border-cyan-500/40', stroke: '#06b6d4', text: 'text-cyan-600 dark:text-cyan-300' };
  return { label: 'UNASSESSED', cls: 'bg-slate-500/15 text-slate-600 dark:text-slate-300 border-slate-500/40', stroke: '#64748b', text: 'text-slate-500 dark:text-slate-300' };
}

export function EntityRiskSidebar({ entityId, detail, intelligence, selectedLabel }: Props) {
  const score = detail?.risk?.score;
  const hasScore = typeof score === 'number' && Number.isFinite(score);
  const band = bandOf(detail);
  const label = detail?.company?.company_name || selectedLabel || entityId || 'No entity selected';
  const adverseMedia = (intelligence || []).filter((i) => /ADVERSE_MEDIA|MEDIA/i.test(i.category)).length;

  const nav = [
    { label: 'Risk Summary', count: undefined as number | undefined, icon: Flag, active: true },
    ...(detail ? [{ label: 'Findings', count: detail.findings.length, icon: ShieldAlert, active: false }] : []),
    ...(detail ? [{ label: 'Transactions', count: detail.transaction_count, icon: Link2, active: false }] : []),
    ...(intelligence ? [{ label: 'Intelligence Entries', count: intelligence.length, icon: FileText, active: false }] : []),
    ...(adverseMedia > 0 ? [{ label: 'Adverse Media / News', count: adverseMedia, icon: Newspaper, active: false }] : []),
  ];

  return (
    <Card className="border-slate-200 dark:border-slate-700/60 bg-white/80 dark:bg-[#101a2b]/80 backdrop-blur h-full">
      <CardHeader className="pb-3 pt-4 px-4">
        <div className="flex items-center justify-between">
          <CardTitle className="text-xs font-semibold tracking-wider text-slate-800 dark:text-slate-200">ENTITY 360</CardTitle>
          <Badge className={band.cls}>{band.label}</Badge>
        </div>
      </CardHeader>
      <CardContent className="px-4 pb-4 space-y-4">
        <div className="flex items-start sm:items-center gap-4">
          <div className="relative w-20 h-20 sm:w-24 sm:h-24 shrink-0">
            <svg viewBox="0 0 100 100" className="w-full h-full -rotate-90">
              <circle cx="50" cy="50" r="42" fill="none" stroke="#1f2b3d" strokeWidth="10" />
              <circle cx="50" cy="50" r="42" fill="none" stroke={band.stroke} strokeWidth="10" strokeDasharray={`${((hasScore ? Math.max(0, Math.min(100, score)) : 0) / 100) * 264} 264`} strokeLinecap="round" />
            </svg>
            <div className="absolute inset-0 flex flex-col items-center justify-center">
              <span className={`text-xl sm:text-2xl font-bold font-mono ${band.text}`}>{hasScore ? Math.round(score) : '—'}</span>
              <span className="text-[9px] text-slate-500 dark:text-slate-400 uppercase">Risk</span>
            </div>
          </div>
          <div className="min-w-0">
            <div className="text-sm font-semibold text-slate-900 dark:text-white leading-tight break-words">{label}</div>
            <div className="text-[10px] text-slate-500 dark:text-slate-400 mt-1 font-mono break-all">
              {detail?.company?.registration_number ? `REG: ${detail.company.registration_number}` : entityId || '—'}
            </div>
            <div className="mt-2 flex gap-1 flex-wrap">
              {detail?.company?.suspected_gambling_link && (
                <Badge variant="outline" className="text-[9px] border-red-500/40 text-red-600 dark:text-red-300">Suspected gambling link</Badge>
              )}
              {detail?.company?.business_type && (
                <Badge variant="outline" className="text-[9px] border-slate-400/50 text-slate-600 dark:text-slate-300">{detail.company.business_type}</Badge>
              )}
              {!detail && !entityId && <span className="text-[10px] text-slate-500">Select an entity to load its risk profile.</span>}
            </div>
          </div>
        </div>

        <div className="space-y-1.5">
          <div className="flex justify-between text-[10px] text-slate-500 dark:text-slate-400">
            <span>Composite Risk</span>
            <span className={`font-mono ${band.text}`}>{hasScore ? `${Math.round(score)} / 100` : 'UNASSESSED'}</span>
          </div>
          <Progress value={hasScore ? Math.max(0, Math.min(100, score)) : 0} className="h-1.5 bg-slate-200 dark:bg-slate-800 [&>div]:bg-current" />
          {detail && (
            <div className="flex justify-between text-[10px] text-slate-500">
              <span>Findings · Transactions</span>
              <span className="font-mono">{detail.findings.length} · {detail.transaction_count}</span>
            </div>
          )}
        </div>

        <div className="border-t border-slate-200 dark:border-slate-700/60 pt-3 space-y-1">
          {nav.map((item) => (
            <div key={item.label} className={`flex items-center justify-between gap-3 px-2 py-1.5 rounded text-[11px] ${item.active ? 'bg-cyan-500/10 text-cyan-700 dark:text-cyan-200 border border-cyan-500/20' : 'text-slate-700 dark:text-slate-300 hover:bg-slate-500/5'}`}>
              <span className="flex items-center gap-2 min-w-0"><item.icon size={13} className={`${item.active ? 'text-cyan-600 dark:text-cyan-300' : 'text-slate-500'} shrink-0`} /><span className="truncate">{item.label}</span></span>
              {item.count !== undefined && <span className="text-[10px] font-mono text-slate-500 dark:text-slate-400 shrink-0">{item.count}</span>}
            </div>
          ))}
        </div>
      </CardContent>
    </Card>
  );
}
