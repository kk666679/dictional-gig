import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { ScrollArea } from '@/components/ui/scroll-area';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { mockRelationships } from '@/features/transaction-graph/lib/mock-graph';
import type { IndicatorCode } from '@/features/transaction-graph/lib/graph.types';

const indicatorStyle: Record<IndicatorCode, string> = {
  SAN: 'bg-red-500/20 text-red-300 border-red-500/40',
  JUR: 'bg-orange-500/20 text-orange-300 border-orange-500/40',
  PEP: 'bg-yellow-500/20 text-yellow-200 border-yellow-500/40',
  STRUCTURING: 'bg-cyan-500/20 text-cyan-200 border-cyan-500/40',
  SAR: 'bg-rose-500/20 text-rose-200 border-rose-500/40',
  MULE: 'bg-violet-500/20 text-violet-200 border-violet-500/40',
};

export function RelationshipTable({ selectedNodeId, onSelectNode }: { selectedNodeId: string | null; onSelectNode: (id: string) => void }) {
  return (
    <Card className="bg-[#101a2b]/80 border-slate-700/60 backdrop-blur h-full min-h-0 flex flex-col">
      <CardHeader className="py-3 px-4 flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between shrink-0">
        <div className="min-w-0">
          <CardTitle className="text-xs font-semibold tracking-wider text-slate-200">RELATIONSHIPS / TRANSACTIONS</CardTitle>
          <div className="text-[10px] text-slate-400 mt-0.5">Counterparties linked to selected entity · 1–{mockRelationships.length} of 38</div>
        </div>
        <Badge variant="outline" className="text-[10px] border-slate-600 text-slate-300 w-fit shrink-0">All Channels</Badge>
      </CardHeader>
      <CardContent className="p-0 flex-1 min-h-0">
        <ScrollArea className="h-[260px] sm:h-[300px] xl:h-full">
          <Table className="min-w-[760px]">
            <TableHeader>
              <TableRow className="border-slate-700/60 hover:bg-transparent">
                <TableHead className="text-[10px] text-slate-400">Tx / Rel ID</TableHead>
                <TableHead className="text-[10px] text-slate-400">Entity / Counterparty</TableHead>
                <TableHead className="text-[10px] text-slate-400">Country</TableHead>
                <TableHead className="text-[10px] text-slate-400">Score</TableHead>
                <TableHead className="text-[10px] text-slate-400">Channel</TableHead>
                <TableHead className="text-[10px] text-slate-400">Indicators</TableHead>
                <TableHead className="text-[10px] text-slate-400">As of</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {mockRelationships.map((r) => {
                const active = r.nodeId === selectedNodeId;
                return (
                  <TableRow key={r.id} data-state={active ? 'selected' : undefined} className={`border-slate-800/80 cursor-pointer ${active ? 'bg-cyan-950/30' : 'hover:bg-slate-800/40'}`} onClick={() => onSelectNode(r.nodeId)}>
                    <TableCell className="font-mono text-[11px] text-cyan-300 whitespace-nowrap">{r.id}</TableCell>
                    <TableCell className="text-[11px] text-slate-200 min-w-[180px]">{r.counterparty}</TableCell>
                    <TableCell className="text-[11px] text-slate-400 whitespace-nowrap">{r.country}</TableCell>
                    <TableCell className={`font-mono text-[11px] ${r.score >= 85 ? 'text-red-300' : r.score >= 70 ? 'text-amber-300' : 'text-emerald-300'}`}>{r.score}</TableCell>
                    <TableCell className="text-[11px] text-slate-400 uppercase">{r.channel}</TableCell>
                    <TableCell>
                      <div className="flex flex-wrap gap-1 min-w-[140px]">
                        {r.indicators.map((ind) => (
                          <span key={ind} className={`text-[9px] px-1.5 py-0.5 rounded border font-semibold ${indicatorStyle[ind]}`}>{ind}</span>
                        ))}
                        {r.indicators.length === 0 && <span className="text-[10px] text-slate-500">—</span>}
                      </div>
                    </TableCell>
                    <TableCell className="text-[11px] text-slate-400 font-mono whitespace-nowrap">{r.asOf}</TableCell>
                  </TableRow>
                );
              })}
            </TableBody>
          </Table>
        </ScrollArea>
      </CardContent>
    </Card>
  );
}
