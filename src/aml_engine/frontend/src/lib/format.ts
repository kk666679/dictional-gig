export function fmtMoney(v: number, currency = 'USD') {
  try { return new Intl.NumberFormat('en-US', { style: 'currency', currency, maximumFractionDigits: 2 }).format(v || 0) } catch { return `${currency} ${(v || 0).toLocaleString()}` }
}
export function fmtMoneyCompact(v: number, currency = 'USD') {
  try { return new Intl.NumberFormat('en-US', { style: 'currency', currency, notation: 'compact', maximumFractionDigits: 1 }).format(v || 0) } catch { return fmtMoney(v, currency) }
}
export function fmtNum(v: number) { return new Intl.NumberFormat('en-US').format(v || 0) }
export function fmtDate(v?: string | null) {
  if (!v) return '—'
  const d = new Date(v); if (Number.isNaN(d.getTime())) return v
  return d.toLocaleString()
}
export function fmtDateShort(v?: string | null) {
  if (!v) return '—'
  const d = new Date(v); if (Number.isNaN(d.getTime())) return v
  return d.toLocaleDateString()
}
export function shortId(v?: string | null, n = 18) {
  if (!v) return '—'
  return v.length > n ? `${v.slice(0, n)}…` : v
}
export function titleCase(s?: string | null) {
  return (s || '').replaceAll('_', ' ').toLowerCase().replace(/\b\w/g, (m) => m.toUpperCase())
}
