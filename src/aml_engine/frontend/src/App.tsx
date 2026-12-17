import { lazy, Suspense, useEffect, useMemo, useState } from 'react'
import {
  Bell, ChevronLeft, ChevronRight, FileSearch, Landmark, LayoutDashboard, LogOut, Moon, Network,
  Radar, Search, Settings2, Shield, Sun, Siren, Users, Workflow, FolderLock, Scale,
} from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { cn } from '@/lib/utils'
import { amlApi } from '@/services/amlApi'
import { useUIStore } from '@/stores/uiStore'
import { useSessionStore } from '@/stores/sessionStore'
const OverviewPage = lazy(() => import('./pages/dashboard/OverviewPage'))
const TransactionsPage = lazy(() => import('./pages/dashboard/TransactionsPage'))
const AlertsPage = lazy(() => import('./pages/dashboard/AlertsPage'))
const EntitiesPage = lazy(() => import('./pages/dashboard/EntitiesPage'))
const CasesPage = lazy(() => import('./pages/dashboard/CasesPage'))
const NetworkPage = lazy(() => import('./pages/dashboard/NetworkPage'))
const EvidencePage = lazy(() => import('./pages/dashboard/EvidencePage'))
const StrPage = lazy(() => import('./pages/dashboard/StrPage'))
const AdminPage = lazy(() => import('./pages/dashboard/AdminPage'))
const RiskIntelligencePage = lazy(() => import('./pages/dashboard/RiskIntelligencePage'))

const navItems = [
  { key: 'overview', label: 'Overview', icon: LayoutDashboard, desc: 'Executive monitoring' },
  { key: 'transactions', label: 'Transactions', icon: Landmark, desc: 'Monitoring & search' },
  { key: 'alerts', label: 'Alerts & Detection', icon: Siren, desc: 'Rule-driven alerts' },
  { key: 'entities', label: 'Entity Intelligence', icon: Users, desc: 'Profiles & risk' },
  { key: 'cases', label: 'Investigations', icon: Workflow, desc: 'Cases & decisions' },
  { key: 'network', label: 'Fund Flow Network', icon: Network, desc: 'Graph exploration' },
  { key: 'risk', label: 'Risk Intelligence', icon: Radar, desc: 'Indicators & aggregates' },
  { key: 'evidence', label: 'Evidence & Documents', icon: FolderLock, desc: 'Repository & search' },
  { key: 'str', label: 'STR Reporting', icon: FileSearch, desc: 'Drafts & filings' },
  { key: 'admin', label: 'System & Admin', icon: Settings2, desc: 'Rules, users, ops' },
] as const

export type NavKey = (typeof navItems)[number]['key']

function useHashNav(): [NavKey, (k: NavKey) => void] {
  const read = (): NavKey => {
    const raw = (window.location.hash || '').replace('#/', '').replace('#', '') as NavKey
    return navItems.some((n) => n.key === raw) ? raw : 'overview'
  }
  const [nav, setNav] = useState<NavKey>(read)
  useEffect(() => {
    const onHash = () => setNav(read())
    window.addEventListener('hashchange', onHash)
    return () => window.removeEventListener('hashchange', onHash)
  }, [])
  const set = (k: NavKey) => { window.location.hash = `/${k}`; setNav(k) }
  return [nav, set]
}

export default function App() {
  const [active, setActive] = useHashNav()
  const [globalQuery, setGlobalQuery] = useState('')
  const [selectedEntityId, setSelectedEntityId] = useState<string | null>(null)
  const [selectedCaseId, setSelectedCaseId] = useState<string | null>(null)
  const [scanStatus, setScanStatus] = useState<'idle' | 'running' | 'done' | 'error'>('idle')
  const [notice, setNotice] = useState<string | null>(null)
  const { theme, toggleTheme, sidebarCollapsed, toggleSidebar, setTheme } = useUIStore()
  const { user, setUser, clear } = useSessionStore()

  useEffect(() => {
    const root = document.documentElement
    root.classList.toggle('dark', theme === 'dark')
    root.classList.toggle('light', theme !== 'dark')
    root.style.colorScheme = theme
  }, [theme])

  useEffect(() => {
    amlApi.me().then((me) => { if (me) { setUser(me as any); if (me.theme_preference === 'light' || me.theme_preference === 'dark') setTheme(me.theme_preference) } }).catch(() => {})
  }, [])

  const openEntity = (entityId: string) => { setSelectedEntityId(entityId); setActive('entities') }
  const openCase = (caseId: string) => { setSelectedCaseId(caseId); setActive('cases') }

  const runScan = async () => {
    setScanStatus('running'); setNotice(null)
    try { await amlApi.jobs.runPipeline(); setScanStatus('done'); setNotice('Pipeline run completed/queued. Refresh data views for updated results.'); window.setTimeout(() => setScanStatus('idle'), 2500) }
    catch (e: any) { setScanStatus('error'); setNotice(e?.message || 'Pipeline run failed. Sign in may be required.') }
  }

  const logout = async () => { try { await amlApi.logout() } catch {} clear(); setActive('overview') }

  const page = useMemo(() => {
    const common = { query: globalQuery, selectedEntityId, setSelectedEntityId, selectedCaseId, setSelectedCaseId, onOpenEntity: openEntity, onOpenCase: openCase, navigate: setActive }
    switch (active) {
      case 'overview': return <OverviewPage {...common} />
      case 'transactions': return <TransactionsPage {...common} />
      case 'alerts': return <AlertsPage {...common} />
      case 'entities': return <EntitiesPage {...common} />
      case 'cases': return <CasesPage {...common} />
      case 'network': return <NetworkPage {...common} />
      case 'risk': return <RiskIntelligencePage {...common} />
      case 'evidence': return <EvidencePage {...common} />
      case 'str': return <StrPage {...common} />
      case 'admin': return <AdminPage {...common} />
      default: return <OverviewPage {...common} />
    }
  }, [active, globalQuery, selectedEntityId, selectedCaseId])

  return (
    <div className={cn('min-h-screen xl:h-screen w-full overflow-x-hidden xl:overflow-hidden flex bg-slate-100 text-slate-900 dark:bg-[#0a0f1c] dark:text-slate-100')}>
      <aside className={cn('hidden lg:flex shrink-0 border-r border-slate-200 dark:border-slate-800/80 bg-white/90 dark:bg-[#0b1220]/95 backdrop-blur flex-col transition-[width] duration-200', sidebarCollapsed ? 'w-[72px]' : 'w-[260px]')}>
        <div className="h-16 px-3 flex items-center justify-between border-b border-slate-200 dark:border-slate-800/80">
          <button className="flex items-center gap-2 min-w-0" onClick={() => setActive('overview')}>
            <div className="h-9 w-9 rounded-lg bg-cyan-500/12 border border-cyan-500/30 flex items-center justify-center shadow-[0_0_18px_rgba(34,211,238,0.15)] shrink-0">
              <Shield size={17} className="text-cyan-700 dark:text-cyan-300" />
            </div>
            {!sidebarCollapsed && (
              <div className="leading-none text-left min-w-0">
                <div className="text-sm font-bold tracking-[0.14em] text-cyan-800 dark:text-cyan-200 truncate">AML WORKBENCH</div>
                <div className="text-[9px] tracking-[0.16em] text-slate-500 dark:text-slate-400 mt-1 truncate">TRANSACTION INTELLIGENCE</div>
              </div>
            )}
          </button>
          <button onClick={toggleSidebar} className="h-8 w-8 rounded-md border border-slate-200 dark:border-slate-700 text-slate-500 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 flex items-center justify-center" aria-label="Toggle sidebar">
            {sidebarCollapsed ? <ChevronRight size={14} /> : <ChevronLeft size={14} />}
          </button>
        </div>
        <nav className="flex-1 p-2 space-y-1 overflow-auto">
          {navItems.map((item) => {
            const Icon = item.icon
            const activeItem = active === item.key
            return (
              <button key={item.key} onClick={() => setActive(item.key)} title={item.label}
                className={cn('w-full flex items-center gap-3 rounded-lg px-3 py-2.5 text-left transition-colors border', activeItem ? 'bg-cyan-500/10 text-cyan-900 dark:text-cyan-100 border-cyan-500/30' : 'text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800/70 border-transparent')}>
                <Icon size={16} className={cn('shrink-0', activeItem ? 'text-cyan-700 dark:text-cyan-300' : 'text-slate-500 dark:text-slate-400')} />
                {!sidebarCollapsed && <div className="min-w-0"><div className="text-[12px] font-medium truncate">{item.label}</div><div className="text-[10px] text-slate-500 dark:text-slate-400 truncate">{item.desc}</div></div>}
              </button>
            )
          })}
        </nav>
        <div className="p-3 border-t border-slate-200 dark:border-slate-800/80">
          {!sidebarCollapsed ? (
            <div className="rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-900/40 p-3">
              <div className="text-[10px] uppercase tracking-wide text-slate-500 dark:text-slate-400">Signed in</div>
              <div className="mt-1 text-sm font-medium truncate">{user?.display_name || user?.username || 'Analyst session'}</div>
              <div className="mt-0.5 text-[11px] text-slate-500 dark:text-slate-400 truncate">{user?.roles?.join(', ') || 'Sign in for protected actions'}</div>
            </div>
          ) : <div className="h-10 rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-900/40 flex items-center justify-center text-slate-500"><Scale size={16} /></div>}
        </div>
      </aside>

      <div className="flex-1 min-w-0 flex flex-col">
        <header className="shrink-0 border-b border-slate-200 dark:border-slate-800/80 bg-white/85 dark:bg-[#0b1220]/95 backdrop-blur">
          <div className="px-3 sm:px-4 py-2.5 flex flex-col gap-3 xl:flex-row xl:items-center xl:gap-4">
            <div className="flex items-center justify-between gap-3 min-w-0">
              <div className="flex items-center gap-2 min-w-0 lg:hidden">
                <div className="h-8 w-8 rounded bg-cyan-500/12 border border-cyan-500/30 flex items-center justify-center"><Shield size={15} className="text-cyan-700 dark:text-cyan-300" /></div>
                <div className="min-w-0"><div className="text-sm font-bold tracking-[0.12em] text-cyan-800 dark:text-cyan-200 truncate">AML WORKBENCH</div></div>
              </div>
              <div className="hidden sm:block min-w-0">
                <div className="text-sm font-semibold text-slate-900 dark:text-slate-100 truncate">{navItems.find((n) => n.key === active)?.label}</div>
                <div className="text-[11px] text-slate-500 dark:text-slate-400 truncate">Human-in-the-loop AML monitoring. Automated findings require analyst review.</div>
              </div>
              <div className="flex xl:hidden items-center gap-2">
                <button onClick={toggleTheme} className="h-8 w-8 rounded-md border border-slate-200 dark:border-slate-700 bg-white dark:bg-[#0a1220] flex items-center justify-center text-slate-600 dark:text-slate-300">{theme === 'dark' ? <Sun size={14} /> : <Moon size={14} />}</button>
                <button className="h-8 w-8 rounded-md border border-slate-200 dark:border-slate-700 bg-white dark:bg-[#0a1220] flex items-center justify-center text-slate-600 dark:text-slate-300" onClick={() => setActive('alerts')} aria-label="Open alerts"><Bell size={14} /></button>
              </div>
            </div>

            <nav className="flex lg:hidden items-center gap-1 overflow-x-auto [scrollbar-width:none] [&::-webkit-scrollbar]:hidden min-w-0">
              {navItems.map((item) => (
                <button key={item.key} onClick={() => setActive(item.key)}
                  className={cn('px-3 py-1.5 text-[11px] rounded-md transition-colors whitespace-nowrap shrink-0 border', active === item.key ? 'bg-cyan-500/10 text-cyan-900 dark:text-cyan-200 border-cyan-500/30' : 'text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800/60 border-transparent')}>
                  {item.label}
                </button>
              ))}
            </nav>

            <div className="flex flex-col sm:flex-row xl:ml-auto items-stretch sm:items-center gap-2 min-w-0">
              <div className="relative min-w-0 sm:w-72 xl:w-80">
                <Search size={14} className="absolute left-2.5 top-2.5 text-slate-400" />
                <Input value={globalQuery} onChange={(e) => setGlobalQuery(e.target.value)} placeholder="Search entity, account, case, alert..." className="w-full h-9 pl-8 bg-white dark:bg-[#0a1220] border-slate-200 dark:border-slate-700 text-xs" />
              </div>
              <div className="flex items-center gap-2">
                <Button variant="outline" className="h-9 text-[11px] border-slate-200 dark:border-slate-700 bg-white dark:bg-transparent" onClick={() => setActive('admin')}>
                  <Settings2 size={13} className="mr-1.5" /> Workspace
                </Button>
                <Button className="h-9 text-[11px] bg-cyan-600 text-white hover:bg-cyan-500 dark:bg-cyan-500 dark:text-[#041018] dark:hover:bg-cyan-400 font-semibold" onClick={runScan} disabled={scanStatus === 'running'}>
                  <Radar size={13} className={cn('mr-1.5', scanStatus === 'running' && 'animate-spin')} />
                  {scanStatus === 'running' ? 'Running Scan...' : scanStatus === 'done' ? 'Scan Queued' : 'Run Risk Scan'}
                </Button>
                <button onClick={toggleTheme} className="hidden xl:flex h-9 w-9 rounded-md border border-slate-200 dark:border-slate-700 bg-white dark:bg-[#0a1220] items-center justify-center text-slate-600 dark:text-slate-300 hover:bg-slate-50 dark:hover:bg-slate-800" aria-label="Toggle theme">
                  {theme === 'dark' ? <Sun size={14} /> : <Moon size={14} />}
                </button>
                <button className="hidden xl:flex relative h-9 w-9 rounded-md border border-slate-200 dark:border-slate-700 bg-white dark:bg-[#0a1220] items-center justify-center text-slate-600 dark:text-slate-300 hover:bg-slate-50 dark:hover:bg-slate-800" onClick={() => setActive('alerts')} aria-label="Open alerts">
                  <Bell size={14} />
                  <span className="absolute -top-1 -right-1 h-4 min-w-4 px-1 rounded-full bg-red-500 text-[9px] leading-4 text-white text-center">!</span>
                </button>
                {user ? (
                  <button onClick={logout} className="hidden xl:flex h-9 px-3 rounded-md border border-slate-200 dark:border-slate-700 bg-white dark:bg-[#0a1220] items-center gap-1.5 text-[11px] text-slate-600 dark:text-slate-300 hover:bg-slate-50 dark:hover:bg-slate-800">
                    <LogOut size={13} /> Sign out
                  </button>
                ) : (
                  <button onClick={() => setActive('admin')} className="hidden xl:flex h-9 px-3 rounded-md border border-cyan-500/30 bg-cyan-500/10 items-center gap-1.5 text-[11px] text-cyan-800 dark:text-cyan-200 hover:bg-cyan-500/15">
                    <Shield size={13} /> Sign in
                  </button>
                )}
              </div>
            </div>
          </div>
          {notice ? <div className="px-4 py-2 text-[11px] border-t border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-900/50 text-slate-600 dark:text-slate-300">{notice}</div> : null}
        </header>

        <main className="flex-1 min-h-0 overflow-auto"><Suspense fallback={<div className="p-6 text-sm text-slate-500">Loading workspace…</div>}>{page}</Suspense></main>
      </div>
    </div>
  )
}
