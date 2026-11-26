/** Actions that leave the app: downloads, printing, clipboard. Each gives a toast so the click is visibly acknowledged. */
import { toast } from './ui'

const strip = (v) => (v == null ? '' : typeof v === 'object' ? JSON.stringify(v) : String(v).replace(/<[^>]+>/g, ''))
const csvCell = (v) => { const s = strip(v); return /[",\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s }

export function downloadText(filename, text, type = 'text/plain') {
  const blob = new Blob([text], { type: `${type};charset=utf-8` })
  const url = URL.createObjectURL(blob)
  const a = Object.assign(document.createElement('a'), { href: url, download: filename })
  document.body.appendChild(a); a.click(); a.remove()
  setTimeout(() => URL.revokeObjectURL(url), 2000)
}
/** rows: array of objects or arrays. columns: [{ key, label }] (optional for arrays). */
export function downloadCSV(filename, rows, columns) {
  const cols = columns || (rows[0] && !Array.isArray(rows[0]) ? Object.keys(rows[0]).map((k) => ({ key: k, label: k })) : null)
  const lines = []
  if (cols) lines.push(cols.map((c) => csvCell(c.label)).join(','))
  for (const r of rows) lines.push((cols ? cols.map((c) => r[c.key]) : r).map(csvCell).join(','))
  downloadText(filename.endsWith('.csv') ? filename : filename + '.csv', lines.join('\n'), 'text/csv')
  toast(`Exported ${rows.length} ${rows.length === 1 ? 'row' : 'rows'} to ${filename.endsWith('.csv') ? filename : filename + '.csv'}`)
}
export function downloadMarkdown(filename, text) { downloadText(filename.endsWith('.md') ? filename : filename + '.md', text, 'text/markdown'); toast(`Downloaded ${filename}`) }
export function printPage(what = 'page') { toast(`Opening the print dialog for the ${what}...`, 'info', { duration: 2000 }); setTimeout(() => window.print(), 300) }
export async function copyText(text, label = 'Copied to clipboard') {
  try { await navigator.clipboard.writeText(text); toast(label) } catch { toast('Clipboard is not available here', 'error') }
}
/** Simulated long-running job (AI review, sync, generate...). Returns a reactive-friendly promise after `ms`. */
export const wait = (ms = 900) => new Promise((r) => setTimeout(r, ms))
