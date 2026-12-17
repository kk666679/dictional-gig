import { useMemo, useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Download, Filter } from 'lucide-react'
import { amlApi } from '@/services/amlApi'
import type { PageProps } from './types'
import { PageHeader, Panel, LoadingBlock, EmptyBlock, ErrorBlock, MetricCard } from '@/components/dashboard/primitives'
import { Input } from '@/components/ui/input'
import { Button } from '@/components/ui/button'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { fmtDate, fmtMoney, fmtNum, shortId } from '@/lib/format'
import { RelationshipTable, type RelationshipTableRow } from '@/features/relationship-table/components/RelationshipTable'

type SortKey = 'time_desc' | 'time_asc' | 'amount_desc' | 'amount_asc'

export default function TransactionsPage({ query, selectedEntityId, onOpenEntity }: PageProps) {
  const tx = useQuery({ queryKey: ['transactions'], queryFn: amlApi.transactions })
  const [local, setLocal] = useState('')
  const [channel, setChannel] = useState('all')
  const [currency, setCurrency] = useState('all')
  const [minAmount, setMinAmount] = useState('')
  const [maxAmount, setMaxAmount] = useState('')
  const [sort, setSort] = useState<SortKey>('time_desc')
  const [page, setPage] = useState(1)
  const pageSize = 25

  const channels = useMemo(() => Array.from(new Set((tx.data || []).map((t) => t.payment_channel).filter(Boolean))).sort(), [tx.data])
  const currencies = useMemo(() => Array.from(new Set((tx.data || []).map((t) => t.currency).filter(Boolean))).sort(), [tx.data])

  const rows = useMemo(() => {
    const q = `${query} ${local}`.trim().toLowerCase()
    let list = (tx.data || []).filter((t) => {
      const hay = [t.transaction_id, t.source_account, t.destination_account, t.payment_channel, t.currency, t.transaction_reference, t.merchant_id, t.transaction_purpose].join(' ').toLowerCase()
      if (q && !hay.includes(q)) return false
      if (channel !== 'all' && t.payment_channel !== channel) return false
      if (currency !== 'all' && t.currency !== currency) return false
      const min = minAmount ? Number(minAmount) : null
      const max = maxAmount ? Number(maxAmount) : null
      if (min != null && !Number.isNaN(min) && t.amount < min) return false
      if (max != null && !Number.isNaN(max) && t.amount > max) return false
      return true
    })
    list.sort((a, b) => {
      if (sort === 'time_desc') return +new Date(b.transaction_time) - +new Date(a.transaction_time)
      if (sort === 'time_asc') return +new Date(a.transaction_time) - +new Date(b.transaction_time)
      if (sort === 'amount_desc') return b.amount - a.amount
      return a.amount - b.amount
    })
    return list
  }, [tx.data, query, local, channel, currency, minAmount, maxAmount, sort])

  const totalPages = Math.max(1, Math.ceil(rows.length / pageSize))
  const pageRows = rows.slice((page - 1) * pageSize, page * pageSize)
  const totalAmount = rows.reduce((s, r) => s + (r.amount || 0), 0)

  const relationshipRows: RelationshipTableRow[] = useMemo(() => {
    if (!selectedEntityId) return []
    return rows
      .filter((t) => t.source_account === selectedEntityId || t.destination_account === selectedEntityId)
      .map((t) => {
        const other = t.source_account === selectedEntityId ? t.destination_account : t.source_account
        return {
          id: t.transaction_id,
          counterparty: other,
          channel: t.payment_channel,
          amount: t.amount,
          currency: t.currency,
          time: fmtDate(t.transaction_time),
          nodeId: other,
        }
      })
  }, [rows, selectedEntityId])

  const exportCsv = () => {
    const header = ['transaction_id','transaction_time','source_account','destination_account','amount','currency','payment_channel','transaction_reference','merchant_id','transaction_purpose']
    const lines = [header.join(','), ...rows.map((r) => header.map((k) => JSON.stringify((r as any)[k] ?? '')).join(','))]
    const blob = new Blob([lines.join('\n')], { type: 'text/csv;charset=utf-8;' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a'); a.href = url; a.download = 'transactions.csv'; a.click(); URL.revokeObjectURL(url)
  }

  return (
    <div className="p-3 sm:p-4 space-y-4">
      <PageHeader title="Transaction Monitoring" subtitle="Review monitored transactions, investigate counterparties, and identify suspicious activity patterns. Use filters to narrow high-value or channel-specific flows." actions={<Button variant="outline" className="h-9" onClick={exportCsv}><Download size={14} className="mr-1.5" />Export CSV</Button>} />

      <div className="grid grid-cols-2 xl:grid-cols-4 gap-3">
        <MetricCard label="Visible Transactions" value={fmtNum(rows.length)} hint={`of ${fmtNum((tx.data || []).length)} total`} />
        <MetricCard label="Visible Value" value={fmtMoney(totalAmount, rows[0]?.currency || 'USD')} hint="Sum of filtered rows" tone="info" />
        <MetricCard label="Channels" value={fmtNum(channels.length)} hint="Distinct payment channels" />
        <MetricCard label="Currencies" value={fmtNum(currencies.length)} hint="Distinct currencies" />
      </div>

      <Panel title="Filters" subtitle="Search and constrain the transaction set." actions={<Button variant="ghost" size="sm" className="h-8 text-[11px]" onClick={() => { setLocal(''); setChannel('all'); setCurrency('all'); setMinAmount(''); setMaxAmount(''); setSort('time_desc'); setPage(1) }}>Reset</Button>}>
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-6 gap-3">
          <div className="xl:col-span-2">
            <label className="text-[11px] text-slate-500 dark:text-slate-400">Search</label>
            <Input value={local} onChange={(e) => { setLocal(e.target.value); setPage(1) }} placeholder="Transaction, account, merchant, reference..." className="mt-1 h-9 bg-white dark:bg-[#0a1220]" />
          </div>
          <div>
            <label className="text-[11px] text-slate-500 dark:text-slate-400">Channel</label>
            <Select value={channel} onValueChange={(v) => { setChannel(v); setPage(1) }}>
              <SelectTrigger className="mt-1 h-9 bg-white dark:bg-[#0a1220]"><SelectValue placeholder="All channels" /></SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All channels</SelectItem>
                {channels.map((c) => <SelectItem key={c} value={c}>{c}</SelectItem>)}
              </SelectContent>
            </Select>
          </div>
          <div>
            <label className="text-[11px] text-slate-500 dark:text-slate-400">Currency</label>
            <Select value={currency} onValueChange={(v) => { setCurrency(v); setPage(1) }}>
              <SelectTrigger className="mt-1 h-9 bg-white dark:bg-[#0a1220]"><SelectValue placeholder="All currencies" /></SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All currencies</SelectItem>
                {currencies.map((c) => <SelectItem key={c} value={c}>{c}</SelectItem>)}
              </SelectContent>
            </Select>
          </div>
          <div>
            <label className="text-[11px] text-slate-500 dark:text-slate-400">Min amount</label>
            <Input value={minAmount} onChange={(e) => { setMinAmount(e.target.value); setPage(1) }} placeholder="0" className="mt-1 h-9 bg-white dark:bg-[#0a1220]" />
          </div>
          <div>
            <label className="text-[11px] text-slate-500 dark:text-slate-400">Sort</label>
            <Select value={sort} onValueChange={(v) => setSort(v as SortKey)}>
              <SelectTrigger className="mt-1 h-9 bg-white dark:bg-[#0a1220]"><SelectValue /></SelectTrigger>
              <SelectContent>
                <SelectItem value="time_desc">Newest first</SelectItem>
                <SelectItem value="time_asc">Oldest first</SelectItem>
                <SelectItem value="amount_desc">Amount high-low</SelectItem>
                <SelectItem value="amount_asc">Amount low-high</SelectItem>
              </SelectContent>
            </Select>
          </div>
        </div>
        <div className="mt-3 grid grid-cols-1 md:grid-cols-2 gap-3">
          <div>
            <label className="text-[11px] text-slate-500 dark:text-slate-400">Max amount</label>
            <Input value={maxAmount} onChange={(e) => { setMaxAmount(e.target.value); setPage(1) }} placeholder="Any" className="mt-1 h-9 bg-white dark:bg-[#0a1220] md:max-w-xs" />
          </div>
          <div className="flex items-end text-[11px] text-slate-500 dark:text-slate-400"><Filter size={13} className="mr-1.5" />Click a source/destination account to open entity intelligence.</div>
        </div>
      </Panel>

      <Panel title="Transactions" subtitle={`${fmtNum(rows.length)} matching records`} contentClassName="p-0">
        {tx.isLoading ? <LoadingBlock /> : tx.error ? <ErrorBlock message={(tx.error as Error).message} onRetry={() => tx.refetch()} /> : !pageRows.length ? <EmptyBlock detail="Adjust filters or run ingestion/pipeline to populate transactions." /> : (
          <>
            <div className="overflow-auto">
              <Table>
                <TableHeader>
                  <TableRow className="border-slate-200 dark:border-slate-800 hover:bg-transparent">
                    <TableHead className="text-[10px]">Time</TableHead>
                    <TableHead className="text-[10px]">Transaction</TableHead>
                    <TableHead className="text-[10px]">Source</TableHead>
                    <TableHead className="text-[10px]">Destination</TableHead>
                    <TableHead className="text-[10px]">Amount</TableHead>
                    <TableHead className="text-[10px]">Channel</TableHead>
                    <TableHead className="text-[10px]">Reference / Purpose</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {pageRows.map((t) => (
                    <TableRow key={t.transaction_id} className="border-slate-200/80 dark:border-slate-800/80">
                      <TableCell className="text-[11px] text-slate-600 dark:text-slate-400 whitespace-nowrap">{fmtDate(t.transaction_time)}</TableCell>
                      <TableCell className="font-mono text-[11px] text-slate-800 dark:text-slate-200">{shortId(t.transaction_id, 22)}</TableCell>
                      <TableCell><button className="text-[11px] text-cyan-700 dark:text-cyan-300 hover:underline font-mono" onClick={() => onOpenEntity(t.source_account)}>{t.source_account}</button></TableCell>
                      <TableCell><button className="text-[11px] text-cyan-700 dark:text-cyan-300 hover:underline font-mono" onClick={() => onOpenEntity(t.destination_account)}>{t.destination_account}</button></TableCell>
                      <TableCell className="font-mono text-[11px] text-slate-900 dark:text-slate-100 whitespace-nowrap">{fmtMoney(t.amount, t.currency)}</TableCell>
                      <TableCell className="text-[11px] text-slate-600 dark:text-slate-400">{t.payment_channel || '—'}</TableCell>
                      <TableCell className="text-[11px] text-slate-600 dark:text-slate-400 max-w-[280px]">
                        <div className="truncate">{t.transaction_reference || 'No reference'}</div>
                        <div className="truncate text-slate-500">{t.transaction_purpose || t.merchant_id || '—'}</div>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </div>
            <div className="flex items-center justify-between gap-3 p-3 border-t border-slate-200 dark:border-slate-800 text-[11px] text-slate-500 dark:text-slate-400">
              <div>Page {page} of {totalPages}</div>
              <div className="flex items-center gap-2">
                <Button variant="outline" size="sm" className="h-8" disabled={page <= 1} onClick={() => setPage((p) => Math.max(1, p - 1))}>Previous</Button>
                <Button variant="outline" size="sm" className="h-8" disabled={page >= totalPages} onClick={() => setPage((p) => Math.min(totalPages, p + 1))}>Next</Button>
              </div>
            </div>
          </>
        )}
      </Panel>

      <Panel title="Relationships for Selected Entity" subtitle={selectedEntityId ? `Counterparties of ${selectedEntityId} within the current filter.` : 'Select an entity (via a transaction account or the Entities page) to see its relationships.'} contentClassName="p-0">
        <RelationshipTable rows={relationshipRows} onSelectNode={onOpenEntity} query={query} />
      </Panel>
    </div>
  )
}
