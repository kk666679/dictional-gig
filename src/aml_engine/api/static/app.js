/* ============================================
   AML Intelligence Dashboard
   Vanilla JS - modular, no build step
   ============================================ */
(() => {
  'use strict';

  // ---------- Utilities ----------
  const $ = (s, ctx = document) => ctx.querySelector(s);
  const $$ = (s, ctx = document) => Array.from(ctx.querySelectorAll(s));
  const esc = (str) => String(str ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');

  const fmtNumber = (n) => {
    const num = Number(n || 0);
    return num.toLocaleString(undefined, { maximumFractionDigits: 0 });
  };
  const fmtMoney = (n, currency = 'MYR') => {
    const num = Number(n || 0);
    return `${currency} ${num.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
  };
  const fmtCompact = (n) => {
    const num = Number(n || 0);
    if (Math.abs(num) >= 1_000_000) return `${(num / 1_000_000).toFixed(1)}M`;
    if (Math.abs(num) >= 1_000) return `${(num / 1_000).toFixed(1)}K`;
    return `${num.toFixed(0)}`;
  };
  const fmtDate = (iso) => {
    if (!iso) return '—';
    const d = new Date(iso);
    if (Number.isNaN(d.getTime())) return String(iso);
    return d.toLocaleString(undefined, { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' });
  };
  const fmtDay = (iso) => {
    if (!iso) return '—';
    const d = new Date(iso);
    if (Number.isNaN(d.getTime())) return String(iso);
    return d.toLocaleDateString(undefined, { month: 'short', day: 'numeric', year: 'numeric' });
  };
  const relTime = (iso) => {
    if (!iso) return '';
    const d = new Date(iso);
    if (Number.isNaN(d.getTime())) return '';
    const diff = Date.now() - d.getTime();
    const mins = Math.round(diff / 60000);
    if (mins < 1) return 'just now';
    if (mins < 60) return `${mins}m ago`;
    const hrs = Math.round(mins / 60);
    if (hrs < 24) return `${hrs}h ago`;
    const days = Math.round(hrs / 24);
    return `${days}d ago`;
  };
  const debounce = (fn, ms = 250) => {
    let t;
    return (...args) => { clearTimeout(t); t = setTimeout(() => fn(...args), ms); };
  };
  const uid = () => Math.random().toString(36).slice(2, 9);

  // ---------- Storage / Session ----------
  const TOKEN_KEY = 'aml_token';
  const LEGACY_TOKEN_KEY = 'aml-token';
  const USER_KEY = 'aml_user';
  const REMEMBER_KEY = 'aml_remember';
  const PREFS_KEY = 'aml_prefs';

  const store = {
    getToken() {
      return localStorage.getItem(TOKEN_KEY) || sessionStorage.getItem(TOKEN_KEY) || localStorage.getItem(LEGACY_TOKEN_KEY) || '';
    },
    setSession(token, user, remember) {
      const primary = remember ? localStorage : sessionStorage;
      const secondary = remember ? sessionStorage : localStorage;
      secondary.removeItem(TOKEN_KEY);
      secondary.removeItem(USER_KEY);
      localStorage.removeItem(LEGACY_TOKEN_KEY); // legacy cleanup
      primary.setItem(TOKEN_KEY, token);
      primary.setItem(USER_KEY, JSON.stringify(user || {}));
      localStorage.setItem(REMEMBER_KEY, remember ? '1' : '0');
    },
    clearSession() {
      [localStorage, sessionStorage].forEach(s => {
        s.removeItem(TOKEN_KEY);
        s.removeItem(USER_KEY);
        s.removeItem(LEGACY_TOKEN_KEY);
      });
    },
    getRemember() { return localStorage.getItem(REMEMBER_KEY) === '1'; },
    getCachedUser() {
      const raw = localStorage.getItem(USER_KEY) || sessionStorage.getItem(USER_KEY);
      try { return raw ? JSON.parse(raw) : null; } catch { return null; }
    },
    getPrefs() {
      try { return JSON.parse(localStorage.getItem(PREFS_KEY) || '{}'); } catch { return {}; }
    },
    setPrefs(prefs) {
      localStorage.setItem(PREFS_KEY, JSON.stringify(prefs || {}));
    }
  };

  // ---------- State ----------
  const state = {
    user: null,
    route: 'dashboard',
    summary: null,
    trends: null,
    risk: null,
    graph: null,
    topEntities: [],
    alerts: [],
    cases: [],
    transactions: [],
    mules: [],
    structs: [],
    funnel: null,
    edd: null,
    eddActions: [],
    strFilings: [],
    queueTab: 'edd',
    selectedCaseId: null,
    caseAudit: [],
    intelConfig: null,
    charts: {},
    refreshTimer: null,
    sse: null,
    notifications: [],
    unreadNotifs: 0,
    prefs: {
      theme: 'system',
      compactSidebar: false,
      liveRefresh: true,
      ...store.getPrefs(),
    },
  };

  // ---------- API ----------
  async function apiFetch(path, options = {}) {
    const token = store.getToken();
    const headers = {
      ...(options.body instanceof FormData ? {} : { 'Content-Type': 'application/json' }),
      ...(options.headers || {}),
    };
    if (token) headers.Authorization = `Bearer ${token}`;
    const res = await fetch(path, { ...options, headers });
    if (res.status === 401) {
      handleUnauthorized();
      throw new Error('Unauthorized');
    }
    const contentType = res.headers.get('content-type') || '';
    const isJson = contentType.includes('application/json');
    const payload = isJson ? await res.json().catch(() => null) : await res.text().catch(() => '');
    if (!res.ok) {
      const detail = payload && typeof payload === 'object' ? (payload.detail || payload.message) : payload;
      throw new Error(detail || `Request failed (${res.status})`);
    }
    return payload;
  }

  const API = {
    login: (body) => apiFetch('/auth/login', { method: 'POST', body: JSON.stringify(body) }),
    bootstrap: (body) => apiFetch('/auth/bootstrap', { method: 'POST', body: JSON.stringify(body) }),
    me: () => apiFetch('/auth/me'),
    updateMe: (body) => apiFetch('/auth/me', { method: 'PATCH', body: JSON.stringify(body) }),
    changePassword: (body) => apiFetch('/auth/change-password', { method: 'POST', body: JSON.stringify(body) }),
    users: () => apiFetch('/auth/users'),
    summary: () => apiFetch('/api/dashboard/summary'),
    trends: () => apiFetch('/api/dashboard/trends?days=30'),
    risk: () => apiFetch('/api/dashboard/risk-distribution'),
    top: () => apiFetch('/api/dashboard/top-entities?limit=10'),
    alerts: () => apiFetch('/api/dashboard/recent-alerts?limit=25'),
    insights: () => apiFetch('/api/dashboard/insights'),
    graph: () => apiFetch('/api/dashboard/flow-graph'),
    entity: (id) => apiFetch(`/api/dashboard/entity/${encodeURIComponent(id)}`),
    cases: () => apiFetch('/investigations'),
    caseAudit: (caseId) => apiFetch(`/investigations/${encodeURIComponent(caseId)}/audit`).catch(() => []),
    transactions: () => apiFetch('/transactions'),
    mules: () => apiFetch('/api/dashboard/mule-map').catch(() => []),
    structs: () => apiFetch('/api/dashboard/structuring-timeline').catch(() => []),
    funnel: () => apiFetch('/api/dashboard/str-funnel').catch(() => ({})),
    edd: () => apiFetch('/api/dashboard/edd-summary').catch(() => ({})),
    eddList: () => apiFetch('/api/edd').catch(() => []),
    eddApprove: (id) => apiFetch(`/api/edd/${id}/approve`, { method: 'POST' }),
    eddExecute: (id) => apiFetch(`/api/edd/${id}/execute`, { method: 'POST' }),
    strList: () => apiFetch('/api/str').catch(() => []),
    strSubmit: (id, body) => apiFetch(`/api/str/${id}/submit`, { method: 'POST', body: JSON.stringify(body) }),
    strAcknowledge: (id) => apiFetch(`/api/str/${id}/acknowledge`, { method: 'POST' }),
    strOutcome: (id, body) => apiFetch(`/api/str/${id}/outcome`, { method: 'POST', body: JSON.stringify(body) }),
    intelConfig: () => apiFetch('/api/intelligence/config/status').catch(() => null),
    piiScan: (body) => apiFetch('/api/intelligence/pii/scan', { method: 'POST', body: JSON.stringify(body) }),
    triage: (id, body) => apiFetch(`/alerts/${id}/triage`, { method: 'POST', body: JSON.stringify(body) }),
    strDraft: (caseId) => apiFetch(`/investigations/${encodeURIComponent(caseId)}/str`),
    assistantContext: () => apiFetch('/api/assistant/context'),
    assistantAsk: (body) => apiFetch('/api/assistant/ask', { method: 'POST', body: JSON.stringify(body) }),
    ragStatus: () => apiFetch('/rag/status').catch(() => null),
    ragIngestText: (body) => apiFetch('/rag/ingest/text', { method: 'POST', body: JSON.stringify(body) }),
    ragQuery: (body) => apiFetch('/rag/query', { method: 'POST', body: JSON.stringify(body) }),
    evidenceSearch: (caseId, q, k=5) => apiFetch(`/evidence/${encodeURIComponent(caseId)}/search?q=${encodeURIComponent(q)}&k=${encodeURIComponent(k)}`),
    audit: (limit=100, caseId='') => apiFetch(`/api/audit?limit=${encodeURIComponent(limit)}${caseId ? `&case_id=${encodeURIComponent(caseId)}` : ''}`).catch(() => []),
    rules: () => apiFetch('/rules').catch(() => ({ rules: {} })),
    rulePatch: (id, body) => apiFetch(`/rules/${encodeURIComponent(id)}`, { method: 'PATCH', body: JSON.stringify(body) }),
    agents: () => apiFetch('/agents').catch(() => []),
    agentSkills: () => apiFetch('/agents/skills').catch(() => []),
    runAgent: (name, body) => apiFetch(`/agents/run/${encodeURIComponent(name)}`, { method: 'POST', body: JSON.stringify(body) }),
    mcpStatus: () => apiFetch('/mcp/status').catch(() => null),
    graphStatus: () => apiFetch('/graph/status').catch(() => null),
    health: () => apiFetch('/health').catch(() => null),
    intelligence: () => apiFetch('/api/intelligence?limit=100').catch(() => []),
  };
  // ---------- Theme ----------
  function getSystemTheme() {
    return window.matchMedia && window.matchMedia('(prefers-color-scheme: light)').matches ? 'light' : 'dark';
  }
  function applyTheme(themePref) {
    const pref = ['light', 'dark', 'system'].includes(themePref) ? themePref : 'system';
    const resolved = pref === 'system' ? getSystemTheme() : pref;
    document.documentElement.setAttribute('data-theme', resolved);
    state.prefs.theme = pref;
    $$('#theme-segmented .segmented-btn').forEach(btn => {
      btn.classList.toggle('active', btn.dataset.themeChoice === pref);
    });
  }
  function cycleTheme() {
    const next = state.prefs.theme === 'dark' ? 'light' : state.prefs.theme === 'light' ? 'system' : 'dark';
    applyTheme(next);
    persistPrefs();
  }

  function applyPrefs() {
    applyTheme(state.prefs.theme);
    document.body.classList.toggle('sidebar-collapsed', !!state.prefs.compactSidebar);
    const compact = $('#pref-compact-sidebar');
    if (compact) compact.checked = !!state.prefs.compactSidebar;
    const live = $('#pref-live-refresh');
    if (live) live.checked = state.prefs.liveRefresh !== false;
  }
  function persistPrefs() {
    store.setPrefs({
      theme: state.prefs.theme,
      compactSidebar: !!state.prefs.compactSidebar,
      liveRefresh: state.prefs.liveRefresh !== false,
    });
  }

  // ---------- Toast ----------
  function showToast({ title, message = '', kind = 'info', timeout = 3200 }) {
    const root = $('#toast-root');
    if (!root) return;
    const el = document.createElement('div');
    el.className = `toast ${kind}`;
    el.innerHTML = `
      <div class="toast-icon">${kind === 'success' ? '✓' : kind === 'error' ? '!' : kind === 'warn' ? '!' : 'i'}</div>
      <div class="toast-body">
        <div class="toast-title">${esc(title || 'Notice')}</div>
        ${message ? `<div class="toast-msg">${esc(message)}</div>` : ''}
      </div>
    `;
    root.appendChild(el);
    setTimeout(() => {
      el.style.opacity = '0';
      el.style.transform = 'translateY(6px)';
      setTimeout(() => el.remove(), 180);
    }, timeout);
  }

  // ---------- Navigation / Shell ----------
  const routeMeta = {
    dashboard: { title: 'Dashboard', eyebrow: 'Intelligence Overview', subtitle: 'Monitor transactions, alerts, compliance actions, and risk in real time.' },
    analytics: { title: 'Analytics', eyebrow: 'Risk & Network Intelligence', subtitle: 'Explore network relationships, trends, and risk signals.' },
    assistant: { title: 'AI Assistant', eyebrow: 'AI Intelligence', subtitle: 'Ask grounded AML questions using authorized platform data and case evidence.' },
    reports: { title: 'Cases & Reports', eyebrow: 'Investigations', subtitle: 'Track cases, STR/EDD actions, and live alert handling.' },
    evidence: { title: 'Evidence & RAG', eyebrow: 'Knowledge & Evidence', subtitle: 'Search case evidence and ingest documents through the existing RAG pipeline.' },
    agents: { title: 'Agents & Rules', eyebrow: 'Operations', subtitle: 'Run approved agent workflows and review detection rule configuration.' },
    users: { title: 'Users & Audit', eyebrow: 'Access & Governance', subtitle: 'Review account access, roles, and audit activity.' },
    settings: { title: 'Settings', eyebrow: 'Workspace', subtitle: 'Manage your profile, security, and preferences.' },
  };

  function setRoute(route, opts = {}) {
    const next = routeMeta[route] ? route : 'dashboard';
    state.route = next;
    $$('.route-view').forEach(v => v.classList.toggle('active', v.id === `route-${next}`));
    $$('.nav-item[data-route]').forEach(btn => btn.classList.toggle('active', btn.dataset.route === next));
    const meta = routeMeta[next];
    $('#page-title').textContent = meta.title;
    $('#page-eyebrow').textContent = meta.eyebrow;
    document.title = `${meta.title} · AML Intelligence`;

    if (opts.settingsTab) setSettingsTab(opts.settingsTab);

    closeSidebarMobile();
    closeAllDropdowns();

    if (next === 'analytics') {
      renderAnalytics(true);
      requestAnimationFrame(() => {
        ['chart-network', 'chart-risk-analytics', 'chart-flow-bars', 'chart-alert-mix', 'chart-risk-bars'].forEach(id => {
          const ch = state.charts[id];
          if (ch) { try { ch.resize(); } catch {} }
        });
      });
    }
    if (next === 'users') { loadUsers().catch(() => {}); loadAudit().catch(() => {}); }
    if (next === 'assistant') loadAssistantContext().catch(() => {});
    if (next === 'evidence') { loadRagStatus().catch(() => {}); loadIntelligence().catch(() => {}); }
    if (next === 'agents') { loadAgents().catch(() => {}); loadRules().catch(() => {}); loadSystemStatus().catch(() => {}); }
    if (location.hash !== `#/${next}`) {
      history.replaceState(null, '', `#/${next}`);
    }
  }

  function handleHashRoute() {
    const raw = (location.hash || '').replace(/^#\/?/, '').toLowerCase();
    const [route, tab] = raw.split('/');
    if (routeMeta[route]) setRoute(route, { settingsTab: tab || null });
  }

  function openSidebarMobile() { document.body.classList.add('sidebar-open'); }
  function closeSidebarMobile() { document.body.classList.remove('sidebar-open'); }
  function toggleSidebar() {
    if (window.innerWidth <= 1100) {
      document.body.classList.toggle('sidebar-open');
      return;
    }
    state.prefs.compactSidebar = !state.prefs.compactSidebar;
    document.body.classList.toggle('sidebar-collapsed', state.prefs.compactSidebar);
    const cb = $('#pref-compact-sidebar');
    if (cb) cb.checked = state.prefs.compactSidebar;
    persistPrefs();
  }

  function closeAllDropdowns() {
    $$('.dropdown-menu').forEach(m => { m.classList.remove('open'); m.setAttribute('aria-hidden', 'true'); });
    $$('.profile-trigger, #notif-btn').forEach(b => b.setAttribute('aria-expanded', 'false'));
  }

  function toggleDropdown(menuId, trigger) {
    const menu = $(`#${menuId}`);
    if (!menu) return;
    const willOpen = !menu.classList.contains('open');
    closeAllDropdowns();
    if (willOpen) {
      menu.classList.add('open');
      menu.setAttribute('aria-hidden', 'false');
      if (trigger) trigger.setAttribute('aria-expanded', 'true');
    }
  }

  // ---------- Auth ----------
  function showLogin() {
    stopLiveUpdates();
    $('#login-view').classList.remove('hidden');
    $('#app-shell').classList.add('hidden');
    const u = $('#login-user');
    if (u && !u.value) u.focus();
  }

  function showApp() {
    $('#login-view').classList.add('hidden');
    $('#app-shell').classList.remove('hidden');
  }

  function handleUnauthorized() {
    if (!store.getToken() && !state.user) {
      showLogin();
      return;
    }
    store.clearSession();
    state.user = null;
    showLogin();
    showToast({ kind: 'warn', title: 'Session expired', message: 'Please sign in again.' });
  }

  function setUserUI(user) {
    state.user = user;
    const name = user?.display_name || user?.username || 'Analyst';
    const role = (user?.roles && user.roles[0]) || 'analyst';
    const email = user?.email || 'No email set';
    const initial = (name || 'A').trim().charAt(0).toUpperCase() || 'A';

    $('#sidebar-user-name').textContent = name;
    $('#sidebar-user-role').textContent = role.replace(/_/g, ' ');
    $('#top-user-name').textContent = name;
    $('#top-user-role').textContent = role.replace(/_/g, ' ');
    $('#menu-user-name').textContent = name;
    $('#menu-user-email').textContent = email;
    $('#settings-name').textContent = name;
    $('#settings-email').textContent = email;
    $('#users-current-name').textContent = name;
    $('#users-current-roles').textContent = (user?.roles || []).join(', ') || '—';

    $$('#sidebar-avatar, #top-avatar, #menu-avatar, #settings-avatar').forEach(el => { el.textContent = initial; });

    $('#profile-display-name').value = user?.display_name || '';
    $('#profile-email').value = user?.email || '';
    $('#profile-username').value = user?.username || '';
    $('#profile-role').value = (user?.roles || []).join(', ');

    const usersBody = $('#users-table-body');
    if (usersBody) {
      usersBody.innerHTML = `
        <tr>
          <td>
            <div class="user-cell">
              <div class="avatar">${esc(initial)}</div>
              <div>
                <div class="user-name">${esc(name)}</div>
                <div class="user-sub">${esc(user?.username || '')}</div>
              </div>
            </div>
          </td>
          <td>${esc(user?.email || '—')}</td>
          <td>${(user?.roles || []).map(r => `<span class="role-chip">${esc(r)}</span>`).join(' ') || '—'}</td>
          <td><span class="status-pill ok"><span class="status-dot"></span>Active</span></td>
        </tr>`;
    }
  }

  async function handleLoginSubmit(e) {
    e.preventDefault();
    const username = $('#login-user').value.trim();
    const password = $('#login-pass').value;
    const remember = $('#remember-me').checked;
    const msg = $('#login-msg');
    const btn = $('#login-submit');
    msg.className = 'form-message';
    msg.textContent = '';
    if (!username || !password) {
      msg.classList.add('error');
      msg.textContent = 'Enter your username and password.';
      return;
    }
    btn.disabled = true;
    btn.innerHTML = '<span>Signing in…</span>';
    try {
      const res = await API.login({ username, password });
      const token = res.access_token;
      const user = {
        username: res.username,
        display_name: res.display_name || res.username,
        email: res.email || '',
        roles: res.roles || [],
        theme_preference: res.theme_preference || 'system',
      };
      store.setSession(token, user, remember);
      if (user.theme_preference && user.theme_preference !== 'system') {
        state.prefs.theme = user.theme_preference;
        applyTheme(state.prefs.theme);
        persistPrefs();
      }
      setUserUI(user);
      showApp();
      await loadAll();
      startLiveUpdates();
      showToast({ kind: 'success', title: 'Signed in', message: `Welcome back, ${user.display_name || user.username}.` });
      $('#login-pass').value = '';
    } catch (err) {
      msg.classList.add('error');
      msg.textContent = err.message || 'Unable to sign in.';
    } finally {
      btn.disabled = false;
      btn.innerHTML = '<span>Sign in</span><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><path d="M5 12h14"/><path d="m12 5 7 7-7 7"/></svg>';
    }
  }

  async function handleBootstrap() {
    const username = $('#login-user').value.trim() || 'admin';
    const password = $('#login-pass').value || 'admin123';
    const msg = $('#login-msg');
    msg.className = 'form-message';
    msg.textContent = 'Creating admin account…';
    try {
      const res = await API.bootstrap({ username, password });
      msg.classList.add('success');
      msg.textContent = res.reset ? 'Password reset for existing admin. You can sign in now.' : 'Admin account created. You can sign in now.';
      $('#login-user').value = username;
      $('#login-pass').value = password;
      showToast({ kind: 'success', title: 'Bootstrap complete', message: 'Admin credentials are ready.' });
    } catch (err) {
      msg.classList.add('error');
      msg.textContent = err.message || 'Bootstrap failed.';
    }
  }

  function logout(silent = false) {
    stopLiveUpdates();
    store.clearSession();
    state.user = null;
    state.notifications = [];
    state.unreadNotifs = 0;
    renderNotifications();
    closeAllDropdowns();
    showLogin();
    if (!silent) showToast({ kind: 'info', title: 'Signed out', message: 'You have been logged out safely.' });
  }
  // ---------- Data loading & rendering ----------
  async function loadAll(opts = {}) {
    const silent = !!opts.silent;
    try {
      const [summary, trends, risk, top, alerts, insights, graph, cases, transactions, mules, structs, funnel, edd, intelConfig, eddActions, strFilings] = await Promise.all([
        API.summary(),
        API.trends(),
        API.risk(),
        API.top(),
        API.alerts(),
        API.insights(),
        API.graph(),
        API.cases().catch(() => []),
        API.transactions().catch(() => []),
        API.mules(),
        API.structs(),
        API.funnel(),
        API.edd(),
        API.intelConfig(),
        API.eddList(),
        API.strList(),
      ]);

      state.summary = summary;
      state.trends = trends;
      state.risk = risk;
      state.topEntities = top || [];
      state.alerts = alerts || [];
      state.graph = graph;
      state.cases = cases || [];
      state.transactions = transactions || [];
      state.mules = mules || [];
      state.structs = structs || [];
      state.funnel = funnel || {};
      state.edd = edd || {};
      state.eddActions = Array.isArray(eddActions) ? eddActions : [];
      state.strFilings = Array.isArray(strFilings) ? strFilings : [];
      state.intelConfig = intelConfig;

      renderSummary(summary);
      renderCharts();
      renderInsights(insights || []);
      renderTopEntities(state.topEntities);
      renderAlerts(state.alerts);
      renderCases(state.cases);
      renderTransactions(state.transactions);
      renderMules(state.mules);
      renderStructs(state.structs);
      renderFunnel(state.funnel);
      renderEdd(state.edd);
      renderIntelConfig(state.intelConfig);
      renderActionQueue();
      renderCaseTrace();
      renderNetwork(false);
      renderAnalyticsCharts(false);
      syncNotificationsFromAlerts(state.alerts);
      if (!silent) showToast({ kind: 'success', title: 'Dashboard updated', message: 'Latest data loaded.' });
    } catch (err) {
      console.error('loadAll failed', err);
      if (!silent) showToast({ kind: 'error', title: 'Could not load data', message: err.message || 'Check your connection and try again.' });
    }
  }

  function renderSummary(s) {
    if (!s) return;
    const set = (key, value, formatter = (v) => fmtNumber(v)) => {
      const el = document.querySelector(`[data-kpi="${key}"]`);
      if (el) el.textContent = formatter(value ?? 0);
    };
    set('transactions_total', s.transactions_total);
    set('alerts_open', s.alerts_open);
    set('avg_risk', s.avg_risk, (v) => Number(v || 0).toFixed(2));
    set('cases_open', s.cases_open);
    set('customers_total', s.customers_total);
    set('high_risk_entities', s.high_risk_entities);
    set('sanctions_screening_matches', s.sanctions_screening_matches);
    set('pep_screening_matches', s.pep_screening_matches);
    set('adverse_media_items', s.adverse_media_items);
    set('pending_compliance_actions', s.pending_compliance_actions);

    const delta = Number(s.delta_transactions || 0);
    const deltaEl = $('#kpi-transactions-delta');
    if (deltaEl) {
      deltaEl.textContent = `${delta >= 0 ? '▲' : '▼'} ${Math.abs(delta)} vs prev 24h`;
      deltaEl.className = `stat-pill ${delta >= 0 ? 'ok' : 'warn'}`;
    }

    const untriaged = s.alerts_untriaged ?? 0;
    const untriagedInline = $('#kpi-untriaged-inline');
    if (untriagedInline) untriagedInline.textContent = fmtNumber(untriaged);
    const highRisk = s.high_risk_entities ?? 0;
    const hr = $('#kpi-high-risk-analytics');
    if (hr) hr.textContent = fmtNumber(highRisk);

    // Reports summary
    const totalCases = $('#reports-total-cases');
    if (totalCases) totalCases.textContent = fmtNumber((state.cases || []).length);
    const repUntriaged = $('#reports-untriaged');
    if (repUntriaged) repUntriaged.textContent = fmtNumber(untriaged);

    // Sidebar badge
    const badge = $('#nav-badge-alerts');
    if (badge) {
      const n = Number(s.alerts_open || 0);
      badge.textContent = n > 99 ? '99+' : (n > 0 ? String(n) : '');
      badge.classList.toggle('show', n > 0);
      badge.title = n > 0 ? `${n} open alert${n === 1 ? '' : 's'}` : '';
    }
  }

  function palette() {
    const styles = getComputedStyle(document.documentElement);
    const v = (name, fallback) => styles.getPropertyValue(name).trim() || fallback;
    const isLight = document.documentElement.getAttribute('data-theme') === 'light';
    return {
      isLight,
      text: v('--text', '#e8eef8'),
      muted: v('--text-muted', '#93a3bb'),
      border: v('--border', '#24324a'),
      grid: isLight ? '#e4ebf4' : '#22304a',
      accent: v('--accent', '#5b8cff'),
      accent2: '#7c8cff',
      warn: v('--warn', '#f2b45c'),
      danger: v('--danger', '#ef6a7b'),
      ok: v('--ok', '#3dd68c'),
      surface: v('--surface', '#141c2a'),
    };
  }

  function ensureChart(id) {
    const el = document.getElementById(id);
    if (!el || typeof echarts === 'undefined') return null;
    if (state.charts[id]) return state.charts[id];
    state.charts[id] = echarts.init(el);
    return state.charts[id];
  }

  function disposeChart(id) {
    if (state.charts[id]) {
      state.charts[id].dispose();
      delete state.charts[id];
    }
  }

  function renderCharts() {
    renderTrendChart();
    renderRiskChart('chart-risk', state.risk, 'risk-legend');
    renderRiskChart('chart-risk-analytics', state.risk, 'risk-legend-analytics');
    renderRiskBreakdown('risk-bars-analytics', state.risk);
    renderAnalyticsCharts(false);
  }

  function renderAnalytics(force = false) {
    renderNetwork(force);
    renderAnalyticsCharts(force);
  }

  function renderAnalyticsCharts(force = false) {
    if (!force && state.route !== 'analytics') {
      // still render lightweight charts so they are ready; resize will fix on entry
    }
    renderFlowBars();
    renderAlertMix();
    renderRiskBars();
    // ensure analytics charts size correctly when shown
    if (state.route === 'analytics') {
      ['chart-network', 'chart-risk-analytics', 'chart-flow-bars', 'chart-alert-mix', 'chart-risk-bars'].forEach(id => {
        const ch = state.charts[id];
        if (ch) { try { ch.resize(); } catch {} }
      });
    }
  }

  function renderTrendChart() {
    if (!state.trends) return;
    const chart = ensureChart('chart-trend');
    if (!chart) return;
    const c = palette();
    const labels = state.trends.labels || [];
    const counts = state.trends.counts || [];
    const amounts = (state.trends.amounts || []).map(v => Number(v || 0));
    const alerts = state.trends.alerts || [];

    chart.setOption({
      animationDuration: 400,
      tooltip: {
        trigger: 'axis',
        backgroundColor: c.isLight ? '#ffffff' : '#182233',
        borderColor: c.border,
        textStyle: { color: c.text, fontSize: 12 },
      },
      legend: {
        top: 0,
        right: 0,
        icon: 'roundRect',
        itemWidth: 10, itemHeight: 10,
        textStyle: { color: c.muted, fontSize: 12 },
        data: ['Transactions', 'Amount (MYR)', 'Alerts'],
      },
      grid: { left: 12, right: 12, top: 38, bottom: 8, containLabel: true },
      xAxis: {
        type: 'category',
        data: labels.map(d => d.slice(5)),
        boundaryGap: true,
        axisLine: { lineStyle: { color: c.border } },
        axisTick: { show: false },
        axisLabel: { color: c.muted, fontSize: 11 },
      },
      yAxis: [
        {
          type: 'value',
          name: 'Count',
          nameTextStyle: { color: c.muted, fontSize: 11, padding: [0, 24, 0, 0] },
          axisLine: { show: false },
          axisTick: { show: false },
          splitLine: { lineStyle: { color: c.grid, type: 'dashed' } },
          axisLabel: { color: c.muted, fontSize: 11 },
        },
        {
          type: 'value',
          name: 'MYR',
          nameTextStyle: { color: c.muted, fontSize: 11, padding: [0, 0, 0, 24] },
          axisLine: { show: false },
          axisTick: { show: false },
          splitLine: { show: false },
          axisLabel: { color: c.muted, fontSize: 11, formatter: (v) => fmtCompact(v) },
        },
      ],
      series: [
        {
          name: 'Transactions',
          type: 'line',
          smooth: true,
          symbol: 'none',
          yAxisIndex: 0,
          lineStyle: { width: 2.5, color: c.accent },
          itemStyle: { color: c.accent },
          areaStyle: {
            color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
              { offset: 0, color: c.isLight ? 'rgba(63,120,246,0.22)' : 'rgba(91,140,255,0.28)' },
              { offset: 1, color: 'rgba(91,140,255,0.01)' },
            ]),
          },
          data: counts,
        },
        {
          name: 'Amount (MYR)',
          type: 'line',
          smooth: true,
          symbol: 'none',
          yAxisIndex: 1,
          lineStyle: { width: 2, color: '#9a86f7', type: 'dashed' },
          itemStyle: { color: '#9a86f7' },
          data: amounts,
        },
        {
          name: 'Alerts',
          type: 'bar',
          yAxisIndex: 0,
          barMaxWidth: 14,
          itemStyle: { color: c.isLight ? 'rgba(220,76,99,0.45)' : 'rgba(239,106,123,0.45)', borderRadius: [6, 6, 0, 0] },
          emphasis: { itemStyle: { color: c.danger } },
          data: alerts,
        },
      ],
    }, true);

    const range = labels.length ? `${fmtDay(labels[0])} – ${fmtDay(labels[labels.length - 1])}` : '—';
    const rangeEl = $('#trend-range');
    if (rangeEl) rangeEl.textContent = range;
  }

  function renderRiskChart(chartId, riskData, legendId) {
    const chart = ensureChart(chartId);
    if (!chart) return;
    const c = palette();
    const order = ['HIGH', 'MEDIUM', 'LOW', 'MINIMAL'];
    const colors = { HIGH: c.danger, MEDIUM: c.warn, LOW: c.accent, MINIMAL: c.isLight ? '#94a3b8' : '#6b7f9a' };
    const values = order.map(name => {
      const found = (riskData || []).find(r => r.name === name);
      return { name, value: Number(found?.value || 0), itemStyle: { color: colors[name] } };
    });
    const total = values.reduce((a, b) => a + b.value, 0);

    chart.setOption({
      animationDuration: 350,
      tooltip: {
        trigger: 'item',
        backgroundColor: c.isLight ? '#ffffff' : '#182233',
        borderColor: c.border,
        textStyle: { color: c.text, fontSize: 12 },
        formatter: (p) => {
          const pct = total ? ((Number(p.value || 0) / total) * 100).toFixed(1) : '0.0';
          return `<b>${esc(p.name)}</b><br/>Entities: ${fmtNumber(p.value)} (${pct}%)`;
        },
      },
      series: [{
        type: 'pie',
        radius: ['58%', '80%'],
        center: ['50%', '50%'],
        avoidLabelOverlap: false,
        padAngle: 3,
        minAngle: values.some(v => v.value > 0) ? 6 : 0,
        itemStyle: { borderRadius: 8, borderColor: c.surface, borderWidth: 2 },
        label: { show: false },
        emphasis: { scale: true, scaleSize: 4 },
        data: values,
      }],
      graphic: [{
        type: 'group',
        left: 'center',
        top: 'middle',
        children: [
          {
            type: 'text',
            style: {
              text: String(total),
              fill: c.text,
              font: '700 28px Inter, sans-serif',
              textAlign: 'center',
              y: -6,
            },
          },
          {
            type: 'text',
            style: {
              text: 'entities',
              fill: c.muted,
              font: '500 11px Inter, sans-serif',
              textAlign: 'center',
              y: 14,
            },
          },
        ],
      }],
    }, true);

    const legend = document.getElementById(legendId);
    if (legend) {
      legend.innerHTML = values.map(v => {
        const pct = total ? ((v.value / total) * 100).toFixed(0) : '0';
        return `
        <span class="legend-item">
          <span class="legend-dot" style="background:${colors[v.name]}"></span>
          <span>${esc(v.name.charAt(0) + v.name.slice(1).toLowerCase())}</span>
          <span class="legend-count">${v.value} <span class="legend-pct">(${pct}%)</span></span>
        </span>`;
      }).join('');
    }

    const meta = $('#risk-total-meta');
    if (meta && legendId === 'risk-legend-analytics') {
      const high = values.find(v => v.name === 'HIGH')?.value || 0;
      meta.textContent = total ? `${fmtNumber(high)} high risk / ${fmtNumber(total)} total` : 'No entities';
    }
  }

  function renderRiskBreakdown(containerId, riskData) {
    const el = document.getElementById(containerId);
    if (!el) return;
    const c = palette();
    const order = ['HIGH', 'MEDIUM', 'LOW', 'MINIMAL'];
    const colors = { HIGH: c.danger, MEDIUM: c.warn, LOW: c.accent, MINIMAL: c.isLight ? '#94a3b8' : '#6b7f9a' };
    const values = order.map(name => {
      const found = (riskData || []).find(r => r.name === name);
      return { name, value: Number(found?.value || 0), color: colors[name] };
    });
    const total = values.reduce((a, b) => a + b.value, 0);
    el.innerHTML = values.map(v => {
      const pct = total ? (v.value / total) * 100 : 0;
      return `
        <div class="risk-bar-row">
          <div class="risk-bar-head">
            <span class="risk-bar-label"><span class="legend-dot" style="background:${v.color}"></span>${esc(v.name.charAt(0) + v.name.slice(1).toLowerCase())}</span>
            <span class="risk-bar-value">${fmtNumber(v.value)}</span>
          </div>
          <div class="risk-bar-track"><div class="risk-bar-fill" style="width:${pct.toFixed(2)}%;background:${v.color}"></div></div>
        </div>`;
    }).join('');
  }
  function renderInsights(items) {
    const el = $('#insights-list');
    if (!el) return;
    if (!items.length) {
      el.innerHTML = '<li class="empty-state">No active insights. Monitoring is stable.</li>';
      return;
    }
    el.innerHTML = items.slice(0, 5).map(item => {
      const sev = (item.severity || 'info').toLowerCase();
      return `
        <li class="insight-item">
          <span class="insight-bar ${esc(sev)}"></span>
          <div>
            <div class="insight-title">${esc(item.title || 'Insight')}</div>
            <div class="insight-detail">${esc(item.detail || '')}</div>
          </div>
        </li>`;
    }).join('');
  }

  function riskClass(scoreOrClass) {
    const v = String(scoreOrClass || '').toUpperCase();
    if (['HIGH', 'MEDIUM', 'LOW', 'MINIMAL'].includes(v)) return v.toLowerCase();
    const n = Number(scoreOrClass);
    if (n >= 0.75) return 'high';
    if (n >= 0.5) return 'medium';
    if (n >= 0.25) return 'low';
    return 'minimal';
  }

  function renderTopEntities(entities) {
    const list = $('#top-entities');
    if (list) {
      if (!entities.length) {
        list.innerHTML = '<li class="empty-state">No entities scored yet.</li>';
      } else {
        list.innerHTML = entities.slice(0, 6).map((e, idx) => {
          const cls = riskClass(e.classification || e.score);
          return `
            <li class="entity-item" data-entity="${esc(e.entity_id)}">
              <div class="entity-main">
                <span class="entity-rank">${idx + 1}</span>
                <div style="min-width:0">
                  <div class="entity-name">${esc(e.name || e.entity_id)}</div>
                  <div class="entity-sub">${esc(e.entity_id || '')}${e.suspected ? ' · Flagged' : ''}</div>
                </div>
              </div>
              <div class="entity-side">
                <span class="score-pill ${cls}">${Number(e.score || 0).toFixed(2)}</span>
              </div>
            </li>`;
        }).join('');
      }
    }

    const tbody = $('#entity-table-body');
    if (tbody) {
      if (!entities.length) {
        tbody.innerHTML = '<tr><td colspan="6" class="table-empty">No entities available.</td></tr>';
      } else {
        tbody.innerHTML = entities.map(e => {
          const cls = riskClass(e.classification || e.score);
          const label = (e.classification || cls).toUpperCase();
          return `
            <tr>
              <td>
                <div class="user-name">${esc(e.name || e.entity_id)}</div>
                <div class="user-sub mono">${esc(e.entity_id || '')}</div>
              </td>
              <td>${e.suspected ? 'Suspected link' : 'Monitored entity'}</td>
              <td class="amount-cell">${Number(e.score || 0).toFixed(2)}</td>
              <td><span class="status-pill ${cls === 'high' ? 'danger' : cls === 'medium' ? 'warn' : cls === 'low' ? 'info' : 'neutral'}"><span class="status-dot"></span>${esc(label)}</span></td>
              <td>${e.suspected ? '<span class="status-pill danger"><span class="status-dot"></span>Flagged</span>' : '<span class="status-pill neutral"><span class="status-dot"></span>None</span>'}</td>
              <td><button class="table-link-btn" data-entity="${esc(e.entity_id)}">View</button></td>
            </tr>`;
        }).join('');
      }
    }
  }

  function alertSeverity(ruleId) {
    const r = String(ruleId || '').toUpperCase();
    if (['AML-001', 'AML-005', 'AML-003'].includes(r)) return 'danger';
    if (['AML-002', 'AML-004'].includes(r)) return 'warn';
    return 'info';
  }

  function renderAlerts(alerts) {
    const items = (alerts || []).slice(0, 20);
    const recent = $('#recent-alerts-list');
    const feed = $('#alert-feed');
    const html = items.length ? items.map(a => {
      const sev = alertSeverity(a.rule_id);
      const icon = sev === 'danger' ? '!' : sev === 'warn' ? '!' : 'i';
      const title = `${a.rule_id || 'Alert'} · ${a.entity_id || a.transaction_id || 'Entity'}`;
      const meta = [a.triage_status || 'NEW', a.transaction_id ? `Txn ${a.transaction_id}` : null].filter(Boolean).join(' · ');
      return `
        <li class="activity-item" data-entity="${esc(a.entity_id || '')}" data-alert-id="${esc(a.id)}">
          <span class="activity-icon ${sev}">${icon}</span>
          <div style="min-width:0">
            <div class="activity-title">${esc(title)}</div>
            <div class="activity-meta">${esc(meta)}</div>
          </div>
        </li>`;
    }).join('') : '<li class="empty-state">No alerts requiring review.</li>';

    if (recent) recent.innerHTML = items.slice(0, 6).length ? items.slice(0, 6).map(a => {
      const sev = alertSeverity(a.rule_id);
      const icon = sev === 'danger' ? '!' : sev === 'warn' ? '!' : 'i';
      const title = `${a.rule_id || 'Alert'} · ${a.entity_id || a.transaction_id || 'Entity'}`;
      const meta = [a.triage_status || 'NEW', a.transaction_id ? `Txn ${a.transaction_id}` : null].filter(Boolean).join(' · ');
      return `
        <li class="activity-item" data-entity="${esc(a.entity_id || '')}">
          <span class="activity-icon ${sev}">${icon}</span>
          <div style="min-width:0">
            <div class="activity-title">${esc(title)}</div>
            <div class="activity-meta">${esc(meta)}</div>
          </div>
        </li>`;
    }).join('') : '<li class="empty-state">No alerts requiring review.</li>';

    if (feed) feed.innerHTML = html;
  }

  function renderCases(cases, filter = '') {
    const q = String(filter || '').trim().toLowerCase();
    const rows = (cases || []).filter(c => {
      if (!q) return true;
      return String(c.case_id || '').toLowerCase().includes(q) || String(c.entity_id || '').toLowerCase().includes(q);
    });

    const tbody = $('#case-table-body');
    if (!tbody) return;
    if (!rows.length) {
      tbody.innerHTML = '<tr><td colspan="5" class="table-empty">No cases found.</td></tr>';
      return;
    }
    tbody.innerHTML = rows.slice(0, 50).map(c => {
      const status = String(c.status || 'OPEN').toUpperCase();
      const cls = status === 'CLOSED' ? 'ok' : status === 'OPEN' ? 'warn' : 'neutral';
      const selected = state.selectedCaseId && String(state.selectedCaseId) === String(c.case_id);
      return `
        <tr${selected ? ' class="row-selected"' : ''}>
          <td class="mono">${esc(c.case_id || '—')}</td>
          <td>
            <div class="user-name">${esc(c.entity_id || '—')}</div>
            <div class="user-sub">${esc(c.notes || 'Investigation case')}</div>
          </td>
          <td><span class="status-pill ${cls}"><span class="status-dot"></span>${esc(status)}</span></td>
          <td class="muted-cell">${esc(fmtDay(c.created_at))}</td>
          <td>
            <div style="display:flex;gap:10px;justify-content:flex-end;flex-wrap:wrap">
              <button class="table-link-btn" data-case-trace="${esc(c.case_id || '')}">Trace</button>
              <button class="table-link-btn" data-case-str="${esc(c.case_id || '')}">STR</button>
              <button class="table-link-btn" data-entity="${esc(c.entity_id || '')}">Entity</button>
            </div>
          </td>
        </tr>`;
    }).join('');
  }

  function renderTransactions(transactions, filter = '') {
    const q = String(filter || '').trim().toLowerCase();
    const rows = (transactions || []).filter(t => {
      if (!q) return true;
      const hay = [t.transaction_id, t.source_account, t.destination_account, t.payment_channel, t.transaction_purpose]
        .map(v => String(v || '').toLowerCase()).join(' ');
      return hay.includes(q);
    }).slice(0, 25);

    const tbody = $('#txn-table-body');
    if (!tbody) return;
    if (!rows.length) {
      tbody.innerHTML = '<tr><td colspan="7" class="table-empty">No transactions found.</td></tr>';
      $('#txn-table-meta').textContent = 'Showing 0 transactions';
      return;
    }

    tbody.innerHTML = rows.map(t => {
      const flagged = /gambl|susp|review/i.test(String(t.transaction_purpose || '')) || /C-GAMB/i.test(String(t.destination_account || ''));
      const status = flagged ? { cls: 'warn', label: 'Review' } : { cls: 'ok', label: 'Monitored' };
      return `
        <tr>
          <td class="mono">${esc(t.transaction_id || '—')}</td>
          <td class="mono">${esc(t.source_account || '—')}</td>
          <td class="mono">${esc(t.destination_account || '—')}</td>
          <td class="amount-cell">${esc(fmtMoney(t.amount, t.currency || 'MYR'))}</td>
          <td>${esc(t.payment_channel || '—')}</td>
          <td class="muted-cell">${esc(fmtDate(t.transaction_time))}</td>
          <td><span class="status-pill ${status.cls}"><span class="status-dot"></span>${status.label}</span></td>
        </tr>`;
    }).join('');
    $('#txn-table-meta').textContent = `Showing ${rows.length} of ${fmtNumber((transactions || []).length)} transactions`;
  }

  function renderMules(mules) {
    const el = $('#mule-list');
    if (!el) return;
    const items = (mules || []).slice(0, 6);
    if (!items.length) {
      el.innerHTML = '<li class="empty-state">No mule indicators detected.</li>';
      return;
    }
    el.innerHTML = items.map((m, idx) => {
      const score = Number(m.mule_score || 0);
      const cls = riskClass(score);
      return `
        <li class="entity-item" data-entity="${esc(m.account_id || '')}">
          <div class="entity-main">
            <span class="entity-rank">${idx + 1}</span>
            <div style="min-width:0">
              <div class="entity-name">${esc(m.account_id || 'Account')}</div>
              <div class="entity-sub">Fan-in ${fmtNumber(m.fan_in)} · Fan-out ${fmtNumber(m.fan_out)}</div>
            </div>
          </div>
          <div class="entity-side"><span class="score-pill ${cls}">${score.toFixed(2)}</span></div>
        </li>`;
    }).join('');
  }

  function renderStructs(structs) {
    const el = $('#struct-list');
    if (!el) return;
    const items = (structs || []).slice(0, 6);
    if (!items.length) {
      el.innerHTML = '<li class="empty-state">No structuring patterns detected.</li>';
      return;
    }
    el.innerHTML = items.map((s, idx) => `
      <li class="entity-item" data-entity="${esc(s.account_id || '')}">
        <div class="entity-main">
          <span class="entity-rank">${idx + 1}</span>
          <div style="min-width:0">
            <div class="entity-name">${esc(s.account_id || 'Account')}</div>
            <div class="entity-sub">${fmtNumber(s.txn_count)} txns · ${esc(fmtMoney(s.aggregate || 0))}</div>
          </div>
        </div>
        <div class="entity-side"><span class="status-pill warn"><span class="status-dot"></span>Signal</span></div>
      </li>
    `).join('');
  }

  function renderFunnel(funnel) {
    const f = funnel || {};
    const by = f.by_status || {};
    const total = Number(f.total || 0);
    const stages = [
      { key: 'DRAFT', label: 'Draft', cls: 'neutral' },
      { key: 'FILED', label: 'Filed', cls: 'info' },
      { key: 'ACKNOWLEDGED', label: 'Acknowledged', cls: 'ok' },
      { key: 'UNDER_INVESTIGATION', label: 'Under investigation', cls: 'warn' },
      { key: 'PROSECUTED', label: 'Prosecuted', cls: 'danger' },
      { key: 'CLOSED_NO_ACTION', label: 'Closed (no action)', cls: 'neutral' },
    ];
    const max = Math.max(1, ...stages.map(s => Number(by[s.key] || 0)));

    const list = $('#str-funnel-list');
    if (list) {
      list.innerHTML = stages.map(stage => {
        const value = Number(by[stage.key] || 0);
        const pct = (value / max) * 100;
        return `
          <div class="funnel-row">
            <div class="funnel-row-head">
              <span class="funnel-label">${esc(stage.label)}</span>
              <span class="funnel-value">${fmtNumber(value)}</span>
            </div>
            <div class="funnel-track">
              <div class="funnel-fill ${esc(stage.cls)}" style="width:${pct.toFixed(2)}%"></div>
            </div>
          </div>`;
      }).join('');
    }

    const totalMeta = $('#funnel-total-meta');
    if (totalMeta) totalMeta.textContent = total ? `${fmtNumber(total)} total` : 'No filings';

    const reportsFiled = $('#reports-filed');
    if (reportsFiled) reportsFiled.textContent = fmtNumber(f.filed ?? by.FILED ?? 0);
    const kpiFiled = $('#kpi-filed');
    if (kpiFiled) kpiFiled.textContent = fmtNumber(f.filed ?? 0);
    const kpiProsecuted = $('#kpi-prosecuted');
    if (kpiProsecuted) kpiProsecuted.textContent = fmtNumber(f.prosecuted ?? by.PROSECUTED ?? 0);
  }

  function renderFlowBars() {
    const chart = ensureChart('chart-flow-bars');
    if (!chart) return;
    const c = palette();
    const edges = [...(state.graph?.edges || [])]
      .sort((a, b) => Number(b.amount || 0) - Number(a.amount || 0))
      .slice(0, 6)
      .reverse();

    if (!edges.length) {
      chart.clear();
      chart.setOption({
        graphic: [{ type: 'text', left: 'center', top: 'middle', style: { text: 'No flow data', fill: c.muted, font: '13px Inter, sans-serif' } }],
      }, true);
      return;
    }

    const labels = edges.map(e => {
      const s = String(e.source || '');
      const t = String(e.target || '');
      const short = (v) => v.length > 10 ? `${v.slice(0, 8)}…` : v;
      return `${short(s)} → ${short(t)}`;
    });
    const values = edges.map(e => Number(e.amount || 0));

    chart.setOption({
      animationDuration: 350,
      tooltip: {
        trigger: 'axis',
        axisPointer: { type: 'shadow' },
        backgroundColor: c.isLight ? '#ffffff' : '#182233',
        borderColor: c.border,
        textStyle: { color: c.text, fontSize: 12 },
        formatter: (params) => {
          const p = params[0];
          const idx = p.dataIndex;
          const e = edges[idx];
          return `<b>${esc(e.source)} → ${esc(e.target)}</b><br/>Amount: ${esc(fmtMoney(e.amount || 0))}<br/>Transfers: ${fmtNumber(e.count || 0)}`;
        },
      },
      grid: { left: 8, right: 18, top: 10, bottom: 8, containLabel: true },
      xAxis: {
        type: 'value',
        axisLine: { show: false },
        axisTick: { show: false },
        splitLine: { lineStyle: { color: c.grid, type: 'dashed' } },
        axisLabel: { color: c.muted, fontSize: 11, formatter: (v) => fmtCompact(v) },
      },
      yAxis: {
        type: 'category',
        data: labels,
        axisLine: { show: false },
        axisTick: { show: false },
        axisLabel: { color: c.textSoft || c.text, fontSize: 11, width: 110, overflow: 'truncate' },
      },
      series: [{
        type: 'bar',
        data: values,
        barMaxWidth: 18,
        itemStyle: {
          borderRadius: [0, 8, 8, 0],
          color: new echarts.graphic.LinearGradient(0, 0, 1, 0, [
            { offset: 0, color: c.isLight ? 'rgba(63,120,246,0.55)' : 'rgba(91,140,255,0.45)' },
            { offset: 1, color: c.isLight ? '#3f78f6' : '#7ea5ff' },
          ]),
        },
        label: {
          show: true,
          position: 'right',
          color: c.muted,
          fontSize: 10,
          formatter: (p) => fmtCompact(p.value),
        },
      }],
    }, true);
  }

  function renderAlertMix() {
    const chart = ensureChart('chart-alert-mix');
    if (!chart) return;
    const c = palette();
    const counts = new Map();
    (state.alerts || []).forEach(a => {
      const key = a.rule_id || 'UNKNOWN';
      counts.set(key, (counts.get(key) || 0) + 1);
    });
    const items = Array.from(counts.entries())
      .map(([name, value]) => ({ name, value }))
      .sort((a, b) => b.value - a.value)
      .slice(0, 6);

    if (!items.length) {
      chart.clear();
      chart.setOption({
        graphic: [{ type: 'text', left: 'center', top: 'middle', style: { text: 'No open alerts', fill: c.muted, font: '13px Inter, sans-serif' } }],
      }, true);
      return;
    }

    const paletteColors = [c.danger, c.warn, c.accent, '#9a86f7', '#3dd68c', c.isLight ? '#94a3b8' : '#6b7f9a'];
    const data = items.map((it, i) => ({
      ...it,
      itemStyle: { color: paletteColors[i % paletteColors.length] },
    }));

    chart.setOption({
      animationDuration: 350,
      tooltip: {
        trigger: 'item',
        backgroundColor: c.isLight ? '#ffffff' : '#182233',
        borderColor: c.border,
        textStyle: { color: c.text, fontSize: 12 },
        formatter: (p) => `<b>${esc(p.name)}</b><br/>Findings: ${fmtNumber(p.value)} (${p.percent}%)`,
      },
      legend: {
        orient: 'vertical',
        right: 4,
        top: 'middle',
        itemWidth: 10,
        itemHeight: 10,
        icon: 'roundRect',
        textStyle: { color: c.muted, fontSize: 11 },
      },
      series: [{
        type: 'pie',
        radius: ['42%', '72%'],
        center: ['35%', '50%'],
        padAngle: 2,
        itemStyle: { borderRadius: 6, borderColor: c.surface, borderWidth: 2 },
        label: { show: false },
        data,
      }],
    }, true);
  }

  function renderRiskBars() {
    const chart = ensureChart('chart-risk-bars');
    if (!chart) return;
    const c = palette();
    const rows = [...(state.topEntities || [])]
      .sort((a, b) => Number(b.score || 0) - Number(a.score || 0))
      .slice(0, 6)
      .reverse();

    if (!rows.length) {
      chart.clear();
      chart.setOption({
        graphic: [{ type: 'text', left: 'center', top: 'middle', style: { text: 'No scored entities', fill: c.muted, font: '13px Inter, sans-serif' } }],
      }, true);
      return;
    }

    const labels = rows.map(r => {
      const name = r.name || r.entity_id || 'Entity';
      return name.length > 16 ? `${name.slice(0, 14)}…` : name;
    });
    const values = rows.map(r => ({
      value: Number(r.score || 0),
      itemStyle: {
        color: (() => {
          const cls = riskClass(r.classification || r.score);
          if (cls === 'high') return c.danger;
          if (cls === 'medium') return c.warn;
          if (cls === 'low') return c.accent;
          return c.isLight ? '#94a3b8' : '#6b7f9a';
        })(),
        borderRadius: [0, 8, 8, 0],
      },
      entityId: r.entity_id,
      fullName: r.name || r.entity_id,
      classification: r.classification || riskClass(r.score).toUpperCase(),
    }));

    chart.setOption({
      animationDuration: 350,
      tooltip: {
        trigger: 'axis',
        axisPointer: { type: 'shadow' },
        backgroundColor: c.isLight ? '#ffffff' : '#182233',
        borderColor: c.border,
        textStyle: { color: c.text, fontSize: 12 },
        formatter: (params) => {
          const p = params[0];
          const d = p.data || {};
          return `<b>${esc(d.fullName || p.name)}</b><br/>Risk score: ${Number(d.value || 0).toFixed(2)}<br/>Class: ${esc(d.classification || '—')}`;
        },
      },
      grid: { left: 8, right: 24, top: 10, bottom: 8, containLabel: true },
      xAxis: {
        type: 'value',
        min: 0,
        max: 1,
        axisLine: { show: false },
        axisTick: { show: false },
        splitLine: { lineStyle: { color: c.grid, type: 'dashed' } },
        axisLabel: { color: c.muted, fontSize: 11, formatter: (v) => v.toFixed(1) },
      },
      yAxis: {
        type: 'category',
        data: labels,
        axisLine: { show: false },
        axisTick: { show: false },
        axisLabel: { color: c.textSoft || c.text, fontSize: 11, width: 110, overflow: 'truncate' },
      },
      series: [{
        type: 'bar',
        data: values,
        barMaxWidth: 18,
        label: {
          show: true,
          position: 'right',
          color: c.muted,
          fontSize: 10,
          formatter: (p) => Number(p.value).toFixed(2),
        },
      }],
    }, true);

    chart.off('click');
    chart.on('click', (params) => {
      const id = params?.data?.entityId;
      if (id) openEntity(id);
    });
  }


  function renderEdd(edd) {
    const e = edd || {};
    const byStatus = e.by_status || {};
    const byAction = e.by_action || {};
    const blockedCount = Number(byAction.BLOCK ?? e.blocked ?? 0);

    const blocked = $('#kpi-blocked');
    if (blocked) blocked.textContent = fmtNumber(blockedCount);
    const totalEl = $('#edd-total');
    if (totalEl) totalEl.textContent = fmtNumber(e.total || 0);
    const pendingEl = $('#edd-pending');
    if (pendingEl) pendingEl.textContent = fmtNumber(byStatus.PENDING || 0);
    const approvedEl = $('#edd-approved');
    if (approvedEl) approvedEl.textContent = fmtNumber(byStatus.APPROVED || 0);
    const eddBlocked = $('#edd-blocked');
    if (eddBlocked) eddBlocked.textContent = fmtNumber(blockedCount);
    const meta = $('#edd-total-meta');
    if (meta) meta.textContent = e.total ? `${fmtNumber(e.total)} action(s)` : 'No actions';
  }

  function renderIntelConfig(cfg) {
    const badge = $('#intel-config-badge');
    const piiStatus = $('#intel-pii-status');
    const piiEngine = $('#intel-pii-engine');
    const llmStatus = $('#intel-llm-status');
    const llmModel = $('#intel-llm-model');
    const note = $('#intel-config-note');
    if (!badge && !piiStatus) return;

    if (!cfg) {
      if (badge) badge.textContent = 'unavailable';
      if (note) note.textContent = 'Intelligence config unavailable (endpoint missing or access denied).';
      return;
    }

    const piiEnabled = !!cfg?.pii?.enabled;
    const piiMode = cfg?.pii?.use_presidio ? 'Presidio + regex fallback' : 'Regex rules';
    if (piiStatus) {
      piiStatus.className = `status-pill ${piiEnabled ? 'ok' : 'warn'}`;
      piiStatus.innerHTML = `<span class="status-dot"></span>${piiEnabled ? 'Enabled' : 'Disabled'}`;
    }
    if (piiEngine) piiEngine.textContent = piiEnabled ? piiMode : 'Off';

    const llmEnabled = !!cfg?.llm?.enabled;
    const provider = cfg?.llm?.provider || '—';
    const model = cfg?.llm?.model || '—';
    if (llmStatus) {
      llmStatus.className = `status-pill ${llmEnabled ? 'ok' : 'neutral'}`;
      llmStatus.innerHTML = `<span class="status-dot"></span>${llmEnabled ? 'Enabled' : 'Disabled'}`;
    }
    if (llmModel) llmModel.textContent = llmEnabled ? `${provider} / ${model}` : 'Disabled (no external calls)';

    if (badge) badge.textContent = llmEnabled ? 'llm on' : 'llm off';
    if (note) {
      const redact = cfg?.llm?.redact_pii ? 'PII redaction before LLM: on' : 'PII redaction before LLM: off';
      note.textContent = redact;
    }
  }

  function setQueueTab(tab) {
    state.queueTab = tab === 'str' ? 'str' : 'edd';
    $$('#queue-segmented [data-queue-tab]').forEach(btn => {
      const active = btn.dataset.queueTab === state.queueTab;
      btn.classList.toggle('active', active);
      btn.setAttribute('aria-selected', active ? 'true' : 'false');
    });
    $('#queue-pane-edd')?.classList.toggle('active', state.queueTab === 'edd');
    $('#queue-pane-str')?.classList.toggle('active', state.queueTab === 'str');
  }

  function queueMsg(text, kind = '') {
    const el = $('#queue-msg');
    if (!el) return;
    el.className = `form-message ${kind}`.trim();
    el.textContent = text || '';
  }

  function renderActionQueue() {
    const eddBody = $('#edd-queue-body');
    const strBody = $('#str-queue-body');
    const eddRows = (state.eddActions || []).slice().sort((a,b) => Number(b.id||0)-Number(a.id||0)).slice(0, 20);
    const strRows = (state.strFilings || []).slice().sort((a,b) => Number(b.id||0)-Number(a.id||0)).slice(0, 20);

    if (eddBody) {
      if (!eddRows.length) {
        eddBody.innerHTML = '<tr><td colspan="6" class="table-empty">No EDD actions.</td></tr>';
      } else {
        eddBody.innerHTML = eddRows.map(r => {
          const status = String(r.status || 'PENDING').toUpperCase();
          const pillCls = status === 'EXECUTED' ? 'ok' : status === 'APPROVED' ? 'info' : status === 'REJECTED' ? 'danger' : 'warn';
          const canApprove = status === 'PENDING';
          const canExecute = status === 'APPROVED';
          return `
            <tr>
              <td class="mono">#${esc(r.id)}</td>
              <td class="mono">${esc(r.account_id || '—')}</td>
              <td><span class="status-pill neutral"><span class="status-dot"></span>${esc(r.action || '—')}</span></td>
              <td><span class="status-pill ${pillCls}"><span class="status-dot"></span>${esc(status)}</span></td>
              <td class="muted-cell">${esc(r.requested_by || '—')}</td>
              <td>
                <div class="queue-actions">
                  ${canApprove ? `<button class="table-link-btn" data-edd-approve="${esc(r.id)}" data-edd-label="${esc((r.action||'action') + ' · ' + (r.account_id||''))}">Approve</button>` : ''}
                  ${canExecute ? `<button class="table-link-btn" data-edd-execute="${esc(r.id)}" data-edd-label="${esc((r.action||'action') + ' · ' + (r.account_id||''))}">Execute</button>` : ''}
                  ${(!canApprove && !canExecute) ? '<span class="muted-cell">—</span>' : ''}
                </div>
              </td>
            </tr>`;
        }).join('');
      }
    }

    if (strBody) {
      if (!strRows.length) {
        strBody.innerHTML = '<tr><td colspan="5" class="table-empty">No STR filings.</td></tr>';
      } else {
        strBody.innerHTML = strRows.map(r => {
          const status = String(r.status || 'DRAFT').toUpperCase();
          const pillCls = ['FILED','ACKNOWLEDGED','PROSECUTED'].includes(status) ? 'ok' : status === 'DRAFT' ? 'warn' : status === 'CLOSED_NO_ACTION' ? 'neutral' : 'info';
          const canSubmit = status === 'DRAFT';
          const canAck = status === 'FILED';
          const canOutcome = ['ACKNOWLEDGED','FILED','UNDER_INVESTIGATION'].includes(status);
          return `
            <tr>
              <td class="mono">#${esc(r.id)}</td>
              <td>
                <div class="user-name mono">${esc(r.case_id || '—')}</div>
              </td>
              <td><span class="status-pill ${pillCls}"><span class="status-dot"></span>${esc(status)}</span></td>
              <td class="mono muted-cell">${esc(r.regulator_ref || '—')}</td>
              <td>
                <div class="queue-actions">
                  ${canSubmit ? `<button class="table-link-btn" data-str-submit="${esc(r.id)}" data-str-case="${esc(r.case_id||'')}">Submit</button>` : ''}
                  ${canAck ? `<button class="table-link-btn" data-str-ack="${esc(r.id)}">Acknowledge</button>` : ''}
                  ${canOutcome ? `<button class="table-link-btn" data-str-outcome="${esc(r.id)}">Outcome</button>` : ''}
                  ${r.case_id ? `<button class="table-link-btn" data-case-trace="${esc(r.case_id)}">Trace</button>` : ''}
                </div>
              </td>
            </tr>`;
        }).join('');
      }
    }
  }

  function planStepsForCase(caseId) {
    const c = (state.cases || []).find(x => String(x.case_id) === String(caseId));
    const audits = state.caseAudit || [];
    const has = (prefix) => audits.some(a => String(a.action || '').toUpperCase().includes(prefix));
    const filing = (state.strFilings || []).find(f => String(f.case_id) === String(caseId));
    const filingStatus = String(filing?.status || '').toUpperCase();
    const caseClosed = String(c?.status || '').toUpperCase() === 'CLOSED';
    const escalated = has('TRIAGE_ESCALATED') || has('CASE_CREATED') || !!c;
    const strDrafted = has('STR_DRAFT') || has('STR_EDIT') || !!filing;
    const strFiled = ['FILED','ACKNOWLEDGED','UNDER_INVESTIGATION','PROSECUTED','CLOSED_NO_ACTION'].includes(filingStatus) || has('STR_FILED');
    const outcome = ['PROSECUTED','CLOSED_NO_ACTION','UNDER_INVESTIGATION'].includes(filingStatus) || has('STR_OUTCOME');
    return [
      { label: 'Alert triaged / escalated', state: escalated ? 'done' : 'pending' },
      { label: 'Case created & evidence assembled', state: c ? 'done' : 'pending' },
      { label: 'STR draft prepared (human review required)', state: strDrafted ? (strFiled ? 'done' : 'active') : (c ? 'active' : 'pending') },
      { label: 'STR submitted to regulator', state: strFiled ? 'done' : (strDrafted ? 'pending' : 'pending') },
      { label: 'Outcome recorded / case closed', state: (outcome || caseClosed) ? 'done' : (strFiled ? 'active' : 'pending') },
    ];
  }

  async function selectCase(caseId, opts = {}) {
    if (!caseId) return;
    state.selectedCaseId = caseId;
    const meta = $('#tool-trace-case');
    if (meta) meta.textContent = caseId;
    if (opts.renderOnly) { renderCaseTrace(); return; }
    try {
      const audit = await API.caseAudit(caseId);
      state.caseAudit = Array.isArray(audit) ? audit : [];
    } catch {
      state.caseAudit = [];
    }
    renderCaseTrace();
    renderCases(state.cases, $('#case-filter')?.value || '');
  }

  function renderCaseTrace() {
    const caseId = state.selectedCaseId;
    const meta = $('#tool-trace-case');
    if (meta) meta.textContent = caseId || 'No case selected';
    const planEl = $('#case-plan-steps');
    const badge = $('#case-plan-badge');
    const list = $('#tool-trace-list');
    if (!caseId) {
      if (badge) { badge.textContent = 'No case'; badge.className = 'badge-pill'; }
      if (planEl) planEl.innerHTML = '<li class="plan-step pending"><span class="plan-step-dot"></span><span class="plan-step-text">Select a case to see workflow progress.</span></li>';
      if (list) list.innerHTML = '<div class="empty-state">Select a case to view its action trace.</div>';
      return;
    }
    const steps = planStepsForCase(caseId);
    const done = steps.filter(s => s.state === 'done').length;
    if (badge) {
      badge.textContent = `${done}/${steps.length} steps`;
      badge.className = `badge-pill ${done === steps.length ? 'ok' : ''}`.trim();
    }
    if (planEl) {
      planEl.innerHTML = steps.map(s => `
        <li class="plan-step ${esc(s.state)}">
          <span class="plan-step-dot"></span>
          <span class="plan-step-text">${esc(s.label)}</span>
          <span class="plan-step-state">${esc(s.state)}</span>
        </li>`).join('');
    }
    const items = (state.caseAudit || []).slice(0, 12);
    if (!list) return;
    if (!items.length) {
      list.innerHTML = '<div class="empty-state">No audit actions recorded for this case yet.</div>';
      return;
    }
    list.innerHTML = items.map(a => {
      const action = String(a.action || 'ACTION');
      const cls = /DENIED|REJECT|ERROR|FAIL/.test(action) ? 'danger' : /APPROVED|EXECUTED|FILED|ACK|CLOSED|CREATED/.test(action) ? 'ok' : /TRIAGE|STR|EDD|REQUEST/.test(action) ? 'warn' : 'info';
      const detail = a.detail && typeof a.detail === 'object' ? JSON.stringify(a.detail) : (a.detail || '');
      return `
        <div class="trace-item">
          <div class="trace-icon ${cls}">${cls === 'danger' ? '!' : cls === 'ok' ? '✓' : '•'}</div>
          <div class="trace-main">
            <div class="trace-top">
              <span class="trace-action">${esc(action)}</span>
              <span class="trace-time">${esc(fmtDate(a.created_at))}</span>
            </div>
            <div class="trace-meta">Actor: <span class="mono">${esc(a.actor || 'system')}</span></div>
            ${detail ? `<details class="trace-details"><summary>Details</summary><pre>${esc(detail.slice(0, 500))}</pre></details>` : ''}
          </div>
        </div>`;
    }).join('');
  }

  async function refreshQueue(opts = {}) {
    const silent = !!opts.silent;
    try {
      const [eddActions, strFilings, funnel, edd] = await Promise.all([API.eddList(), API.strList(), API.funnel(), API.edd()]);
      state.eddActions = Array.isArray(eddActions) ? eddActions : [];
      state.strFilings = Array.isArray(strFilings) ? strFilings : [];
      state.funnel = funnel || state.funnel;
      state.edd = edd || state.edd;
      renderFunnel(state.funnel);
      renderEdd(state.edd);
      renderActionQueue();
      if (state.selectedCaseId) {
        try { state.caseAudit = await API.caseAudit(state.selectedCaseId); } catch { /* keep existing */ }
      }
      renderCaseTrace();
      if (!silent) queueMsg('Queue refreshed.', 'success');
    } catch (err) {
      queueMsg(err.message || 'Failed to refresh queue.', 'error');
    }
  }

  async function handlePiiScan() {
    const input = $('#pii-scan-input');
    const msg = $('#pii-scan-msg');
    const out = $('#pii-redacted-output');
    const list = $('#pii-findings-list');
    const count = $('#pii-findings-count');
    if (!input) return;
    const text = input.value.trim();
    if (msg) { msg.className = 'form-message'; msg.textContent = ''; }
    if (!text) {
      if (msg) { msg.classList.add('error'); msg.textContent = 'Enter text to scan.'; }
      return;
    }
    const btn = $('#pii-scan-btn');
    if (btn) btn.disabled = true;
    try {
      const res = await API.piiScan({ text, redact: true });
      if (out) out.textContent = res.redacted_text || text;
      const findings = res.findings || [];
      if (count) count.textContent = String(findings.length);
      if (list) {
        list.innerHTML = findings.length
          ? findings.slice(0, 30).map(f => `<li><strong style="color:var(--text)">${esc(f.entity_type || 'PII')}</strong> <span class="muted">(${Number(f.score || 0).toFixed(2)})</span></li>`).join('')
          : '<li class="muted">No PII detected.</li>';
      }
      if (msg) { msg.classList.add('success'); msg.textContent = findings.length ? `Detected ${findings.length} PII item(s).` : 'No PII detected.'; }
    } catch (err) {
      if (msg) { msg.classList.add('error'); msg.textContent = err.message || 'PII scan failed.'; }
    } finally {
      if (btn) btn.disabled = false;
    }
  }
  // ---------- Network / Entity detail ----------
  function renderNetwork(force = false) {
    const chart = ensureChart('chart-network');
    if (!chart || !state.graph) return;
    if (!force && state.route !== 'analytics') return;
    const c = palette();

    const nodesRaw = (state.graph.nodes || []).slice(0, 80);
    const nodeIds = new Set(nodesRaw.map(n => n.id));
    const edgesRaw = (state.graph.edges || []).filter(e => nodeIds.has(e.source) && nodeIds.has(e.target)).slice(0, 140);
    const degree = new Map();
    edgesRaw.forEach(e => {
      degree.set(e.source, (degree.get(e.source) || 0) + 1);
      degree.set(e.target, (degree.get(e.target) || 0) + 1);
    });

    const nodes = nodesRaw.map(n => {
      const val = Number(n.risk || 0);
      const deg = degree.get(n.id) || 0;
      const size = 18 + Math.min(26, val * 30) + Math.min(10, deg * 1.5);
      const color = n.suspected ? c.danger : (val >= 0.75 ? c.danger : val >= 0.5 ? c.warn : val >= 0.25 ? c.accent : (c.isLight ? '#8aa0bd' : '#6f86a6'));
      return {
        id: n.id,
        name: n.label || n.id,
        value: val,
        degree: deg,
        symbolSize: size,
        itemStyle: {
          color,
          borderColor: c.isLight ? '#ffffff' : c.surface,
          borderWidth: 2,
          shadowBlur: n.suspected || val >= 0.75 ? 14 : 0,
          shadowColor: n.suspected || val >= 0.75 ? 'rgba(239,106,123,0.35)' : 'transparent',
        },
        label: { show: val >= 0.3 || n.suspected || deg >= 3, color: c.text, fontSize: 11 },
        category: n.type || 'account',
      };
    });
    const links = edgesRaw.map(e => ({
      source: e.source,
      target: e.target,
      value: e.amount,
      count: e.count,
      lineStyle: {
        color: c.isLight ? 'rgba(79,103,140,0.25)' : 'rgba(130,150,180,0.22)',
        width: Math.max(1.2, Math.min(5, Math.log10((e.amount || 1) + 1))),
        curveness: 0.18,
      },
    }));

    const totalFlow = edgesRaw.reduce((sum, e) => sum + Number(e.amount || 0), 0);
    const nodeCountEl = $('#network-node-count');
    if (nodeCountEl) nodeCountEl.textContent = fmtNumber(nodes.length);
    const edgeCountEl = $('#network-edge-count');
    if (edgeCountEl) edgeCountEl.textContent = fmtNumber(links.length);
    const flowTotalEl = $('#network-flow-total');
    if (flowTotalEl) flowTotalEl.textContent = fmtCompact(totalFlow);
    const networkMeta = $('#network-meta');
    if (networkMeta) networkMeta.textContent = nodes.length ? `${fmtNumber(nodes.length)} nodes · ${fmtNumber(links.length)} links` : 'No graph data';

    if (!nodes.length) {
      chart.clear();
      chart.setOption({
        graphic: [{ type: 'text', left: 'center', top: 'middle', style: { text: 'No network data available', fill: c.muted, font: '13px Inter, sans-serif' } }],
      }, true);
      return;
    }

    chart.setOption({
      animationDuration: 450,
      tooltip: {
        trigger: 'item',
        backgroundColor: c.isLight ? '#ffffff' : '#182233',
        borderColor: c.border,
        textStyle: { color: c.text, fontSize: 12 },
        formatter: (params) => {
          if (params.dataType === 'edge') {
            const d = params.data;
            return `<b>${esc(d.source)}</b> → <b>${esc(d.target)}</b><br/>Amount: ${esc(fmtMoney(d.value || 0))}<br/>Transfers: ${fmtNumber(d.count || 0)}`;
          }
          const d = params.data;
          return `<b>${esc(d.name)}</b><br/>ID: ${esc(d.id)}<br/>Risk: ${Number(d.value || 0).toFixed(2)}<br/>Connections: ${fmtNumber(d.degree || 0)}`;
        },
      },
      series: [{
        type: 'graph',
        layout: 'force',
        roam: true,
        draggable: true,
        data: nodes,
        links,
        emphasis: { focus: 'adjacency', lineStyle: { width: 3 } },
        force: { repulsion: 320, edgeLength: [90, 180], gravity: 0.08, friction: 0.6 },
        lineStyle: { opacity: 0.9 },
        label: { position: 'right', formatter: '{b}' },
        edgeSymbol: ['none', 'arrow'],
        edgeSymbolSize: [0, 7],
        scaleLimit: { min: 0.35, max: 3 },
      }],
    }, true);

    chart.off('click');
    chart.on('click', (params) => {
      if (params.dataType === 'node' && params.data?.id) openEntity(params.data.id);
    });
  }

  async function openEntity(entityId) {
    if (!entityId) return;
    const panel = $('#slideover');
    const content = $('#slide-content');
    const title = $('#slide-title');
    title.textContent = entityId;
    content.innerHTML = '<div class="empty-state">Loading entity details…</div>';
    panel.setAttribute('aria-hidden', 'false');

    try {
      const d = await API.entity(entityId);
      const company = d.company || {};
      const risk = d.risk || {};
      title.textContent = company.company_name || d.entity_id || entityId;
      const cls = riskClass(risk.classification || risk.score);
      const clsLabel = (risk.classification || cls).toUpperCase();
      const findings = d.findings || [];
      const txns = d.recent_transactions || [];

      content.innerHTML = `
        <div class="detail-grid">
          <div class="detail-card">
            <div class="detail-label">Entity ID</div>
            <div class="detail-value mono">${esc(d.entity_id || entityId)}</div>
          </div>
          <div class="detail-card">
            <div class="detail-label">Risk</div>
            <div class="detail-value"><span class="status-pill ${cls === 'high' ? 'danger' : cls === 'medium' ? 'warn' : cls === 'low' ? 'info' : 'neutral'}"><span class="status-dot"></span>${esc(clsLabel)} ${Number(risk.score || 0).toFixed(2)}</span></div>
          </div>
          <div class="detail-card">
            <div class="detail-label">Business type</div>
            <div class="detail-value">${esc(company.business_type || '—')}</div>
          </div>
          <div class="detail-card">
            <div class="detail-label">Registration</div>
            <div class="detail-value mono">${esc(company.registration_number || '—')}</div>
          </div>
          <div class="detail-card">
            <div class="detail-label">Total volume</div>
            <div class="detail-value">${esc(fmtMoney(d.transaction_total || 0))}</div>
          </div>
          <div class="detail-card">
            <div class="detail-label">Transactions</div>
            <div class="detail-value">${fmtNumber(d.transaction_count || 0)}</div>
          </div>
        </div>

        <div class="detail-block">
          <h4>Reasoning / risk explanation</h4>
          <div class="detail-list">
            <li>${esc(risk.explanation?.summary || 'No explanation available.')}</li>
            ${(risk.explanation?.primary_reasons || []).slice(0,3).map(r => `<li><strong style="color:var(--text)">Reason:</strong> ${esc(r)}</li>`).join('')}
            ${(risk.explanation?.contributing_factors || []).slice(0,4).map(f => `<li class="muted">${esc(f.factor || 'factor')}: +${Number(f.contribution || 0).toFixed(2)}${f.detail ? ` · ${esc(f.detail)}` : ''}</li>`).join('')}
            <li class="muted">${esc(risk.explanation?.disclaimer || 'Review priority only; not a legal determination.')}</li>
          </div>
        </div>

        <div class="detail-block">
          <h4>Findings / tool evidence (${findings.length})</h4>
          ${findings.length ? `<ul class="detail-list">${findings.slice(0, 8).map(f => {
            const ev = f.evidence || {};
            const evKeys = ['amount','currency','threshold','source_account','destination_account','transaction_time','reason'];
            const evLine = evKeys.filter(k => ev[k] !== undefined && ev[k] !== null && ev[k] !== '').slice(0,4)
              .map(k => `${k}: ${typeof ev[k] === 'object' ? JSON.stringify(ev[k]) : ev[k]}`).join(' · ');
            return `
            <li>
              <div style="display:flex;justify-content:space-between;gap:12px;align-items:flex-start">
                <div style="min-width:0">
                  <strong style="color:var(--text)">${esc(f.rule_id || 'Rule')}</strong>
                  <span class="muted"> · ${esc(f.severity || '—')}</span>
                  <div class="muted" style="margin-top:4px">Status: ${esc(f.status || '—')} · Triage: ${esc(f.triage_status || 'NEW')}${f.transaction_id ? ` · Txn ${esc(f.transaction_id)}` : ''}</div>
                  ${f.reason ? `<div style="margin-top:6px;color:var(--text-soft)">${esc(String(f.reason).slice(0,180))}</div>` : ''}
                  ${evLine ? `<div class="mono muted" style="margin-top:6px;font-size:11px;white-space:normal">${esc(evLine)}</div>` : ''}
                </div>
                ${f.id ? `<button class="table-link-btn" data-triage-id="${esc(f.id)}" data-triage-entity="${esc(d.entity_id || entityId)}">Triage</button>` : ''}
              </div>
            </li>`;}).join('')}</ul>` : '<div class="empty-state">No findings for this entity.</div>'}
        </div>

        <div class="detail-block">
          <h4>Recent transactions</h4>
          ${txns.length ? `<ul class="detail-list">${txns.slice(0, 6).map(t => `
            <li>
              <div style="display:flex;justify-content:space-between;gap:10px"><strong style="color:var(--text)">${esc(t.id || 'Txn')}</strong><span>${esc(fmtMoney(t.amount || 0))}</span></div>
              <div class="muted" style="margin-top:4px">${esc(t.from || '—')} → ${esc(t.to || '—')}</div>
              <div class="muted" style="margin-top:2px">${esc(fmtDate(t.time))}</div>
            </li>`).join('')}</ul>` : '<div class="empty-state">No transactions for this entity.</div>'}
        </div>

        <div class="detail-actions">
          ${d.case_id ? `<button class="btn secondary" id="open-str-btn" data-case-id="${esc(d.case_id)}">Open STR draft</button>` : ''}
          <button class="btn secondary" id="copy-entity-id" data-copy="${esc(d.entity_id || entityId)}">Copy entity ID</button>
        </div>
      `;
    } catch (err) {
      content.innerHTML = `<div class="empty-state">Unable to load entity details. ${esc(err.message || '')}</div>`;
    }
  }

  function closeSlide() {
    $('#slideover').setAttribute('aria-hidden', 'true');
  }

  async function openSTR(caseId) {
    if (!caseId) return;
    const panel = $('#slideover');
    const content = $('#slide-content');
    const title = $('#slide-title');
    title.textContent = `STR draft · ${caseId}`;
    content.innerHTML = '<div class="empty-state">Loading STR draft…</div>';
    panel.setAttribute('aria-hidden', 'false');
    try {
      const report = await API.strDraft(caseId);
      const status = report.status || report.filing_status || 'Draft';
      const subject = report.subject_name || report.entity_id || '—';
      const narrative = (report.narrative || report.summary || 'No narrative available.').toString();
      const indicators = Array.isArray(report.indicators) ? report.indicators : [];
      content.innerHTML = `
        <div class="detail-grid">
          <div class="detail-card"><div class="detail-label">Case ID</div><div class="detail-value mono">${esc(caseId)}</div></div>
          <div class="detail-card"><div class="detail-label">Status</div><div class="detail-value">${esc(status)}</div></div>
          <div class="detail-card"><div class="detail-label">Subject</div><div class="detail-value">${esc(subject)}</div></div>
          <div class="detail-card"><div class="detail-label">Generated</div><div class="detail-value">${esc(fmtDate(report.generated_at || report.created_at || report.updated_at))}</div></div>
        </div>
        <div class="detail-block">
          <h4>Narrative (draft)</h4>
          <div class="detail-list"><li style="white-space:pre-wrap">${esc(narrative.slice(0, 4000))}</li></div>
          <div class="muted" style="margin-top:10px;font-size:12px">Human review required before filing. This draft is evidence-linked, not a legal determination.</div>
        </div>
        ${indicators.length ? `
        <div class="detail-block">
          <h4>Indicators / evidence references</h4>
          <ul class="detail-list">${indicators.slice(0, 12).map(i => `<li>${esc(typeof i === 'string' ? i : (i?.description || JSON.stringify(i)))}</li>`).join('')}</ul>
        </div>` : ''}
      `;
    } catch (err) {
      content.innerHTML = `<div class="empty-state">No STR draft available. ${esc(err.message || '')}</div>`;
    }
  }
  // ---------- Notifications ----------
  function syncNotificationsFromAlerts(alerts) {
    // Keep a lightweight notification feed derived from alerts + recent events.
    const base = (alerts || []).slice(0, 8).map(a => ({
      id: `alert-${a.id}`,
      kind: alertSeverity(a.rule_id),
      title: `${a.rule_id || 'Alert'} needs review`,
      meta: `${a.entity_id || a.transaction_id || 'Entity'} · ${a.triage_status || 'NEW'}`,
      entity_id: a.entity_id || null,
      route: 'reports',
      ts: Date.now(),
    }));
    // Merge with existing event notifications (SSE) preserving unread state.
    const existingEvents = state.notifications.filter(n => !String(n.id).startsWith('alert-'));
    const merged = [...existingEvents, ...base].slice(0, 12);
    // New alert notifications count as unread only when first seen in this session.
    const seenKey = 'aml_seen_alert_ids';
    let seen = [];
    try { seen = JSON.parse(sessionStorage.getItem(seenKey) || '[]'); } catch { seen = []; }
    const seenSet = new Set(seen);
    let addedUnread = 0;
    merged.forEach(n => {
      if (!seenSet.has(n.id)) {
        seenSet.add(n.id);
        if (String(n.id).startsWith('alert-')) addedUnread++;
      }
    });
    sessionStorage.setItem(seenKey, JSON.stringify(Array.from(seenSet).slice(-100)));
    state.notifications = merged;
    if (addedUnread > 0) state.unreadNotifs = Math.min(99, state.unreadNotifs + addedUnread);
    renderNotifications();
  }

  function pushNotification(notif) {
    state.notifications.unshift({ id: notif.id || uid(), ts: Date.now(), ...notif });
    state.notifications = state.notifications.slice(0, 12);
    state.unreadNotifs = Math.min(99, state.unreadNotifs + 1);
    renderNotifications();
  }

  function renderNotifications() {
    const list = $('#notif-list');
    const dot = $('#notif-dot');
    const summary = $('#notif-summary');
    const count = state.unreadNotifs;
    if (dot) dot.classList.toggle('show', count > 0);
    if (summary) summary.textContent = count > 0 ? `${count} new notification${count === 1 ? '' : 's'}` : 'No new alerts';
    if (!list) return;
    if (!state.notifications.length) {
      list.innerHTML = '<li class="notif-empty">You\'re all caught up.</li>';
      return;
    }
    list.innerHTML = state.notifications.map(n => {
      const icon = n.kind === 'danger' ? '!' : n.kind === 'warn' ? '!' : 'i';
      return `
        <li class="notif-item" data-notif-id="${esc(n.id)}" data-entity="${esc(n.entity_id || '')}" data-route="${esc(n.route || '')}">
          <span class="notif-icon ${esc(n.kind || 'info')}">${icon}</span>
          <div style="min-width:0">
            <div class="notif-title">${esc(n.title || 'Notification')}</div>
            <div class="notif-meta">${esc(n.meta || relTime(n.ts) || '')}</div>
          </div>
        </li>`;
    }).join('');
  }

  function markNotificationsRead() {
    state.unreadNotifs = 0;
    renderNotifications();
  }

  // ---------- Live updates (SSE + polling) ----------
  function startLiveUpdates() {
    stopLiveUpdates();
    if (state.prefs.liveRefresh === false) {
      setFeedStatus('offline');
      const sub = $('#sidebar-live-sub');
      if (sub) sub.textContent = 'Live refresh paused';
      return;
    }
    setFeedStatus('connecting');
    connectSSE();
    state.refreshTimer = setInterval(() => {
      if (document.visibilityState === 'hidden') return;
      if (!store.getToken()) return;
      loadAll({ silent: true }).catch(() => {});
    }, 30000);
  }

  function stopLiveUpdates() {
    if (state.refreshTimer) { clearInterval(state.refreshTimer); state.refreshTimer = null; }
    if (state.sse) { try { state.sse.close(); } catch {} state.sse = null; }
  }

  function connectSSE() {
    const token = store.getToken();
    if (!token) return;
    try {
      const url = `/api/dashboard/stream?token=${encodeURIComponent(token)}`;
      const es = new EventSource(url);
      state.sse = es;

      es.addEventListener('init', (e) => {
        try {
          const data = JSON.parse(e.data);
          if (data) { state.summary = data; renderSummary(data); }
          setFeedStatus('live');
        } catch {}
      });

      es.addEventListener('tick', (e) => {
        try {
          const data = JSON.parse(e.data);
          if (data) { state.summary = data; renderSummary(data); }
          setFeedStatus('live');
        } catch {}
      });

      es.addEventListener('finding', (e) => {
        try {
          const f = JSON.parse(e.data);
          pushNotification({
            kind: alertSeverity(f.rule_id),
            title: `New ${f.rule_id || 'alert'} detected`,
            meta: `${f.entity_id || f.transaction_id || 'Entity'} · just now`,
            entity_id: f.entity_id || null,
            route: 'reports',
          });
          showToast({ kind: 'warn', title: `New ${f.rule_id || 'alert'}`, message: f.entity_id || f.transaction_id || 'A new finding requires review.' });
          // Refresh alerts/cases/summary silently.
          loadAll({ silent: true }).catch(() => {});
        } catch {}
      });

      es.addEventListener('error', () => {
        setFeedStatus('reconnecting');
      });

      es.onerror = () => {
        setFeedStatus('reconnecting');
        // Browser will auto-reconnect; if closed, we'll reconnect on next start.
      };
    } catch (err) {
      console.warn('SSE unavailable', err);
      setFeedStatus('offline');
    }
  }

  function setFeedStatus(status) {
    const el = $('#feed-status');
    if (el) el.textContent = status;

    const dot = $('#sidebar-live-dot');
    const sub = $('#sidebar-live-sub');
    const map = {
      live: { dot: 'ok', text: 'Live feed connected' },
      connecting: { dot: 'warn', text: 'Connecting to live feed…' },
      reconnecting: { dot: 'warn', text: 'Reconnecting…' },
      offline: { dot: 'danger', text: 'Live feed offline' },
    };
    const m = map[status] || { dot: 'warn', text: status || 'Unknown' };
    if (dot) dot.className = `dot ${m.dot} ${m.dot === 'ok' ? 'pulse' : ''}`;
    if (sub) sub.textContent = m.text;
  }
  // ---------- Settings / Profile ----------
  function setSettingsTab(tab) {
    const next = ['profile', 'security', 'preferences'].includes(tab) ? tab : 'profile';
    $$('.settings-nav-item').forEach(btn => btn.classList.toggle('active', btn.dataset.settingsTab === next));
    $$('.settings-panel').forEach(panel => panel.classList.toggle('active', panel.id === `settings-${next}`));
  }

  async function handleProfileSave(e) {
    e.preventDefault();
    const msg = $('#profile-msg');
    const btn = e.submitter || $('#profile-form button[type="submit"]');
    msg.className = 'form-message';
    msg.textContent = '';
    const display_name = $('#profile-display-name').value.trim();
    const email = $('#profile-email').value.trim();
    const theme_preference = state.prefs.theme || 'system';

    btn.disabled = true;
    try {
      const updated = await API.updateMe({ display_name, email, theme_preference });
      const merged = { ...(state.user || {}), ...updated };
      setUserUI(merged);
      // refresh stored user
      store.setSession(store.getToken(), merged, store.getRemember());
      msg.classList.add('success');
      msg.textContent = 'Profile updated.';
      showToast({ kind: 'success', title: 'Profile saved', message: 'Your profile information was updated.' });
    } catch (err) {
      msg.classList.add('error');
      msg.textContent = err.message || 'Could not save profile.';
    } finally {
      btn.disabled = false;
    }
  }

  async function handlePasswordChange(e) {
    e.preventDefault();
    const msg = $('#password-msg');
    msg.className = 'form-message';
    msg.textContent = '';
    const current_password = $('#current-password').value;
    const new_password = $('#new-password').value;
    const confirm = $('#confirm-password').value;

    if (!current_password || !new_password) {
      msg.classList.add('error');
      msg.textContent = 'Enter your current and new password.';
      return;
    }
    if (new_password.length < 8) {
      msg.classList.add('error');
      msg.textContent = 'New password must be at least 8 characters.';
      return;
    }
    if (new_password !== confirm) {
      msg.classList.add('error');
      msg.textContent = 'Passwords do not match.';
      return;
    }

    const btn = e.submitter || $('#password-form button[type="submit"]');
    btn.disabled = true;
    try {
      await API.changePassword({ current_password, new_password });
      $('#current-password').value = '';
      $('#new-password').value = '';
      $('#confirm-password').value = '';
      msg.classList.add('success');
      msg.textContent = 'Password updated successfully.';
      showToast({ kind: 'success', title: 'Password updated', message: 'Your password was changed.' });
    } catch (err) {
      msg.classList.add('error');
      msg.textContent = err.message || 'Could not update password.';
    } finally {
      btn.disabled = false;
    }
  }


  // ---------- Assistant / RAG / Agents / Audit ----------
  function setMsg(id, text, kind='') {
    const el = document.getElementById(id);
    if (!el) return;
    el.className = `form-message ${kind}`.trim();
    el.textContent = text || '';
  }

  function renderAssistantMessage(role, title, body, meta='') {
    const wrap = document.getElementById('assistant-messages');
    if (!wrap) return;
    const empty = wrap.querySelector('.assistant-empty');
    if (empty) empty.remove();
    const item = document.createElement('div');
    item.className = `assistant-msg ${role}`;
    item.innerHTML = `
      <div class="assistant-msg-head">
        <strong>${esc(title)}</strong>
        <span class="muted">${esc(meta)}</span>
      </div>
      <div class="assistant-msg-body">${esc(body).replace(/\n/g,'<br>')}</div>`;
    wrap.appendChild(item);
    wrap.scrollTop = wrap.scrollHeight;
  }

  async function loadAssistantContext() {
    try {
      const ctx = await API.assistantContext();
      const snap = ctx.snapshot || {};
      const set = (id, v) => { const el = document.getElementById(id); if (el) el.textContent = String(v ?? '—'); };
      set('assistant-llm-status', ctx.llm_enabled ? 'Enabled' : 'Disabled');
      set('assistant-rag-status', ctx.rag_enabled ? 'Enabled' : 'Disabled');
      set('assistant-snap-alerts', snap.alerts_open ?? '—');
      set('assistant-snap-high', snap.high_risk_entities ?? '—');
      set('assistant-snap-cases', snap.cases_open ?? '—');
      const meta = document.getElementById('assistant-context-meta');
      if (meta) meta.textContent = `Live snapshot: ${snap.transactions_total ?? 0} txns, ${snap.alerts_open ?? 0} open alerts, ${snap.cases_open ?? 0} open cases. ${ctx.disclaimer || ''}`;
    } catch (err) {
      const meta = document.getElementById('assistant-context-meta');
      if (meta) meta.textContent = `Assistant context unavailable: ${err.message || err}`;
    }
  }

  async function handleAssistantAsk(e) {
    e.preventDefault();
    const q = (document.getElementById('assistant-question')?.value || '').trim();
    const caseId = (document.getElementById('assistant-case-id')?.value || '').trim() || null;
    const entityId = (document.getElementById('assistant-entity-id')?.value || '').trim() || null;
    const useRag = !!document.getElementById('assistant-use-rag')?.checked;
    const useAgents = !!document.getElementById('assistant-use-agents')?.checked;
    if (q.length < 3) { setMsg('assistant-msg', 'Enter a question (at least 3 characters).', 'error'); return; }
    const btn = document.getElementById('assistant-send-btn');
    if (btn) btn.disabled = true;
    setMsg('assistant-msg', 'Running grounded analysis…');
    renderAssistantMessage('user', 'You', q, new Date().toLocaleTimeString());
    try {
      const res = await API.assistantAsk({ question: q, case_id: caseId, entity_id: entityId, use_rag: useRag, use_agents: useAgents });
      const meta = [res.agent_plan?.length ? `Plan: ${res.agent_plan.join(' → ')}` : null, res.sources?.length ? `Sources: ${res.sources.map(s=>s.type).join(', ')}` : null].filter(Boolean).join(' · ');
      renderAssistantMessage('assistant', 'AML Assistant', res.answer || 'No answer returned.', meta || 'Grounded response');
      if (res.warnings?.length) renderAssistantMessage('assistant warn', 'Warnings', res.warnings.join('\n'), 'Review');
      renderAssistantMessage('assistant note', 'Disclaimer', res.disclaimer || 'Review-support output only.', 'Governance');
      setMsg('assistant-msg', 'Response ready.', 'success');
      const qEl = document.getElementById('assistant-question'); if (qEl) qEl.value = '';
    } catch (err) {
      setMsg('assistant-msg', err.message || 'Assistant request failed.', 'error');
      renderAssistantMessage('assistant warn', 'Assistant error', err.message || 'Request failed.', 'Error');
    } finally {
      if (btn) btn.disabled = false;
    }
  }

  async function loadRagStatus() {
    try {
      const st = await API.ragStatus();
      const el = document.getElementById('rag-status-meta');
      if (el) el.textContent = st ? `RAG status: ${st.status || 'ok'} · chunks: ${st.indexed_chunks ?? st.chunks ?? 'n/a'}` : 'RAG status: unavailable';
      const sr = document.getElementById('status-rag'); if (sr) sr.textContent = st ? (st.status || 'ok') : 'unavailable';
    } catch (err) {
      const el = document.getElementById('rag-status-meta'); if (el) el.textContent = `RAG status: ${err.message || 'unavailable'}`;
    }
  }

  async function handleRagQuery() {
    const caseId = (document.getElementById('rag-case-id')?.value || '').trim();
    const question = (document.getElementById('rag-question')?.value || '').trim();
    if (!caseId || !question) { setMsg('rag-msg', 'Case ID and question are required.', 'error'); return; }
    setMsg('rag-msg', 'Searching indexed evidence…');
    try {
      const res = await API.ragQuery({ case_id: caseId, question, k: 5, use_llm: false });
      document.getElementById('rag-answer').textContent = res.answer || 'No answer.';
      const cits = res.citations || res.retrieved || [];
      const wrap = document.getElementById('rag-citations');
      if (!cits.length) { wrap.innerHTML = '<div class="table-empty">No citations returned.</div>'; }
      else {
        wrap.innerHTML = `<table class="data-table"><thead><tr><th>Source</th><th>Chunk</th><th>Score</th><th>Excerpt</th></tr></thead><tbody>${cits.map(c => `<tr><td>${esc(c.source_name || c.source || '—')}</td><td>${esc(c.chunk_index ?? '—')}</td><td>${esc((c.score ?? 0).toFixed ? c.score.toFixed(3) : c.score)}</td><td>${esc((c.excerpt || c.content || '').slice(0,180))}</td></tr>`).join('')}</tbody></table>`;
      }
      setMsg('rag-msg', `Retrieved ${cits.length} citation(s).`, 'success');
    } catch (err) {
      setMsg('rag-msg', err.message || 'RAG query failed.', 'error');
    }
  }

  async function handleRagIngest(e) {
    e.preventDefault();
    const caseId = (document.getElementById('rag-ingest-case')?.value || '').trim();
    const source = (document.getElementById('rag-ingest-source')?.value || '').trim();
    const text = (document.getElementById('rag-ingest-text')?.value || '').trim();
    if (!caseId || !source || !text) { setMsg('rag-ingest-msg', 'Case ID, source name, and text are required.', 'error'); return; }
    setMsg('rag-ingest-msg', 'Ingesting text…');
    try {
      const res = await API.ragIngestText({ case_id: caseId, source_name: source, text });
      setMsg('rag-ingest-msg', `Ingested ${res.chunks_indexed ?? res.indexed ?? 0} chunk(s) for ${caseId}.`, 'success');
      document.getElementById('rag-ingest-text').value = '';
      loadRagStatus().catch(()=>{});
    } catch (err) {
      setMsg('rag-ingest-msg', err.message || 'Ingest failed.', 'error');
    }
  }

  async function loadIntelligence() {
    const tbody = document.getElementById('intel-table-body');
    if (!tbody) return;
    try {
      const rows = await API.intelligence();
      if (!rows.length) { tbody.innerHTML = '<tr><td colspan="6" class="table-empty">No intelligence entries found.</td></tr>'; return; }
      tbody.innerHTML = rows.slice(0, 100).map(r => `<tr><td>${esc(r.entity_id)}</td><td>${esc(r.category)}</td><td>${esc(r.severity)}</td><td>${esc(r.title)}</td><td>${esc(r.source)}</td><td>${esc(fmtDate(r.received_at))}</td></tr>`).join('');
    } catch (err) {
      tbody.innerHTML = `<tr><td colspan="6" class="table-empty">Could not load intelligence entries: ${esc(err.message || err)}</td></tr>`;
    }
  }

  async function loadAgents() {
    const sel = document.getElementById('agent-select');
    try {
      const agents = await API.agents();
      if (sel) sel.innerHTML = agents.length ? agents.map(a => `<option value="${esc(a.name || a)}">${esc(a.name || a)}${a.description ? ' — ' + esc(a.description).slice(0,60) : ''}</option>`).join('') : '<option value="">No agents available</option>';
    } catch (err) {
      if (sel) sel.innerHTML = `<option value="">Unavailable: ${esc(err.message||err)}</option>`;
    }
  }

  async function handleAgentRun() {
    const name = (document.getElementById('agent-select')?.value || '').trim();
    const goal = (document.getElementById('agent-goal')?.value || '').trim();
    const caseId = (document.getElementById('agent-case-id')?.value || '').trim() || null;
    const entityId = (document.getElementById('agent-entity-id')?.value || '').trim() || null;
    if (!name || !goal) { setMsg('agent-msg', 'Select an agent and enter a goal.', 'error'); return; }
    setMsg('agent-msg', `Running ${name}…`);
    try {
      const res = await API.runAgent(name, { goal, case_id: caseId, entity_id: entityId, question: goal, context: {} });
      document.getElementById('agent-result').textContent = JSON.stringify(res, null, 2);
      setMsg('agent-msg', `Agent ${name} completed.`, 'success');
    } catch (err) {
      setMsg('agent-msg', err.message || 'Agent run failed.', 'error');
      document.getElementById('agent-result').textContent = err.message || String(err);
    }
  }

  async function loadRules() {
    const tbody = document.getElementById('rules-table-body');
    if (!tbody) return;
    try {
      const res = await API.rules();
      const rules = res.rules || res || {};
      const entries = Object.entries(rules);
      if (!entries.length) { tbody.innerHTML = '<tr><td colspan="5" class="table-empty">No rules found.</td></tr>'; return; }
      tbody.innerHTML = entries.map(([id, r]) => {
        const enabled = r && typeof r === 'object' ? r.enabled !== false : true;
        const desc = r?.description || '';
        const typ = r?.typology || '';
        return `<tr><td><strong>${esc(id)}</strong></td><td>${enabled ? '<span class="status-pill ok"><span class="status-dot"></span>Enabled</span>' : '<span class="status-pill warn"><span class="status-dot"></span>Disabled</span>'}</td><td>${esc(desc)}</td><td>${esc(typ)}</td><td><button class="btn secondary btn-sm" data-rule-toggle="${esc(id)}" data-rule-enabled="${enabled ? '1':'0'}">${enabled ? 'Disable' : 'Enable'}</button></td></tr>`;
      }).join('');
    } catch (err) {
      tbody.innerHTML = `<tr><td colspan="5" class="table-empty">Could not load rules: ${esc(err.message||err)}</td></tr>`;
    }
  }

  async function handleRuleToggle(ruleId, currentlyEnabled) {
    if (!ruleId) return;
    const next = !currentlyEnabled;
    const ok = window.confirm(`${next ? 'Enable' : 'Disable'} ${ruleId}? This affects detection behavior for future pipeline runs.`);
    if (!ok) return;
    try {
      await API.rulePatch(ruleId, { enabled: next });
      setMsg('rules-msg', `${ruleId} ${next ? 'enabled' : 'disabled'}.`, 'success');
      await loadRules();
    } catch (err) {
      setMsg('rules-msg', err.message || 'Rule update failed (admin/compliance role required).', 'error');
    }
  }

  async function loadAudit() {
    const tbody = document.getElementById('audit-table-body');
    if (!tbody) return;
    try {
      const rows = await API.audit(100);
      if (!rows.length) { tbody.innerHTML = '<tr><td colspan="5" class="table-empty">No audit records found.</td></tr>'; return; }
      tbody.innerHTML = rows.slice(0,100).map(r => `<tr><td>${esc(fmtDate(r.created_at))}</td><td>${esc(r.actor||'—')}</td><td>${esc(r.action||'—')}</td><td>${esc(r.case_id||'—')}</td><td><code style="white-space:pre-wrap">${esc(JSON.stringify(r.detail||{}).slice(0,180))}</code></td></tr>`).join('');
    } catch (err) {
      tbody.innerHTML = `<tr><td colspan="5" class="table-empty">Could not load audit log: ${esc(err.message||err)}</td></tr>`;
    }
  }

  async function loadSystemStatus() {
    const set = (id,v) => { const el = document.getElementById(id); if (el) el.textContent = v; };
    try { const h = await API.health(); set('status-health', h?.status || (h ? 'ok' : 'unavailable')); } catch(e){ set('status-health','unavailable'); }
    try { const m = await API.mcpStatus(); set('status-mcp', m?.server_name ? `available (${m.tool_count ?? '?'} tools)` : 'unavailable'); } catch(e){ set('status-mcp','unavailable'); }
    try { const g = await API.graphStatus(); set('status-graph', g ? (g.validation_issues?.length ? 'issues' : 'ready') : 'unavailable'); } catch(e){ set('status-graph','unavailable'); }
    loadRagStatus().catch(()=>{});
  }
  async function loadUsers() {
    try {
      const users = await API.users();
      const tbody = $('#users-table-body');
      if (!tbody) return;
      if (!Array.isArray(users) || users.length === 0) {
        tbody.innerHTML = '<tr><td colspan="4" class="table-empty">No users available.</td></tr>';
        return;
      }
      tbody.innerHTML = users.map(u => {
        const name = u.display_name || u.username;
        const initial = (name || 'U').charAt(0).toUpperCase();
        const roles = (u.roles || []).map(r => `<span class="role-chip">${esc(r)}</span>`).join(' ');
        const isSelf = state.user && u.username === state.user.username;
        return `
          <tr>
            <td>
              <div class="user-cell">
                <div class="avatar">${esc(initial)}</div>
                <div>
                  <div class="user-name">${esc(name)} ${isSelf ? '<span class="muted" style="font-weight:500">(you)</span>' : ''}</div>
                  <div class="user-sub">${esc(u.username || '')}</div>
                </div>
              </div>
            </td>
            <td>${esc(u.email || '—')}</td>
            <td>${roles || '—'}</td>
            <td><span class="status-pill ok"><span class="status-dot"></span>Active</span></td>
          </tr>`;
      }).join('');
    } catch (err) {
      // For non-admin roles, keep the current-user fallback table.
      console.info('Users list unavailable:', err.message);
    }
  }

  // ---------- Command palette ----------
  const commands = [
    { label: 'Go to Dashboard', hint: 'Page', run: () => setRoute('dashboard') },
    { label: 'Go to Analytics', hint: 'Page', run: () => setRoute('analytics') },
    { label: 'Go to AI Assistant', hint: 'Page', run: () => setRoute('assistant') },
    { label: 'Go to Cases & Reports', hint: 'Page', run: () => setRoute('reports') },
    { label: 'Go to Evidence & RAG', hint: 'Page', run: () => setRoute('evidence') },
    { label: 'Go to Agents & Rules', hint: 'Page', run: () => setRoute('agents') },
    { label: 'Go to Users & Audit', hint: 'Page', run: () => setRoute('users') },
    { label: 'Go to Settings', hint: 'Page', run: () => setRoute('settings') },
    { label: 'Open Profile Settings', hint: 'Settings', run: () => setRoute('settings', { settingsTab: 'profile' }) },
    { label: 'Open Security Settings', hint: 'Settings', run: () => setRoute('settings', { settingsTab: 'security' }) },
    { label: 'Open Preferences', hint: 'Settings', run: () => setRoute('settings', { settingsTab: 'preferences' }) },
    { label: 'Refresh Data', hint: 'Action', run: () => loadAll() },
    { label: 'Toggle Theme', hint: 'Action', run: () => cycleTheme() },
    { label: 'Log Out', hint: 'Action', run: () => logout() },
  ];

  function openCmd() {
    const palette = $('#cmd-palette');
    palette.setAttribute('aria-hidden', 'false');
    $('#cmd-input').value = '';
    renderCmdList('');
    setTimeout(() => $('#cmd-input').focus(), 30);
  }
  function closeCmd() {
    $('#cmd-palette').setAttribute('aria-hidden', 'true');
  }
  function renderCmdList(filter) {
    const q = String(filter || '').toLowerCase().trim();
    const items = commands.filter(c => c.label.toLowerCase().includes(q));
    const list = $('#cmd-list');
    if (!items.length) {
      list.innerHTML = '<li class="cmd-item"><span class="cmd-item-left">No results</span></li>';
      return;
    }
    list.innerHTML = items.map((c, i) => `
      <li class="cmd-item ${i === 0 ? 'active' : ''}" data-cmd-index="${i}">
        <span class="cmd-item-left">${esc(c.label)}</span>
        <span class="cmd-item-type">${esc(c.hint)}</span>
      </li>
    `).join('');
    list._items = items;
  }
  function runActiveCmd() {
    const list = $('#cmd-list');
    const active = list.querySelector('.cmd-item.active') || list.querySelector('.cmd-item');
    if (!active) return;
    const idx = Number(active.dataset.cmdIndex);
    const items = list._items || [];
    const cmd = items[idx];
    if (cmd) { closeCmd(); cmd.run(); }
  }
  function moveCmd(delta) {
    const list = $('#cmd-list');
    const items = Array.from(list.querySelectorAll('.cmd-item[data-cmd-index]'));
    if (!items.length) return;
    let idx = items.findIndex(el => el.classList.contains('active'));
    idx = idx < 0 ? 0 : idx + delta;
    if (idx < 0) idx = items.length - 1;
    if (idx >= items.length) idx = 0;
    items.forEach((el, i) => el.classList.toggle('active', i === idx));
    items[idx].scrollIntoView({ block: 'nearest' });
  }
  // ---------- Event wiring ----------
  function bindEvents() {
    // Login
    $('#login-form').addEventListener('submit', handleLoginSubmit);
    $('#login-bootstrap').addEventListener('click', handleBootstrap);

    // Assistant / RAG / Agents / Audit
    const assistantForm = document.getElementById('assistant-form');
    if (assistantForm) assistantForm.addEventListener('submit', handleAssistantAsk);
    const assistantClear = document.getElementById('assistant-clear-btn');
    if (assistantClear) assistantClear.addEventListener('click', () => { const mm = document.getElementById('assistant-messages'); if (mm) mm.innerHTML = '<div class="assistant-empty"><strong>Conversation cleared</strong><p class="muted">Ask a new question. Previous answers are not stored as case records.</p></div>'; setMsg('assistant-msg',''); });
    const ragBtn = document.getElementById('rag-query-btn');
    if (ragBtn) ragBtn.addEventListener('click', handleRagQuery);
    const ragIngest = document.getElementById('rag-ingest-form');
    if (ragIngest) ragIngest.addEventListener('submit', handleRagIngest);
    const intelRefresh = document.getElementById('intel-refresh-btn');
    if (intelRefresh) intelRefresh.addEventListener('click', () => loadIntelligence());
    const agentRunBtn = document.getElementById('agent-run-btn');
    if (agentRunBtn) agentRunBtn.addEventListener('click', handleAgentRun);
    const agentsRefresh = document.getElementById('agents-refresh-btn');
    if (agentsRefresh) agentsRefresh.addEventListener('click', () => { loadAgents(); loadSystemStatus(); });
    const rulesRefresh = document.getElementById('rules-refresh-btn');
    if (rulesRefresh) rulesRefresh.addEventListener('click', () => loadRules());
    const auditRefresh = document.getElementById('audit-refresh-btn');
    if (auditRefresh) auditRefresh.addEventListener('click', () => loadAudit());
    $('#toggle-password').addEventListener('click', () => {
      const input = $('#login-pass');
      const btn = $('#toggle-password');
      const show = input.type === 'password';
      input.type = show ? 'text' : 'password';
      btn.setAttribute('aria-pressed', String(show));
      btn.setAttribute('aria-label', show ? 'Hide password' : 'Show password');
    });
    $('#forgot-password').addEventListener('click', () => {
      const msg = $('#login-msg');
      msg.className = 'form-message';
      msg.textContent = 'Password reset is managed by your administrator. Contact your compliance admin to reset your credentials.';
      showToast({ kind: 'info', title: 'Password assistance', message: 'Contact your administrator to reset your password.' });
    });

    // Sidebar / nav
    $('#sidebar-collapse').addEventListener('click', toggleSidebar);
    $('#mobile-menu-btn').addEventListener('click', openSidebarMobile);
    $('#sidebar-overlay').addEventListener('click', closeSidebarMobile);
    $$('.nav-item[data-route]').forEach(btn => {
      btn.addEventListener('click', () => setRoute(btn.dataset.route));
    });
    const sidebarUser = document.querySelector('.sidebar-user');
    if (sidebarUser) {
      sidebarUser.style.cursor = 'pointer';
      sidebarUser.title = 'Open profile settings';
      sidebarUser.addEventListener('click', () => setRoute('settings', { settingsTab: 'profile' }));
      sidebarUser.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); setRoute('settings', { settingsTab: 'profile' }); }
      });
      sidebarUser.setAttribute('role', 'button');
      sidebarUser.setAttribute('tabindex', '0');
    }
    $('#sidebar-logout').addEventListener('click', () => logout());

    // Topbar
    $('#refresh-btn').addEventListener('click', () => loadAll());
    $('#notif-btn').addEventListener('click', (e) => { e.stopPropagation(); toggleDropdown('notif-menu', $('#notif-btn')); });
    $('#profile-trigger').addEventListener('click', (e) => { e.stopPropagation(); toggleDropdown('profile-menu', $('#profile-trigger')); });
    $('#mark-notifs-read').addEventListener('click', (e) => { e.preventDefault(); markNotificationsRead(); });
    $('#menu-logout').addEventListener('click', () => logout());
    $('#menu-theme-toggle').addEventListener('click', () => { cycleTheme(); showToast({ kind: 'info', title: 'Theme updated', message: `Theme set to ${state.prefs.theme}.` }); });

    // Profile dropdown route links
    $$('[data-route-link]').forEach(el => {
      el.addEventListener('click', (e) => {
        const route = el.dataset.routeLink;
        if (route) { e.preventDefault(); setRoute(route); }
      });
    });

    // Global search -> command palette
    $('#global-search').addEventListener('focus', () => { openCmd(); $('#global-search').blur(); });
    $('#global-search').addEventListener('keydown', (e) => {
      if (e.key === 'Enter') { e.preventDefault(); openCmd(); }
    });

    // Notifications list click
    $('#notif-list').addEventListener('click', (e) => {
      const item = e.target.closest('.notif-item');
      if (!item) return;
      const entity = item.dataset.entity;
      const route = item.dataset.route;
      closeAllDropdowns();
      markNotificationsRead();
      if (entity) openEntity(entity);
      else if (route) setRoute(route);
    });

    // Cases filter / txn search
    $('#case-filter').addEventListener('input', debounce((e) => renderCases(state.cases, e.target.value), 150));
    $('#txn-search').addEventListener('input', debounce((e) => renderTransactions(state.transactions, e.target.value), 150));

    // Open alerts panel button
    $('#open-alerts-panel').addEventListener('click', () => setRoute('reports'));

    // Action queue
    $$('#queue-segmented [data-queue-tab]').forEach(btn => {
      btn.addEventListener('click', () => setQueueTab(btn.dataset.queueTab));
    });
    const qrb = $('#queue-refresh-btn');
    if (qrb) qrb.addEventListener('click', () => refreshQueue());

    // Slide-over
    $('#slide-close').addEventListener('click', closeSlide);
    $('#slideover').addEventListener('click', (e) => { if (e.target === $('#slideover')) closeSlide(); });

    // Command palette
    $('#cmd-palette').addEventListener('click', (e) => { if (e.target === $('#cmd-palette')) closeCmd(); });
    $('#cmd-input').addEventListener('input', (e) => renderCmdList(e.target.value));
    $('#cmd-input').addEventListener('keydown', (e) => {
      if (e.key === 'ArrowDown') { e.preventDefault(); moveCmd(1); }
      if (e.key === 'ArrowUp') { e.preventDefault(); moveCmd(-1); }
      if (e.key === 'Enter') { e.preventDefault(); runActiveCmd(); }
      if (e.key === 'Escape') { e.preventDefault(); closeCmd(); }
    });
    $('#cmd-list').addEventListener('mousemove', (e) => {
      const item = e.target.closest('.cmd-item[data-cmd-index]');
      if (!item) return;
      $$('#cmd-list .cmd-item').forEach(el => el.classList.toggle('active', el === item));
    });
    $('#cmd-list').addEventListener('click', (e) => {
      const item = e.target.closest('.cmd-item[data-cmd-index]');
      if (!item) return;
      $$('#cmd-list .cmd-item').forEach(el => el.classList.toggle('active', el === item));
      runActiveCmd();
    });

    // Settings
    $$('.settings-nav-item').forEach(btn => {
      btn.addEventListener('click', () => setSettingsTab(btn.dataset.settingsTab));
    });
    $('#profile-form').addEventListener('submit', handleProfileSave);
    $('#password-form').addEventListener('submit', handlePasswordChange);

    // PII tool
    const piiScanBtn = $('#pii-scan-btn');
    if (piiScanBtn) piiScanBtn.addEventListener('click', handlePiiScan);
    const piiClearBtn = $('#pii-clear-btn');
    if (piiClearBtn) piiClearBtn.addEventListener('click', () => {
      const input = $('#pii-scan-input'); if (input) input.value = '';
      const out = $('#pii-redacted-output'); if (out) out.textContent = 'Redacted text will appear here.';
      const list = $('#pii-findings-list'); if (list) list.innerHTML = '<li class="muted">No scan run yet.</li>';
      const count = $('#pii-findings-count'); if (count) count.textContent = '0';
      const msg = $('#pii-scan-msg'); if (msg) { msg.className = 'form-message'; msg.textContent = ''; }
    });
    const piiCopyBtn = $('#pii-copy-btn');
    if (piiCopyBtn) piiCopyBtn.addEventListener('click', () => {
      const out = $('#pii-redacted-output');
      const text = out ? out.textContent : '';
      if (!text) return;
      navigator.clipboard?.writeText(text).then(() => {
        showToast({ kind: 'success', title: 'Copied', message: 'Redacted text copied to clipboard.' });
      }).catch(() => {});
    });

    // Theme segmented
    $$('#theme-segmented .segmented-btn').forEach(btn => {
      btn.addEventListener('click', () => {
        applyTheme(btn.dataset.themeChoice);
        persistPrefs();
        // persist to backend (best effort)
        if (state.user && store.getToken()) {
          API.updateMe({ display_name: state.user.display_name || state.user.username, email: state.user.email || '', theme_preference: state.prefs.theme }).catch(() => {});
        }
      });
    });

    // Preferences
    $('#pref-compact-sidebar').addEventListener('change', (e) => {
      state.prefs.compactSidebar = e.target.checked;
      document.body.classList.toggle('sidebar-collapsed', state.prefs.compactSidebar);
      persistPrefs();
    });
    $('#pref-live-refresh').addEventListener('change', (e) => {
      state.prefs.liveRefresh = e.target.checked;
      persistPrefs();
      if (state.prefs.liveRefresh) startLiveUpdates();
      else { if (state.refreshTimer) { clearInterval(state.refreshTimer); state.refreshTimer = null; } }
      showToast({ kind: 'info', title: 'Preference saved', message: state.prefs.liveRefresh ? 'Live refresh enabled.' : 'Live refresh paused.' });
    });

    // Password visibility toggles in settings
    $$('.pw-toggle').forEach(btn => {
      btn.addEventListener('click', () => {
        const id = btn.dataset.target;
        const input = id ? document.getElementById(id) : btn.parentElement.querySelector('input');
        if (!input) return;
        const show = input.type === 'password';
        input.type = show ? 'text' : 'password';
        btn.setAttribute('aria-label', show ? 'Hide password' : 'Show password');
      });
    });

    // Delegated clicks (entity rows, triage, STR, EDD approvals, copy)
    document.addEventListener('click', (e) => {
      const triageBtn = e.target.closest('[data-triage-id]');
      if (triageBtn) {
        e.preventDefault();
        const id = Number(triageBtn.dataset.triageId);
        const entityId = triageBtn.dataset.triageEntity;
        handleTriage(id, entityId);
        return;
      }

      const eddApprove = e.target.closest('[data-edd-approve]');
      if (eddApprove) {
        e.preventDefault();
        handleEddApprove(eddApprove.dataset.eddApprove, eddApprove.dataset.eddLabel || '');
        return;
      }
      const eddExecute = e.target.closest('[data-edd-execute]');
      if (eddExecute) {
        e.preventDefault();
        handleEddExecute(eddExecute.dataset.eddExecute, eddExecute.dataset.eddLabel || '');
        return;
      }
      const strSubmit = e.target.closest('[data-str-submit]');
      if (strSubmit) {
        e.preventDefault();
        handleStrSubmit(strSubmit.dataset.strSubmit, strSubmit.dataset.strCase || '');
        return;
      }
      const strAck = e.target.closest('[data-str-ack]');
      if (strAck) {
        e.preventDefault();
        handleStrAcknowledge(strAck.dataset.strAck);
        return;
      }
      const strOutcome = e.target.closest('[data-str-outcome]');
      if (strOutcome) {
        e.preventDefault();
        handleStrOutcome(strOutcome.dataset.strOutcome);
        return;
      }
      const caseTrace = e.target.closest('[data-case-trace]');
      if (caseTrace) {
        e.preventDefault();
        selectCase(caseTrace.dataset.caseTrace);
        return;
      }

      const ruleToggle = e.target.closest('[data-rule-toggle]');
      if (ruleToggle) {
        e.preventDefault();
        handleRuleToggle(ruleToggle.dataset.ruleToggle, ruleToggle.dataset.ruleEnabled === '1');
        return;
      }

      const strBtn = e.target.closest('[data-case-str]');
      if (strBtn) {
        e.preventDefault();
        const caseId = strBtn.dataset.caseStr;
        selectCase(caseId);
        openSTR(caseId);
        return;
      }

      const openStrBtn = e.target.closest('#open-str-btn[data-case-id]');
      if (openStrBtn) {
        e.preventDefault();
        const caseId = openStrBtn.dataset.caseId;
        selectCase(caseId);
        openSTR(caseId);
        return;
      }

      const copyBtn = e.target.closest('[data-copy]');
      if (copyBtn) {
        e.preventDefault();
        navigator.clipboard?.writeText(copyBtn.dataset.copy || '').then(() => {
          showToast({ kind: 'success', title: 'Copied', message: 'Copied to clipboard.' });
        }).catch(() => {});
        return;
      }

      const entityEl = e.target.closest('[data-entity]');
      if (entityEl && !e.target.closest('[data-case-str]') && !e.target.closest('[data-triage-id]')) {
        const entityId = entityEl.dataset.entity;
        if (entityId) {
          e.preventDefault();
          openEntity(entityId);
        }
      }
    });

    // Close dropdowns on outside click
    document.addEventListener('click', (e) => {
      if (!e.target.closest('.profile-wrap') && !e.target.closest('.notif-wrap')) closeAllDropdowns();
    });

    // Keyboard shortcuts
    document.addEventListener('keydown', (e) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        if ($('#cmd-palette').getAttribute('aria-hidden') === 'false') closeCmd();
        else openCmd();
        return;
      }
      if (e.key === 'Escape') {
        closeCmd();
        closeSlide();
        closeAllDropdowns();
        closeSidebarMobile();
      }
    });

    // Resize charts
    window.addEventListener('resize', debounce(() => {
      Object.values(state.charts).forEach(ch => { try { ch.resize(); } catch {} });
    }, 150));

    // System theme changes
    if (window.matchMedia) {
      window.matchMedia('(prefers-color-scheme: light)').addEventListener('change', () => {
        if (state.prefs.theme === 'system') applyTheme('system');
      });
    }

    // Hash routing
    window.addEventListener('hashchange', handleHashRoute);
  }

  async function handleTriage(findingId, entityId) {
    if (!findingId) return;
    const choice = window.prompt('Triage action: ACKNOWLEDGED, DISMISSED, or ESCALATED', 'ESCALATED');
    if (!choice) return;
    const status = choice.trim().toUpperCase();
    if (!['ACKNOWLEDGED', 'DISMISSED', 'ESCALATED'].includes(status)) {
      showToast({ kind: 'error', title: 'Invalid action', message: 'Use ACKNOWLEDGED, DISMISSED, or ESCALATED.' });
      return;
    }
    const reason = window.prompt('Reason / evidence note (optional):', '') || '';
    try {
      const res = await API.triage(findingId, { status, reason });
      showToast({ kind: 'success', title: 'Finding updated', message: `${status} recorded.${res.case_id ? ` Case: ${res.case_id}` : ''}` });
      await loadAll({ silent: true });
      if (res.case_id) await selectCase(res.case_id);
      if (entityId) openEntity(entityId);
    } catch (err) {
      showToast({ kind: 'error', title: 'Triage failed', message: err.message || 'Unable to update finding.' });
    }
  }

  async function handleEddApprove(id, label) {
    if (!id) return;
    const ok = window.confirm(`Approve EDD action ${label || '#' + id}?\n\nHuman approval gate: this approves the request but DOES NOT execute it.\nExecution is a separate explicit action and is audited.`);
    if (!ok) return;
    queueMsg('Submitting approval…');
    try {
      await API.eddApprove(id);
      showToast({ kind: 'success', title: 'EDD approved', message: `Action #${id} approved. Execution still requires an explicit step.` });
      queueMsg(`EDD #${id} approved (not executed).`, 'success');
      await refreshQueue({ silent: true });
    } catch (err) {
      queueMsg(err.message || 'Approval failed.', 'error');
      showToast({ kind: 'error', title: 'Approval failed', message: err.message || 'Could not approve action.' });
    }
  }

  async function handleEddExecute(id, label) {
    if (!id) return;
    const ok = window.confirm(`Execute EDD action ${label || '#' + id}?\n\nThis applies the enforcement action (e.g., BLOCK/RESTRICT) and writes an audit record. Proceed only with proper authority.`);
    if (!ok) return;
    queueMsg('Executing approved action…');
    try {
      await API.eddExecute(id);
      showToast({ kind: 'warn', title: 'EDD executed', message: `Action #${id} executed and audited.` });
      queueMsg(`EDD #${id} executed.`, 'success');
      await refreshQueue({ silent: true });
    } catch (err) {
      queueMsg(err.message || 'Execution failed.', 'error');
      showToast({ kind: 'error', title: 'Execution failed', message: err.message || 'Could not execute action.' });
    }
  }

  async function handleStrSubmit(id, caseId) {
    if (!id) return;
    const ref = window.prompt('Regulator reference (required to mark as FILED):', `REG-${new Date().toISOString().slice(0,10).replace(/-/g,'')}-${id}`);
    if (!ref) return;
    try {
      await API.strSubmit(id, { regulator_ref: ref.trim() });
      showToast({ kind: 'success', title: 'STR submitted', message: `Filing #${id} marked FILED (${ref.trim()}).` });
      if (caseId) await selectCase(caseId);
      await refreshQueue({ silent: true });
    } catch (err) {
      showToast({ kind: 'error', title: 'Submit failed', message: err.message || 'Could not submit filing.' });
    }
  }

  async function handleStrAcknowledge(id) {
    if (!id) return;
    try {
      await API.strAcknowledge(id);
      showToast({ kind: 'success', title: 'STR acknowledged', message: `Filing #${id} marked ACKNOWLEDGED.` });
      await refreshQueue({ silent: true });
    } catch (err) {
      showToast({ kind: 'error', title: 'Acknowledge failed', message: err.message || 'Could not acknowledge filing.' });
    }
  }

  async function handleStrOutcome(id) {
    if (!id) return;
    const outcome = window.prompt('Outcome (PROSECUTED, CLOSED_NO_ACTION, UNDER_INVESTIGATION):', 'UNDER_INVESTIGATION');
    if (!outcome) return;
    const normalized = outcome.trim().toUpperCase();
    if (!['PROSECUTED','CLOSED_NO_ACTION','UNDER_INVESTIGATION'].includes(normalized)) {
      showToast({ kind: 'error', title: 'Invalid outcome', message: 'Use PROSECUTED, CLOSED_NO_ACTION, or UNDER_INVESTIGATION.' });
      return;
    }
    const notes = window.prompt('Outcome notes (optional):', '') || '';
    try {
      await API.strOutcome(id, { outcome: normalized, notes });
      showToast({ kind: 'success', title: 'Outcome recorded', message: `Filing #${id} marked ${normalized}.` });
      await refreshQueue({ silent: true });
    } catch (err) {
      showToast({ kind: 'error', title: 'Outcome failed', message: err.message || 'Could not record outcome.' });
    }
  }

  // ---------- Init ----------
  async function init() {
    applyPrefs();
    bindEvents();
    renderNotifications();

    const token = store.getToken();
    if (!token) {
      showLogin();
      // still allow hash to be set later
      return;
    }

    try {
      const user = await API.me();
      setUserUI(user);
      store.setSession(token, user, store.getRemember());
      if (user.theme_preference && ['light', 'dark', 'system'].includes(user.theme_preference)) {
        // respect saved preference if user hasn't locally chosen differently
        if (!store.getPrefs().theme) {
          state.prefs.theme = user.theme_preference;
          applyTheme(state.prefs.theme);
        }
      }
      showApp();
      handleHashRoute();
      await loadAll({ silent: true });
      startLiveUpdates();
    } catch (err) {
      console.warn('Session restore failed', err);
      store.clearSession();
      showLogin();
    }
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();

})();
