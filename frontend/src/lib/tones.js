/**
 * Tone system. Colour carries meaning only:
 * green ok/won/active, amber warning, red overdue/lost/error, blue new/in progress,
 * violet proposals/AI, teal brand/selection, orange suppliers, gray neutral.
 * Full class strings live here so Tailwind can see them. Each carries its dark: variant (teal follows the brand tokens).
 */
export const TONE = {
  gray: { badge: 'bg-gray-100 text-gray-700 ring-gray-200 dark:bg-white/10 dark:text-gray-300 dark:ring-white/15', soft: 'bg-gray-100 text-gray-700 dark:bg-white/10 dark:text-gray-300', text: 'text-gray-700 dark:text-gray-300', dot: 'bg-gray-400', bar: 'bg-gray-400', border: 'border-gray-200 dark:border-white/15' },
  green: { badge: 'bg-emerald-50 text-emerald-700 ring-emerald-200 dark:bg-emerald-500/15 dark:text-emerald-300 dark:ring-emerald-500/30', soft: 'bg-emerald-50 text-emerald-700 dark:bg-emerald-500/15 dark:text-emerald-300', text: 'text-emerald-700 dark:text-emerald-300', dot: 'bg-emerald-500', bar: 'bg-emerald-500', border: 'border-emerald-200 dark:border-emerald-500/30' },
  amber: { badge: 'bg-amber-50 text-amber-700 ring-amber-200 dark:bg-amber-500/15 dark:text-amber-300 dark:ring-amber-500/30', soft: 'bg-amber-50 text-amber-700 dark:bg-amber-500/15 dark:text-amber-300', text: 'text-amber-700 dark:text-amber-300', dot: 'bg-amber-500', bar: 'bg-amber-500', border: 'border-amber-200 dark:border-amber-500/30' },
  red: { badge: 'bg-red-50 text-red-700 ring-red-200 dark:bg-red-500/15 dark:text-red-300 dark:ring-red-500/30', soft: 'bg-red-50 text-red-700 dark:bg-red-500/15 dark:text-red-300', text: 'text-red-700 dark:text-red-300', dot: 'bg-red-500', bar: 'bg-red-500', border: 'border-red-200 dark:border-red-500/30' },
  blue: { badge: 'bg-blue-50 text-blue-700 ring-blue-200 dark:bg-blue-500/15 dark:text-blue-300 dark:ring-blue-500/30', soft: 'bg-blue-50 text-blue-700 dark:bg-blue-500/15 dark:text-blue-300', text: 'text-blue-700 dark:text-blue-300', dot: 'bg-blue-500', bar: 'bg-blue-500', border: 'border-blue-200 dark:border-blue-500/30' },
  violet: { badge: 'bg-violet-50 text-violet-700 ring-violet-200 dark:bg-violet-500/15 dark:text-violet-300 dark:ring-violet-500/30', soft: 'bg-violet-50 text-violet-700 dark:bg-violet-500/15 dark:text-violet-300', text: 'text-violet-700 dark:text-violet-300', dot: 'bg-violet-500', bar: 'bg-violet-500', border: 'border-violet-200 dark:border-violet-500/30' },
  teal: { badge: 'bg-brand-50 text-brand-700 ring-brand-200', soft: 'bg-brand-50 text-brand-700', text: 'text-brand-700', dot: 'bg-brand-500', bar: 'bg-brand-500', border: 'border-brand-200' },
  orange: { badge: 'bg-orange-50 text-orange-700 ring-orange-200 dark:bg-orange-500/15 dark:text-orange-300 dark:ring-orange-500/30', soft: 'bg-orange-50 text-orange-700 dark:bg-orange-500/15 dark:text-orange-300', text: 'text-orange-700 dark:text-orange-300', dot: 'bg-orange-500', bar: 'bg-orange-500', border: 'border-orange-200 dark:border-orange-500/30' },
}
export const tone = (t) => TONE[t] || TONE.gray

/** Status word -> tone. Used by <StatusBadge>. */
export const STATUS_TONES = {
  active: 'green', won: 'green', approved: 'green', accepted: 'green', complete: 'green', completed: 'green', done: 'green', paid: 'green', healthy: 'green', 'on track': 'green', live: 'green', connected: 'green', enabled: 'green', ok: 'green', signed: 'green', delivered: 'green', ready: 'green', passed: 'green', current: 'green', primary: 'teal',
  inactive: 'gray', draft: 'gray', archived: 'gray', closed: 'gray', disabled: 'gray', 'not started': 'gray', paused: 'gray', none: 'gray',
  new: 'blue', sent: 'blue', open: 'blue', 'in progress': 'blue', scheduled: 'blue', qualified: 'blue', qualifying: 'blue', submitted: 'blue', quoting: 'blue', planned: 'blue', info: 'blue',
  pending: 'amber', 'due soon': 'amber', 'at risk': 'amber', watch: 'amber', review: 'amber', 'in review': 'amber', 'internal review': 'amber', amended: 'amber', warning: 'amber', hold: 'amber', 'on hold': 'amber', expiring: 'amber', negotiation: 'amber', negotiating: 'amber', 'soft won': 'teal', proposal: 'violet', 'proposal sent': 'violet',
  lost: 'red', overdue: 'red', breached: 'red', failed: 'red', rejected: 'red', disqualified: 'red', declined: 'red', expired: 'red', blocked: 'red', error: 'red', 'response overdue': 'red', cancelled: 'red',
  expo: 'blue', 'm & e': 'violet', 'shared services': 'gray', permanent: 'violet', internal: 'gray', event: 'teal', standalone: 'blue', centre: 'violet', stand: 'teal', phase: 'violet', 'sub project': 'blue', client: 'teal', supplier: 'orange', venue: 'violet', agency: 'blue',
}
export const statusTone = (text) => STATUS_TONES[String(text).toLowerCase()] || 'gray'

const AV = ['#0B8A6A', '#175CD3', '#6941C6', '#C4320A', '#B54708', '#0E7090', '#C11574', '#344054', '#4E5BA6', '#067647']
export const avatarColor = (name) => AV[[...String(name)].reduce((a, c) => (a * 31 + c.charCodeAt(0)) >>> 0, 7) % AV.length]
