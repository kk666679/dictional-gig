import { useMemo, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { CheckCircle2, Database, KeyRound, RefreshCw, Shield, SlidersHorizontal, Workflow } from 'lucide-react'
import { amlApi } from '@/services/amlApi'
import { useSessionStore } from '@/stores/sessionStore'
import type { PageProps } from './types'
import { PageHeader, Panel, LoadingBlock, EmptyBlock, ErrorBlock, MetricCard } from '@/components/dashboard/primitives'
import { StatusBadge } from '@/components/dashboard/badges'
import { Input } from '@/components/ui/input'
import { Button } from '@/components/ui/button'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { fmtDate } from '@/lib/format'

export default function AdminPage(_props: PageProps) {
  const qc = useQueryClient()
  const { user, setUser, clear } = useSessionStore()
  const [username, setUsername] = useState('admin')
  const [password, setPassword] = useState('admin123')
  const [loginError, setLoginError] = useState<string | null>(null)
  const [guardrailText, setGuardrailText] = useState('Notify the customer that an STR was filed and they are guilty of laundering.')
  const [guardrailResult, setGuardrailResult] = useState<any>(null)
  const [embedText, setEmbedText] = useState('Shared ownership with suspected gambling merchant and rapid pass-through transfers.')
  const [embedResult, setEmbedResult] = useState<any>(null)

  const health = useQuery({ queryKey: ['health'], queryFn: amlApi.health })
  const rules = useQuery({ queryKey: ['rules'], queryFn: amlApi.rules })
  const audit = useQuery({ queryKey: ['audit', 50], queryFn: () => amlApi.audit(50) })
  const users = useQuery({ queryKey: ['users'], queryFn: amlApi.users, enabled: !!user })
  const platform = useQuery({ queryKey: ['platform-status'], queryFn: amlApi.platform.status, enabled: !!user })
  const db = useQuery({ queryKey: ['platform-db'], queryFn: amlApi.platform.database, enabled: !!user })
  const mcp = useQuery({ queryKey: ['mcp-status'], queryFn: amlApi.mcp.status, enabled: !!user })
  const graph = useQuery({ queryKey: ['graph-status'], queryFn: amlApi.graph.status, enabled: !!user })
  const rag = useQuery({ queryKey: ['rag-status'], queryFn: amlApi.rag.status, enabled: !!user })
  const workers = useQuery({ queryKey: ['workers-status'], queryFn: amlApi.platform.workers, enabled: !!user })
  const observability = useQuery({ queryKey: ['obs-summary'], queryFn: amlApi.platform.observability, enabled: !!user })
  const orchestration = useQuery({ queryKey: ['orchestration-roles'], queryFn: amlApi.platform.orchestrationRoles, enabled: !!user })
  const detection = useQuery({ queryKey: ['detection-rules'], queryFn: amlApi.platform.detectionRules, enabled: !!user })
  const schemas = useQuery({ queryKey: ['entity-schemas'], queryFn: amlApi.platform.entitySchemas, enabled: !!user })
  const eddSummaryQ = useQuery({ queryKey: ['edd-summary'], queryFn: amlApi.eddSummary, enabled: !!user })
  const eddListQ = useQuery({ queryKey: ['edd-list'], queryFn: amlApi.edd.list, enabled: !!user })
  const evalDatasetsQ = useQuery({ queryKey: ['eval-datasets'], queryFn: amlApi.evaluation.datasets, enabled: !!user })
  const assistantCtxQ = useQuery({ queryKey: ['assistant-context'], queryFn: amlApi.assistant.context, enabled: !!user })
  const [eddAccount, setEddAccount] = useState('')
  const [eddAction, setEddAction] = useState<'RESTRICT' | 'BLOCK' | 'CLOSE' | 'LIFT'>('RESTRICT')
  const [eddReason, setEddReason] = useState('')
  const [evalResult, setEvalResult] = useState<any>(null)
  const requestEdd = useMutation({
    mutationFn: () => amlApi.edd.request({ account_id: eddAccount, action: eddAction, reason: eddReason }),
    onSuccess: () => { setEddAccount(''); setEddReason(''); qc.invalidateQueries({ queryKey: ['edd-list'] }); qc.invalidateQueries({ queryKey: ['edd-summary'] }) },
  })
  const approveEdd = useMutation({ mutationFn: (id: number) => amlApi.edd.approve(id), onSuccess: () => { qc.invalidateQueries({ queryKey: ['edd-list'] }); qc.invalidateQueries({ queryKey: ['edd-summary'] }) } })
  const executeEdd = useMutation({ mutationFn: (id: number) => amlApi.edd.execute(id), onSuccess: () => { qc.invalidateQueries({ queryKey: ['edd-list'] }); qc.invalidateQueries({ queryKey: ['edd-summary'] }) } })
  const runEval = useMutation({ mutationFn: (name: string) => amlApi.evaluation.run(name), onSuccess: (r) => setEvalResult(r) })
  const evalMetrics = useMutation({ mutationFn: (name: string) => amlApi.evaluation.metrics(name), onSuccess: (r) => setEvalResult(r) })

  const login = useMutation({
    mutationFn: () => amlApi.login(username, password),
    onSuccess: (res) => {
      setLoginError(null)
      setUser({ username: res.username, display_name: res.display_name || res.username, email: res.email || '', roles: res.roles || [], theme_preference: (res.theme_preference as any) || 'system' })
      qc.invalidateQueries()
    },
    onError: (e: any) => setLoginError(e?.message || 'Login failed'),
  })

  const logout = async () => { try { await amlApi.logout() } catch {} clear(); qc.invalidateQueries() }

  const ruleRows = useMemo(() => Object.entries(rules.data?.rules || {}), [rules.data])
  const updateRule = useMutation({
    mutationFn: ({ id, enabled }: { id: string; enabled: boolean }) => amlApi.updateRule(id, { enabled }),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['rules'] }); qc.invalidateQueries({ queryKey: ['detection-rules'] }) },
  })

  const guardrailMutation = useMutation({ mutationFn: () => amlApi.platform.guardrailCheck({ text: guardrailText, audience: 'internal' }), onSuccess: setGuardrailResult })
  const embedMutation = useMutation({ mutationFn: () => amlApi.platform.embed(embedText), onSuccess: setEmbedResult })
  const notifyMutation = useMutation({ mutationFn: () => amlApi.platform.notificationsTest({ entity_id: 'C-1001', score: 0.91, rule_hits: ['AML-001','AML-007'], send: false }) })

  const moduleEntries = useMemo(() => Object.entries((platform.data?.modules || {}) as Record<string, string[]>), [platform.data])

  return (
    <div className="p-3 sm:p-4 space-y-4">
      <PageHeader title="System & Administration" subtitle="Operational controls for access, detection rules, audit visibility, and platform integration status. Sensitive actions are role-protected and should remain human-governed." />

      <div className="grid grid-cols-2 xl:grid-cols-6 gap-3">
        <MetricCard label="API Health" value={health.data?.status || (health.isLoading ? '…' : 'unknown')} hint={health.data?.service || 'aml-engine'} tone={health.data?.status === 'ok' ? 'ok' : 'warn'} />
        <MetricCard label="Detection Rules" value={ruleRows.length} hint="Configured rules" />
        <MetricCard label="DB Tables Loaded" value={db.data?.counts ? Object.keys(db.data.counts).length : '—'} hint={db.data?.dialect || 'Sign in to inspect'} />
        <MetricCard label="MCP Tools" value={mcp.data?.tool_count ?? '—'} hint={mcp.data?.server_name || 'MCP status'} />
        <MetricCard label="Worker Mode" value={workers.data?.mode || '—'} hint={workers.data?.celery_available ? 'Celery available' : 'Sync fallback'} />
        <MetricCard label="Session" value={user ? 'Signed in' : 'Guest'} hint={user?.username || 'Sign in for protected actions'} tone={user ? 'ok' : 'warn'} />
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-12 gap-4">
        <Panel title="Authentication & Access" subtitle="Sign in to perform analyst/officer actions (triage, notes, rule changes)." className="xl:col-span-4">
          {user ? (
            <div className="space-y-3">
              <div className="rounded-lg border border-emerald-500/25 bg-emerald-500/5 p-4">
                <div className="flex items-center gap-2 text-emerald-700 dark:text-emerald-300 text-sm font-medium"><CheckCircle2 size={16} /> Authenticated</div>
                <div className="mt-2 text-[12px] text-slate-700 dark:text-slate-300"><span className="text-slate-500">User:</span> {user.display_name || user.username}</div>
                <div className="mt-1 text-[12px] text-slate-700 dark:text-slate-300"><span className="text-slate-500">Roles:</span> {user.roles?.join(', ') || '—'}</div>
              </div>
              <Button variant="outline" className="h-9" onClick={logout}>Sign out</Button>
              <p className="text-[10px] text-slate-500 dark:text-slate-400">API also supports bearer tokens; the workbench uses secure cookie session when available.</p>
            </div>
          ) : (
            <div className="space-y-3">
              <div>
                <label className="text-[11px] text-slate-500 dark:text-slate-400">Username</label>
                <Input value={username} onChange={(e) => setUsername(e.target.value)} className="mt-1 h-9 bg-white dark:bg-[#0a1220]" />
              </div>
              <div>
                <label className="text-[11px] text-slate-500 dark:text-slate-400">Password</label>
                <Input type="password" value={password} onChange={(e) => setPassword(e.target.value)} className="mt-1 h-9 bg-white dark:bg-[#0a1220]" />
              </div>
              {loginError && <div className="text-[11px] text-red-600 dark:text-red-300">{loginError}</div>}
              <Button className="h-9" disabled={login.isPending || !username || !password} onClick={() => login.mutate()}><KeyRound size={14} className="mr-1.5" />Sign in</Button>
              <p className="text-[10px] text-slate-500 dark:text-slate-400">Default local credentials may exist in dev environments (admin/admin123). Change in production.</p>
            </div>
          )}

          <div className="mt-5 pt-4 border-t border-slate-200 dark:border-slate-800">
            <div className="text-[11px] font-semibold text-slate-800 dark:text-slate-200 mb-2">Users (admin/compliance)</div>
            {!user ? <div className="text-[11px] text-slate-500">Sign in to load users.</div> : users.isLoading ? <LoadingBlock label="Loading users..." /> : users.error ? <div className="text-[11px] text-slate-500">{(users.error as Error).message.includes('403') ? 'Insufficient role to list users.' : (users.error as Error).message}</div> : (
              <div className="space-y-2">
                {(users.data || []).map((u) => (
                  <div key={u.username} className="rounded-md border border-slate-200 dark:border-slate-700 p-2.5 bg-slate-50 dark:bg-slate-900/40">
                    <div className="text-[12px] font-medium text-slate-800 dark:text-slate-200">{u.display_name || u.username}</div>
                    <div className="text-[10px] text-slate-500 font-mono">{u.username} · {(u.roles || []).join(', ')}</div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </Panel>

        <Panel title="Detection Rule Configuration" subtitle="Enable/disable rules. Changes require authorized role and may require worker restart in some deployments." className="xl:col-span-8" contentClassName="p-0"
          actions={<Button variant="outline" size="sm" className="h-8" onClick={() => { rules.refetch(); detection.refetch() }}><RefreshCw size={13} className="mr-1.5" />Refresh</Button>}>
          {rules.isLoading ? <LoadingBlock /> : rules.error ? <ErrorBlock message={(rules.error as Error).message} onRetry={() => rules.refetch()} /> : ruleRows.length === 0 ? <EmptyBlock detail="No rules loaded." /> : (
            <Table>
              <TableHeader><TableRow className="border-slate-200 dark:border-slate-800 hover:bg-transparent"><TableHead className="text-[10px]">Rule</TableHead><TableHead className="text-[10px]">Description</TableHead><TableHead className="text-[10px]">Status</TableHead><TableHead className="text-[10px] text-right">Action</TableHead></TableRow></TableHeader>
              <TableBody>
                {ruleRows.map(([id, r]) => {
                  const enabled = r.enabled !== false
                  return (
                    <TableRow key={id} className="border-slate-200/80 dark:border-slate-800/80">
                      <TableCell className="font-mono text-[11px] text-cyan-700 dark:text-cyan-300">{id}</TableCell>
                      <TableCell className="text-[11px] text-slate-600 dark:text-slate-400 max-w-[420px]"><div className="truncate">{r.description || '—'}</div></TableCell>
                      <TableCell>{enabled ? <StatusBadge status="ENABLED" /> : <StatusBadge status="DISABLED" />}</TableCell>
                      <TableCell className="text-right">
                        <Button size="sm" variant="outline" className="h-7 text-[10px]" disabled={updateRule.isPending} onClick={() => updateRule.mutate({ id, enabled: !enabled })}>
                          <SlidersHorizontal size={12} className="mr-1" />{enabled ? 'Disable' : 'Enable'}
                        </Button>
                      </TableCell>
                    </TableRow>
                  )
                })}
              </TableBody>
            </Table>
          )}
          {updateRule.error && <div className="p-3 text-[11px] text-red-600 dark:text-red-300 border-t border-slate-200 dark:border-slate-800">{(updateRule.error as Error).message.includes('401') || (updateRule.error as Error).message.includes('403') ? 'Sign in with an authorized role to change rules.' : (updateRule.error as Error).message}</div>}
        </Panel>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-2 gap-4">
        <Panel title="Platform Integration Status" subtitle="Live module wiring and runtime status from real API routes.">
          {!user ? <EmptyBlock detail="Sign in to load platform integration status." /> : platform.isLoading ? <LoadingBlock /> : platform.error ? <ErrorBlock message={(platform.error as Error).message} onRetry={() => platform.refetch()} /> : (
            <div className="space-y-3 text-[11px]">
              <div className="grid grid-cols-2 gap-2">
                <div className="rounded-md border border-slate-200 dark:border-slate-800 p-2.5"><div className="text-slate-500">DB Dialect</div><div className="font-mono text-slate-800 dark:text-slate-200">{db.data?.dialect || '—'}</div></div>
                <div className="rounded-md border border-slate-200 dark:border-slate-800 p-2.5"><div className="text-slate-500">Graph Provider</div><div className="font-mono text-slate-800 dark:text-slate-200">{graph.data?.provider || '—'}</div></div>
                <div className="rounded-md border border-slate-200 dark:border-slate-800 p-2.5"><div className="text-slate-500">RAG Enabled</div><div className="font-mono text-slate-800 dark:text-slate-200">{String(rag.data?.enabled ?? '—')}</div></div>
                <div className="rounded-md border border-slate-200 dark:border-slate-800 p-2.5"><div className="text-slate-500">Cache Reachable</div><div className="font-mono text-slate-800 dark:text-slate-200">{String(platform.data?.cache?.reachable ?? '—')}</div></div>
              </div>
              <div className="rounded-md border border-slate-200 dark:border-slate-800 p-2.5">
                <div className="flex items-center gap-2 font-medium text-slate-800 dark:text-slate-200 mb-2"><Database size={14} /> Database Counts</div>
                <div className="grid grid-cols-3 gap-2">
                  {Object.entries((db.data?.counts || {}) as Record<string, number>).map(([k, v]) => (
                    <div key={k} className="rounded bg-slate-50 dark:bg-slate-900/40 px-2 py-1.5 border border-slate-200/70 dark:border-slate-800"><div className="text-[10px] text-slate-500">{k}</div><div className="font-mono text-slate-800 dark:text-slate-200">{v}</div></div>
                  ))}
                </div>
              </div>
              <div className="rounded-md border border-slate-200 dark:border-slate-800 p-2.5">
                <div className="flex items-center gap-2 font-medium text-slate-800 dark:text-slate-200 mb-2"><Workflow size={14} /> MCP + Agentic</div>
                <div className="text-slate-600 dark:text-slate-400">Tools: <span className="font-mono">{mcp.data?.tool_count ?? '—'}</span> · Resources: <span className="font-mono">{(mcp.data?.resources || []).length}</span> · Prompts: <span className="font-mono">{(mcp.data?.prompts || []).length}</span></div>
                <div className="mt-1 text-slate-600 dark:text-slate-400">Agent roles: <span className="font-mono">{(orchestration.data?.role_cards || []).map((r: any) => r.name).join(', ') || '—'}</span></div>
              </div>
            </div>
          )}
        </Panel>

        <Panel title="Safety & Integration Checks" subtitle="Run real guardrail and retrieval checks against backend services.">
          {!user ? <EmptyBlock detail="Sign in to run checks." /> : (
            <div className="space-y-3">
              <div>
                <div className="text-[11px] text-slate-500 mb-1">Guardrail check (harness)</div>
                <textarea value={guardrailText} onChange={(e) => setGuardrailText(e.target.value)} className="w-full min-h-[72px] rounded-md border border-slate-200 dark:border-slate-700 bg-white dark:bg-[#0a1220] p-2 text-[11px]" />
                <div className="mt-2 flex items-center gap-2">
                  <Button size="sm" className="h-8" onClick={() => guardrailMutation.mutate()} disabled={guardrailMutation.isPending}><Shield size={13} className="mr-1.5" />Run guardrail check</Button>
                  {guardrailResult && <StatusBadge status={guardrailResult.ok ? 'PASS' : 'BLOCKED'} />}
                </div>
                {guardrailResult && <pre className="mt-2 text-[10px] whitespace-pre-wrap rounded-md bg-slate-50 dark:bg-slate-900/50 border border-slate-200 dark:border-slate-800 p-2 text-slate-600 dark:text-slate-300">{JSON.stringify(guardrailResult, null, 2)}</pre>}
              </div>
              <div className="pt-2 border-t border-slate-200 dark:border-slate-800">
                <div className="text-[11px] text-slate-500 mb-1">Retrieval embedding probe</div>
                <Input value={embedText} onChange={(e) => setEmbedText(e.target.value)} className="h-9 bg-white dark:bg-[#0a1220]" />
                <div className="mt-2 flex items-center gap-2">
                  <Button size="sm" variant="outline" className="h-8" onClick={() => embedMutation.mutate()} disabled={embedMutation.isPending}>Generate embedding</Button>
                  {embedResult && <span className="text-[10px] text-slate-500 font-mono">{embedResult.provider} · dim {embedResult.dim}</span>}
                </div>
              </div>
              <div className="pt-2 border-t border-slate-200 dark:border-slate-800">
                <div className="text-[11px] text-slate-500 mb-1">Notification dry-run</div>
                <div className="flex items-center gap-2">
                  <Button size="sm" variant="outline" className="h-8" onClick={() => notifyMutation.mutate()} disabled={notifyMutation.isPending}>Build notification payload</Button>
                  {notifyMutation.data && <span className="text-[10px] text-slate-500">configured={String(notifyMutation.data?.configured?.webhook || notifyMutation.data?.configured?.slack || notifyMutation.data?.configured?.teams)}</span>}
                </div>
              </div>
            </div>
          )}
        </Panel>
      </div>

      <Panel title="Observability Summary" subtitle="Live platform observability payload (GET /api/platform/observability/summary).">
        {!user ? <EmptyBlock detail="Sign in to load observability summary." /> : observability.isLoading ? <LoadingBlock /> : observability.error ? <ErrorBlock message={(observability.error as Error).message} onRetry={() => observability.refetch()} /> : (
          <div className="grid grid-cols-2 md:grid-cols-3 xl:grid-cols-4 gap-2">
            {Object.entries((observability.data || {}) as Record<string, unknown>).map(([k, v]) => (
              <div key={k} className="rounded-md border border-slate-200 dark:border-slate-800 p-2.5 bg-slate-50/60 dark:bg-slate-900/30">
                <div className="text-[10px] text-slate-500">{k}</div>
                <div className="font-mono text-[11px] text-slate-800 dark:text-slate-200 break-words">{typeof v === 'object' ? JSON.stringify(v) : String(v)}</div>
              </div>
            ))}
            {Object.keys(observability.data || {}).length === 0 && <EmptyBlock detail="No observability data returned." />}
          </div>
        )}
      </Panel>

      <Panel title="Module Integration Map" subtitle="Every aml_engine module is exposed through API routes and/or MCP tooling.">
        {!user ? <EmptyBlock detail="Sign in to load module map." /> : platform.isLoading ? <LoadingBlock /> : (
          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-2">
            {moduleEntries.map(([name, items]) => (
              <div key={name} className="rounded-md border border-slate-200 dark:border-slate-800 p-2.5 bg-slate-50/60 dark:bg-slate-900/30">
                <div className="text-[11px] font-semibold text-slate-800 dark:text-slate-200">{name}</div>
                <div className="mt-1 text-[10px] text-slate-500 leading-relaxed">{(items as string[]).join(', ')}</div>
              </div>
            ))}
          </div>
        )}
        {schemas.data && <div className="mt-3 text-[10px] text-slate-500">Entity schemas loaded: company({(schemas.data.company_fields||[]).length}) · transaction({(schemas.data.transaction_fields||[]).length}) · validation({(schemas.data.transaction_validation_schema||[]).length})</div>}
      </Panel>

      <div className="grid grid-cols-1 xl:grid-cols-12 gap-4">
        <Panel title="EDD Actions" subtitle="Enhanced due diligence restrictions: request, approve, execute (role-gated on the backend)." className="xl:col-span-7">
          {!user ? <EmptyBlock detail="Sign in to manage EDD actions." /> : (
            <div className="space-y-3">
              {eddSummaryQ.data && (
                <div className="flex flex-wrap gap-2 text-[10px]">
                  <span className="rounded border border-slate-200 dark:border-slate-700 px-2 py-1">Total: <span className="font-mono">{eddSummaryQ.data.total}</span></span>
                  {Object.entries(eddSummaryQ.data.by_status || {}).map(([k, v]) => (
                    <span key={k} className="rounded border border-slate-200 dark:border-slate-700 px-2 py-1">{k}: <span className="font-mono">{v}</span></span>
                  ))}
                </div>
              )}
              <div className="grid grid-cols-1 md:grid-cols-4 gap-2">
                <Input value={eddAccount} onChange={(e) => setEddAccount(e.target.value)} placeholder="Account ID" className="h-9 bg-white dark:bg-[#0a1220]" />
                <select value={eddAction} onChange={(e) => setEddAction(e.target.value as 'RESTRICT' | 'BLOCK' | 'CLOSE' | 'LIFT')} className="h-9 rounded-md border border-slate-200 dark:border-slate-700 bg-white dark:bg-[#0a1220] px-3 text-sm">
                  <option>RESTRICT</option><option>BLOCK</option><option>CLOSE</option><option>LIFT</option>
                </select>
                <Input value={eddReason} onChange={(e) => setEddReason(e.target.value)} placeholder="Reason" className="h-9 bg-white dark:bg-[#0a1220]" />
                <Button size="sm" className="h-9" disabled={!eddAccount.trim() || !eddReason.trim() || requestEdd.isPending} onClick={() => requestEdd.mutate()}>Request EDD action</Button>
              </div>
              {requestEdd.error && <div className="text-[11px] text-red-600 dark:text-red-300">{(requestEdd.error as Error).message}</div>}
              {eddListQ.isLoading ? <LoadingBlock /> : !(eddListQ.data || []).length ? <div className="text-[11px] text-slate-500">No EDD actions recorded.</div> : (
                <div className="rounded-lg border border-slate-200 dark:border-slate-700 overflow-hidden">
                  <Table>
                    <TableHeader><TableRow className="border-slate-200 dark:border-slate-800 hover:bg-transparent"><TableHead className="text-[10px]">ID</TableHead><TableHead className="text-[10px]">Account</TableHead><TableHead className="text-[10px]">Action</TableHead><TableHead className="text-[10px]">Status</TableHead><TableHead className="text-[10px]">Requested By</TableHead><TableHead className="text-[10px]">Controls</TableHead></TableRow></TableHeader>
                    <TableBody>
                      {(eddListQ.data || []).slice(0, 10).map((r) => (
                        <TableRow key={r.id} className="border-slate-200/80 dark:border-slate-800/80">
                          <TableCell className="font-mono text-[11px]">{r.id}</TableCell>
                          <TableCell className="font-mono text-[11px]">{r.account_id}</TableCell>
                          <TableCell className="text-[11px]">{r.action}</TableCell>
                          <TableCell><StatusBadge status={r.status} /></TableCell>
                          <TableCell className="text-[11px] text-slate-500">{r.requested_by || '—'}</TableCell>
                          <TableCell>
                            <div className="flex gap-1">
                              <Button size="sm" variant="outline" className="h-6 text-[9px] px-1.5" disabled={r.status !== 'PENDING' || approveEdd.isPending} onClick={() => approveEdd.mutate(r.id)}>Approve</Button>
                              <Button size="sm" variant="outline" className="h-6 text-[9px] px-1.5" disabled={r.status !== 'APPROVED' || executeEdd.isPending} onClick={() => executeEdd.mutate(r.id)}>Execute</Button>
                            </div>
                          </TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                </div>
              )}
            </div>
          )}
        </Panel>

        <Panel title="Evaluation & Assistant" subtitle="Detection evaluation datasets (/evaluation/*) and assistant service status." className="xl:col-span-5">
          {!user ? <EmptyBlock detail="Sign in to load evaluation and assistant status." /> : (
            <div className="space-y-3">
              <div className="grid grid-cols-3 gap-2 text-[11px]">
                <div className="rounded-md border border-slate-200 dark:border-slate-800 p-2.5"><div className="text-slate-500">Assistant Status</div><div className="font-mono text-slate-800 dark:text-slate-200">{assistantCtxQ.data?.status || '—'}</div></div>
                <div className="rounded-md border border-slate-200 dark:border-slate-800 p-2.5"><div className="text-slate-500">LLM Enabled</div><div className="font-mono text-slate-800 dark:text-slate-200">{String(assistantCtxQ.data?.llm_enabled ?? '—')}</div></div>
                <div className="rounded-md border border-slate-200 dark:border-slate-800 p-2.5"><div className="text-slate-500">RAG Enabled</div><div className="font-mono text-slate-800 dark:text-slate-200">{String(assistantCtxQ.data?.rag_enabled ?? '—')}</div></div>
              </div>
              {evalDatasetsQ.isLoading ? <LoadingBlock /> : !(evalDatasetsQ.data?.datasets || []).length ? <div className="text-[11px] text-slate-500">No evaluation datasets available.</div> : (
                <div className="space-y-2">
                  {(evalDatasetsQ.data?.datasets || []).map((d) => (
                    <div key={d.name} className="flex items-center justify-between gap-2 rounded-md border border-slate-200 dark:border-slate-800 px-2.5 py-2">
                      <div className="min-w-0"><div className="text-[11px] font-medium text-slate-800 dark:text-slate-200 truncate">{d.name}</div><div className="text-[10px] font-mono text-slate-500 truncate">{d.path}</div></div>
                      <div className="flex gap-1 shrink-0">
                        <Button size="sm" variant="outline" className="h-7 text-[10px]" disabled={runEval.isPending} onClick={() => runEval.mutate(d.name)}>Run</Button>
                        <Button size="sm" variant="outline" className="h-7 text-[10px]" disabled={evalMetrics.isPending} onClick={() => evalMetrics.mutate(d.name)}>Metrics</Button>
                      </div>
                    </div>
                  ))}
                </div>
              )}
              {evalResult && <pre className="text-[10px] whitespace-pre-wrap rounded-md bg-slate-50 dark:bg-slate-900/50 border border-slate-200 dark:border-slate-800 p-2 text-slate-600 dark:text-slate-300 max-h-[260px] overflow-auto">{JSON.stringify(evalResult, null, 2)}</pre>}
            </div>
          )}
        </Panel>
      </div>

      <Panel title="Recent System Audit" subtitle="Recent audited actions across the platform." contentClassName="p-0">
        {audit.isLoading ? <LoadingBlock /> : audit.error ? <ErrorBlock message={(audit.error as Error).message} onRetry={() => audit.refetch()} /> : !(audit.data || []).length ? <EmptyBlock detail="No audit events found." /> : (
          <Table>
            <TableHeader><TableRow className="border-slate-200 dark:border-slate-800 hover:bg-transparent"><TableHead className="text-[10px]">Time</TableHead><TableHead className="text-[10px]">Actor</TableHead><TableHead className="text-[10px]">Action</TableHead><TableHead className="text-[10px]">Case</TableHead><TableHead className="text-[10px]">Detail</TableHead></TableRow></TableHeader>
            <TableBody>
              {(audit.data || []).map((a) => (
                <TableRow key={a.id} className="border-slate-200/80 dark:border-slate-800/80">
                  <TableCell className="text-[10px] text-slate-500 whitespace-nowrap">{fmtDate(a.created_at)}</TableCell>
                  <TableCell className="text-[11px]">{a.actor}</TableCell>
                  <TableCell className="font-mono text-[10px] text-cyan-700 dark:text-cyan-300">{a.action}</TableCell>
                  <TableCell className="font-mono text-[10px] text-slate-500">{a.case_id || '—'}</TableCell>
                  <TableCell className="text-[10px] text-slate-500 max-w-[420px] truncate">{JSON.stringify(a.detail || {})}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        )}
      </Panel>
    </div>
  )
}
