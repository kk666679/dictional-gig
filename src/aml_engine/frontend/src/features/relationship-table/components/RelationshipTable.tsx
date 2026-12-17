import { useMemo } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { ScrollArea } from '@/components/ui/scroll-area';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { fmtMoney } from '@/lib/format';
import type { IndicatorCode } from '../../../types/graph';

const indicatorStyle: Record<IndicatorCode, string> = {
  SAN: 'bg-red-500/20 text-red-700 dark:text-red-300 border-red-500/40',
  JUR: 'bg-orange-500/20 text-orange-700 dark:text-orange-300 border-orange-500/40',
  PEP: 'bg-yellow-500/20 text-yellow-700 dark:text-yellow-200 border-yellow-500/40',
  STRUCTURING: 'bg-cyan-500/20 text-cyan-700 dark:text-cyan-200 border-cyan-500/40',
  SAR: 'bg-rose-500/20 text-rose-700 dark:text-rose-200 border-rose-500/40',
  MULE: 'bg-violet-500/20 text-violet-700 dark:text-violet-300 border-violet-500/40',
};

/** Real row shape; every field traces to a backend transaction/node field. Optional columns render only when data is present. */
export interface RelationshipTableRow {
  id: string;
  counterparty: string;
  channel?: string;
  amount?: number;
  currency?: string;
  time?: string;
  score?: number;
  country?: string;
  indicators?: IndicatorCode[];
  nodeId: string;
}

interface Props {
  rows?: RelationshipTableRow[];
  selectedNodeId?: string | null;
  onSelectNode?: (id: string) => void;
  query?: string;
  title?: string;
  subtitle?: string;
}

export function RelationshipTable({ rows: inputRows, selectedNodeId, onSelectNode, query = '', title = 'RELATIONSHIPS / TRANSACTIONS', subtitle }: Props) {
  const rows = useMemo(() => {
    const source = inputRows ?? [];
    const q = query.trim().toLowerCase();
    if (!q) return source;
    return source.filter((r) =>
      [r.id, r.counterparty, r.country ?? '', r.channel ?? '', ...(r.indicators ?? [])].join(' ').toLowerCase().includes(q),
    );
  }, [inputRows, query]);

  const showCountry = rows.some((r) => Boolean(r.country));
  const showScore = rows.some((r) => typeof r.score === 'number');

  return (
    <Card className="border-slate-200 dark:border-slate-700/60 bg-white/80 dark:bg-[#101a2b]/80 backdrop-blur h-full">
      <CardHeader className="py-3 px-4 flex flex-row items-center justify-between">
        <div>
          <CardTitle className="text-xs font-semibold tracking-wider text-slate-800 dark:text-slate-200">{title}</CardTitle>
          <div className="text-[10px] text-slate-500 dark:text-slate-400 mt-0.5">
            {subtitle ?? `${rows.length} matching record${rows.length === 1 ? '' : 's'}`}
          </div>
        </div>
        <Badge variant="outline" className="text-[10px] border-slate-300 dark:border-slate-600 text-slate-600 dark:text-slate-300">{query ? `Filter: ${query}` : 'All Channels'}</Badge>
      </CardHeader>
      <CardContent className="p-0">
        <ScrollArea className="h-[260px]">
          <Table>
            <TableHeader>
              <TableRow className="border-slate-200 dark:border-slate-700/60 hover:bg-transparent">
                <TableHead className="text-[10px]">Tx / Rel ID</TableHead>
                <TableHead className="text-[10px]">Entity / Counterparty</TableHead>
                {showCountry && <TableHead className="text-[10px]">Country</TableHead>}
                {showScore && <TableHead className="text-[10px]">Score</TableHead>}
                <TableHead className="text-[10px]">Amount</TableHead>
                <TableHead className="text-[10px]">Channel</TableHead>
                <TableHead className="text-[10px]">Indicators</TableHead>
                <TableHead className="text-[10px]">As of</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {rows.map((r) => {
                const active = r.nodeId === selectedNodeId;
                const indicators = r.indicators ?? [];
                return (
                  <TableRow
                    key={r.id}
                    data-state={active ? 'selected' : undefined}
                    className={`border-slate-200 dark:border-slate-800/80 ${onSelectNode ? 'cursor-pointer' : ''} ${active ? 'bg-cyan-500/10' : 'hover:bg-slate-500/5'}`}
                    onClick={() => onSelectNode?.(r.nodeId)}
                  >
                    <TableCell className="font-mono text-[11px] text-cyan-700 dark:text-cyan-300">{r.id}</TableCell>
                    <TableCell className="text-[11px] text-slate-800 dark:text-slate-200">{r.counterparty}</TableCell>
                    {showCountry && <TableCell className="text-[11px] text-slate-500 dark:text-slate-400">{r.country ?? '—'}</TableCell>}
                    {showScore && (
                      <TableCell className={`font-mono text-[11px] ${typeof r.score === 'number' && r.score >= 75 ? 'text-red-600 dark:text-red-300' : typeof r.score === 'number' && r.score >= 50 ? 'text-amber-600 dark:text-amber-300' : 'text-emerald-600 dark:text-emerald-300'}`}>
                        {typeof r.score === 'number' ? Math.round(r.score) : '—'}
                      </TableCell>
                    )}
                    <TableCell className="font-mono text-[11px] whitespace-nowrap">
                      {typeof r.amount === 'number' ? fmtMoney(r.amount, r.currency) : '—'}
                    </TableCell>
                    <TableCell className="text-[11px] text-slate-500 dark:text-slate-400 uppercase">{r.channel ?? '—'}</TableCell>
                    <TableCell>
                      <div className="flex flex-wrap gap-1">
                        {indicators.map((ind) => (
                          <span key={ind} className={`text-[9px] px-1.5 py-0.5 rounded border font-semibold ${indicatorStyle[ind]}`}>{ind}</span>
                        ))}
                        {indicators.length === 0 && <span className="text-[10px] text-slate-500">—</span>}
                      </div>
                    </TableCell>
                    <TableCell className="text-[11px] text-slate-500 dark:text-slate-400 font-mono whitespace-nowrap">{r.time ?? '—'}</TableCell>
                  </TableRow>
                );
              })}
              {rows.length === 0 && (
                <TableRow><TableCell colSpan={8} className="text-center text-[11px] text-slate-500 py-8">No relationships match the current filter.</TableCell></TableRow>
              )}
            </TableBody>
          </Table>
        </ScrollArea>
      </CardContent>
    </Card>
  );
}
