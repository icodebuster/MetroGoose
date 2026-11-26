/**
 * The rules behind <FilterBuilder>: which operators each field type offers, whether a rule is complete,
 * a pure test of one record against a filter, and the plain-language summary. No Vue in here, so a list,
 * a store or a test can use it without the component.
 *   import { matchesFilter, cleanFilter, describeFilter } from '@/components/ui/filterRules'
 *   const shown = leads.filter((lead) => matchesFilter(lead, filter, FIELDS))
 * filter: { match: 'all' | 'any', rules: [{ field, op, value }] }. A rule may also be a group, { match, rules }, one level deep.
 * fields: [{ key, label, type: 'text' | 'number' | 'money' | 'date' | 'select' | 'boolean', options?, get? }]
 *   options: strings or { label, value }. get: (record) => value reads a derived value; without it record[key] is used.
 * Incomplete rules (no field, or no value yet) are skipped everywhere, so a half-built row never hides a record.
 * Text is compared without case. Dates are ISO strings ('2026-10-06') compared by day; "in the last N days" counts back
 * from opts.today (default: the prototype's TODAY). A select field may hold one value or an array of them.
 */
import { TODAY, addDays, fmt, parseAny } from '@/lib/dates'
import { money } from '@/lib/format'

/** label: what the operator menu shows. say: how the summary reads it. input: the value control it needs when it is not the type's own. */
const OPS = {
  contains: { label: 'contains', say: 'contains' },
  not_contains: { label: 'does not contain', say: 'does not contain' },
  is: { label: 'is', say: 'is' },
  is_not: { label: 'is not', say: 'is not' },
  starts_with: { label: 'starts with', say: 'starts with' },
  ends_with: { label: 'ends with', say: 'ends with' },
  eq: { label: '= equals', say: 'is' },
  neq: { label: '≠ does not equal', say: 'is not' },
  gt: { label: '> more than', say: 'is over' },
  gte: { label: '≥ at least', say: 'is at least' },
  lt: { label: '< less than', say: 'is under' },
  lte: { label: '≤ at most', say: 'is at most' },
  between: { label: 'between', say: 'is between', input: 'pair' },
  before: { label: 'before', say: 'is before' },
  after: { label: 'after', say: 'is after' },
  last_days: { label: 'in the last', say: 'is in the last', input: 'days' },
  next_days: { label: 'in the next', say: 'is in the next', input: 'days' },
  any_of: { label: 'is any of', say: 'is any of', input: 'options' },
  none_of: { label: 'is none of', say: 'is none of', input: 'options' },
  empty: { label: 'is empty', say: 'is empty', input: 'none' },
  not_empty: { label: 'is not empty', say: 'is not empty', input: 'none' },
}
const NUMERIC = ['eq', 'neq', 'gt', 'gte', 'lt', 'lte', 'between', 'empty', 'not_empty']
/** Operator keys per field type, in menu order. The first one is the default for a new row. */
export const OPERATORS = {
  text: ['contains', 'not_contains', 'is', 'is_not', 'starts_with', 'ends_with', 'empty', 'not_empty'],
  number: NUMERIC,
  money: NUMERIC,
  date: ['is', 'before', 'after', 'between', 'last_days', 'next_days', 'empty', 'not_empty'],
  select: ['is', 'is_not', 'any_of', 'none_of', 'empty', 'not_empty'],
  boolean: ['is'],
}

export const isGroup = (node) => !!node && Array.isArray(node.rules)
export const fieldOf = (fields, key) => (fields || []).find((f) => f.key === key)
const typeOf = (field) => (OPERATORS[field?.type] ? field.type : 'text')
/** [{ key, label }] for a field's operator menu. */
export const operatorsFor = (field) => OPERATORS[typeOf(field)].map((key) => ({ key, label: OPS[key].label }))
export const operatorLabel = (op) => OPS[op]?.label || String(op ?? '')

/**
 * The value control a rule needs: 'text' | 'number' | 'money' | 'date' | 'option' | 'options' | 'bool' | 'days' | 'none',
 * or for "between": 'numberpair' | 'moneypair' | 'daterange'.
 */
export function inputFor(field, op) {
  const type = typeOf(field), special = OPS[op]?.input
  if (special === 'pair') return type === 'date' ? 'daterange' : `${type}pair`
  if (special) return special
  return type === 'select' ? 'option' : type === 'boolean' ? 'bool' : type
}
/** The empty value for a control: what a new row starts with. */
export function emptyValue(input) {
  return { text: '', date: '', option: '', options: [], numberpair: [null, null], moneypair: [null, null], daterange: null, days: 30, bool: true }[input] ?? null
}
/** A new rule for a field: its first operator and an empty value. */
export function newRule(field) {
  const op = OPERATORS[typeOf(field)][0]
  return { field: field?.key ?? '', op, value: emptyValue(inputFor(field, op)) }
}
/** Carry a value over when the operator changes ("=" to "between" keeps the number as the lower end). */
export function convertValue(value, from, to) {
  if (from === to) return value
  const single = Array.isArray(value) ? value[0] : value
  if (to === 'numberpair' || to === 'moneypair') return [Number.isFinite(single) ? single : null, null]
  if (to === 'options') return value == null || value === '' ? [] : [single]
  if (to === 'option' && from === 'options') return single ?? ''
  if ((to === 'number' || to === 'money') && (from === 'numberpair' || from === 'moneypair')) return Number.isFinite(single) ? single : null
  return emptyValue(to)
}

const day = (v) => { const d = parseAny(v); return d ? new Date(d.getFullYear(), d.getMonth(), d.getDate()) : null }
const blank = (v) => v == null || v === '' || (Array.isArray(v) && !v.length) || (typeof v === 'number' && Number.isNaN(v))
const same = (a, b) => String(a) === String(b)

/** Is the rule ready to use? A group is ready when at least one rule inside it is. */
export function isComplete(rule, fields) {
  if (isGroup(rule)) return rule.rules.some((r) => !isGroup(r) && isComplete(r, fields))
  const field = fieldOf(fields, rule?.field)
  if (!field || !OPERATORS[typeOf(field)].includes(rule.op)) return false
  const v = rule.value
  switch (inputFor(field, rule.op)) {
    case 'none': return true
    case 'text': return String(v ?? '').trim() !== ''
    case 'number': case 'money': return typeof v === 'number' && Number.isFinite(v)
    case 'days': return typeof v === 'number' && Number.isFinite(v) && v > 0
    case 'date': return !!day(v)
    case 'option': return !blank(v)
    case 'options': return Array.isArray(v) && v.length > 0
    case 'bool': return typeof v === 'boolean'
    case 'numberpair': case 'moneypair': return Array.isArray(v) && v.length === 2 && v.every((n) => typeof n === 'number' && Number.isFinite(n))
    case 'daterange': return Array.isArray(v) && v.length === 2 && v.every((d) => !!day(d))
    default: return false
  }
}

/** The filter with every incomplete rule, and every group left empty by that, taken out. This is what `apply` emits. */
export function cleanFilter(filter, fields) {
  const match = filter?.match === 'any' ? 'any' : 'all'
  const rules = []
  for (const r of filter?.rules || []) {
    if (!isComplete(r, fields)) continue
    rules.push(isGroup(r) ? { match: r.match === 'any' ? 'any' : 'all', rules: r.rules.filter((c) => !isGroup(c) && isComplete(c, fields)) } : r)
  }
  return { match, rules }
}
/** How many rules a filter holds, counting the ones inside groups. */
export const countRules = (filter) => (filter?.rules || []).reduce((n, r) => n + (isGroup(r) ? r.rules.length : 1), 0)

function testRule(record, rule, field, today) {
  const raw = field.get ? field.get(record) : record?.[field.key]
  const { op, value } = rule
  if (op === 'empty') return blank(raw)
  if (op === 'not_empty') return !blank(raw)
  switch (typeOf(field)) {
    case 'number': case 'money': {
      if (blank(raw)) return op === 'neq'
      const n = Number(raw)
      if (op === 'between') return n >= Math.min(value[0], value[1]) && n <= Math.max(value[0], value[1])
      return { eq: n === value, neq: n !== value, gt: n > value, gte: n >= value, lt: n < value, lte: n <= value }[op] ?? false
    }
    case 'date': {
      const d = day(raw)
      if (!d) return false
      if (op === 'between') { const a = day(value[0]), b = day(value[1]); return d >= (a < b ? a : b) && d <= (a < b ? b : a) }
      if (op === 'last_days') return d >= addDays(today, -value) && d <= today
      if (op === 'next_days') return d >= today && d <= addDays(today, value)
      const v = day(value)
      return { is: +d === +v, before: d < v, after: d > v }[op] ?? false
    }
    case 'select': {
      const have = Array.isArray(raw) ? raw : blank(raw) ? [] : [raw]
      const has = (v) => have.some((x) => same(x, v))
      return { is: has(value), is_not: !has(value), any_of: value.some?.(has), none_of: !value.some?.(has) }[op] ?? false
    }
    case 'boolean': return !!raw === value
    default: {
      const a = String(raw ?? '').trim().toLowerCase(), b = String(value).trim().toLowerCase()
      return { contains: a.includes(b), not_contains: !a.includes(b), is: a === b, is_not: a !== b, starts_with: a.startsWith(b), ends_with: a.endsWith(b) }[op] ?? false
    }
  }
}

/** Does the record pass the filter? Pure: nothing is changed. With no complete rules every record passes. */
export function matchesFilter(record, filter, fields, opts = {}) {
  const today = day(opts.today) || TODAY
  const test = (node) => (isGroup(node) ? join(node) : testRule(record, node, fieldOf(fields, node.field), today))
  const join = (group) => {
    const ready = (group.rules || []).filter((r) => isComplete(r, fields))
    if (!ready.length) return true
    return group.match === 'any' ? ready.some(test) : ready.every(test)
  }
  return join({ match: filter?.match, rules: filter?.rules || [] })
}

const optionLabel = (field, v) => {
  const o = (field.options || []).find((x) => same(typeof x === 'object' ? x.value : x, v))
  return o == null ? String(v) : typeof o === 'object' ? String(o.label ?? o.value) : String(o)
}
const numText = (n) => n.toLocaleString('en-AU', { maximumFractionDigits: 2 })
const moneyText = (n) => money(n, Number.isInteger(n) ? 0 : 2)
const dateText = (v) => fmt(day(v))
/** How a rule's value reads in a sentence: "$50,000", "Quoting, Proposal", "6 Oct 2026", "30 days". */
export function valueText(rule, field) {
  const v = rule.value
  switch (inputFor(field, rule.op)) {
    case 'none': return ''
    case 'text': return `"${String(v).trim()}"`
    case 'number': return numText(v)
    case 'money': return moneyText(v)
    case 'days': return `${numText(v)} ${v === 1 ? 'day' : 'days'}`
    case 'date': return dateText(v)
    case 'option': return optionLabel(field, v)
    case 'options': return v.map((x) => optionLabel(field, x)).join(', ')
    case 'bool': return v ? 'yes' : 'no'
    case 'numberpair': return `${numText(v[0])} and ${numText(v[1])}`
    case 'moneypair': return `${moneyText(v[0])} and ${moneyText(v[1])}`
    case 'daterange': return `${dateText(v[0])} and ${dateText(v[1])}`
    default: return String(v ?? '')
  }
}
// "Value" reads "value" mid-sentence, but an acronym such as "ABN" keeps its capitals.
const lower = (s) => (/^[A-Z][a-z]/.test(s) ? s[0].toLowerCase() + s.slice(1) : s)
/** One rule as words: "value is over $50,000". Empty when the rule is incomplete. */
export function describeRule(rule, fields) {
  if (isGroup(rule) || !isComplete(rule, fields)) return ''
  const field = fieldOf(fields, rule.field)
  return [lower(String(field.label ?? field.key)), OPS[rule.op].say, valueText(rule, field)].filter(Boolean).join(' ')
}
/**
 * The filter as a sentence: "Stage is any of Quoting, Proposal and value is over $50,000". Groups read in brackets.
 * Incomplete rules are left out; with nothing left it returns `opts.none` (default "No filters").
 */
export function describeFilter(filter, fields, opts = {}) {
  const say = (group, top) => {
    const parts = (group.rules || []).filter((r) => isComplete(r, fields)).map((r) => {
      if (!isGroup(r)) return describeRule(r, fields)
      // Brackets only where they change the meaning: a group of several rules joined the other way to the filter around it.
      const several = r.rules.filter((c) => isComplete(c, fields)).length > 1, other = (r.match === 'any') !== (group.match === 'any')
      return top && several && other ? `(${say(r, false)})` : say(r, false)
    }).filter(Boolean)
    return parts.join(group.match === 'any' ? ' or ' : ' and ')
  }
  const text = say({ match: filter?.match, rules: filter?.rules || [] }, true)
  if (!text) return opts.none ?? 'No filters'
  const i = text[0] === '(' ? 1 : 0
  return text.slice(0, i) + text[i].toUpperCase() + text.slice(i + 1)
}
