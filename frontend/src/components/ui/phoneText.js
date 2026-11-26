/**
 * Phone numbers, Australia first: the rules behind <PhoneInput>. Import these to print or check a stored number anywhere else.
 *   formatPhone('+61412345678')                    // '0412 345 678'     national, the way it is written at home
 *   formatPhone('+64211234567')                    // '+64 21 123 4567'  another country keeps its code (home: 'AU' by default)
 *   formatPhone('+61395550142', { intl: true })    // '+61 3 9555 0142'
 *   parsePhone('(03) 9555 0142')                   // { iso: 'AU', national: '0395550142', e164: '+61395550142', valid: true, complete: true }
 *   isValidPhone('+61412345678')                   // true
 * Numbers are stored as E.164: + country code + number, no spaces. parsePhone also reads national numbers (in `country`),
 * 0011 and 00 prefixes, and a number pasted with its country code but no +.
 */
const digitsOf = (s) => String(s ?? '').replace(/\D/g, '')

/*
 * One row per country.
 *   trunk: the 0 written in front of a national number and dropped after the country code.
 *   bare:  national numbers that are written without the trunk (13 11 14, 1300 ..., Chinese mobiles).
 *   drop:  digits people type out of habit that are not part of the number (the 1 before a US area code).
 *   max:   most digits after the trunk, a number or (number) => number.
 *   valid: tests the number without the trunk.
 *   shape: (national) => grouping, # for a digit.
 *   eg:    a sample national number for the placeholder.
 */
export const PHONE_COUNTRIES = [
  { iso: 'AU', name: 'Australia', dial: '61', trunk: '0', bare: /^1/, eg: '0412345678',
    max: (n) => (/^13(?!0)/.test(n) ? 6 : /^1/.test(n) ? 10 : 9),
    valid: /^(?:[2378]\d{8}|[45]\d{8}|1[389]00\d{6}|13[1-9]\d{3})$/,
    shape: (n) => (/^13(?!0)/.test(n) ? '## ## ##' : /^0[2378]/.test(n) ? '(##) #### ####' : '#### ### ###') },
  { iso: 'NZ', name: 'New Zealand', dial: '64', trunk: '0', eg: '0211234567',
    max: (n) => (/^2|^800|^508/.test(n) ? 10 : 8),
    valid: /^(?:2\d{7,9}|[34679]\d{7}|(?:800|508)\d{6,7})$/,
    shape: (n) => (/^0(800|508)/.test(n) ? '#### ### ####' : /^0[34679]/.test(n) ? '(##) ### ####' : n.length > 10 ? '### #### ####' : '### ### ####') },
  { iso: 'GB', name: 'United Kingdom', dial: '44', trunk: '0', eg: '07700900123', max: 10,
    valid: /^(?:7\d{9}|[12389]\d{8,9})$/,
    shape: (n) => (/^02/.test(n) ? '### #### ####' : /^0(11\d|1\d1|[389])/.test(n) ? '#### ### ####' : '##### ######') },
  { iso: 'US', name: 'United States and Canada', dial: '1', trunk: '', drop: /^1/, eg: '4155550132', max: 10,
    valid: /^[2-9]\d{2}[2-9]\d{6}$/, shape: () => '(###) ###-####' },
  { iso: 'SG', name: 'Singapore', dial: '65', trunk: '', eg: '81234567', max: 8, valid: /^[3689]\d{7}$/, shape: () => '#### ####' },
  { iso: 'CN', name: 'China', dial: '86', trunk: '0', bare: /^1([3-9]|$)/, eg: '13800138000', max: 11,
    valid: /^(?:1[3-9]\d{9}|10\d{8}|2\d{9}|[3-9]\d{9,10})$/,
    shape: (n) => (/^1|^0(10|2)/.test(n) ? '### #### ####' : '#### #### ####') },
  { iso: 'FR', name: 'France', dial: '33', trunk: '0', eg: '0612345678', max: 9, valid: /^[1-9]\d{8}$/, shape: () => '## ## ## ## ##' },
  { iso: 'DE', name: 'Germany', dial: '49', trunk: '0', eg: '015123456789', max: 11,
    valid: /^(?:1[5-7]\d{8,9}|[2-9]\d{5,10})$/,
    shape: (n) => (/^0(30|40|69|89)/.test(n) ? '### ########' : '#### ########') },
  { iso: 'HK', name: 'Hong Kong', dial: '852', trunk: '', eg: '51234567', max: 8, valid: /^[2-9]\d{7}$/, shape: () => '#### ####' },
  { iso: 'IN', name: 'India', dial: '91', trunk: '', drop: /^0/, eg: '9876543210', max: 10,
    valid: /^[1-9]\d{9}$/, shape: (n) => (/^[6-9]/.test(n) ? '##### #####' : '### ### ####') },
  { iso: 'JP', name: 'Japan', dial: '81', trunk: '0', eg: '09012345678',
    max: (n) => (/^[5789]0/.test(n) ? 10 : 9),
    valid: /^(?:[5789]0\d{8}|[1-9]\d{8})$/,
    shape: (n) => (/^0[5789]0/.test(n) ? '### #### ####' : /^0[36]/.test(n) ? '## #### ####' : '### ### ####') },
  { iso: 'AE', name: 'United Arab Emirates', dial: '971', trunk: '0', eg: '0501234567',
    max: (n) => (/^5/.test(n) ? 9 : 8),
    valid: /^(?:5\d{8}|[2-4679]\d{7})$/,
    shape: (n) => (/^05/.test(n) ? '### ### ####' : '## ### ####') },
]
/** Any other country: the whole number is typed with its + code. */
export const PHONE_OTHER = { iso: 'ZZ', name: 'Other country', dial: '', trunk: '', eg: '', max: 15, valid: /^[1-9]\d{7,14}$/ }

export const phoneCountry = (iso) => PHONE_COUNTRIES.find((c) => c.iso === iso) || PHONE_OTHER
/** The country whose code starts these international digits. Country codes never start one another, so the first match is the only one. */
const byDial = (d) => PHONE_COUNTRIES.find((c) => d.startsWith(c.dial))
const maxOf = (c, nsn) => (typeof c.max === 'function' ? c.max(nsn) : c.max)
const nsnOf = (c, national) => (c.trunk && national.startsWith(c.trunk) ? national.slice(c.trunk.length) : national)

/** Typed digits as the national number is written: habit digits dropped, the trunk 0 put back when it was left off. Not cut to length. */
export function toNational(c, digits) {
  let d = digitsOf(digits)
  if (c.drop) d = d.replace(c.drop, '')
  if (d && c.trunk && !d.startsWith(c.trunk) && !c.bare?.test(d)) d = c.trunk + d
  return d
}
/** Cut a national number to the most digits its kind can have. */
export function capNational(c, national) {
  const t = c.trunk && national.startsWith(c.trunk) ? c.trunk.length : 0
  return national.slice(0, t + maxOf(c, national.slice(t)))
}
function fill(shape, digits) {
  let out = '', i = 0
  for (const ch of shape) {
    if (i >= digits.length) break
    out += ch === '#' ? digits[i++] : ch
  }
  return out + digits.slice(i)
}
function groups(d) {
  const out = d.match(/\d{1,3}/g) || []
  if (out.length > 1 && out[out.length - 1].length === 1) out.splice(-2, 2, out[out.length - 2] + out[out.length - 1])
  return out.join(' ')
}

/** National digits written with their grouping: '0412 345 678', '(03) 9555 0142', '1300 123 456'. For ZZ: '+353 861 234 567'. */
export function formatNational(c, national) {
  if (!national) return ''
  return c.iso === 'ZZ' ? '+' + groups(national) : fill(c.shape(national), national)
}
/** '+61 412 345 678': the country code, then the national number without its trunk or brackets. */
export function formatInternational(c, national) {
  if (!national) return ''
  if (c.iso === 'ZZ') return '+' + groups(national)
  const t = c.trunk && national.startsWith(c.trunk) ? c.trunk.length : 0
  const text = fill(c.shape(national), national).replace(/[()]/g, '')
  return `+${c.dial} ${text.slice(t).trim()}`
}
export const toE164 = (c, national) => (national ? '+' + c.dial + nsnOf(c, national) : '')
export const phoneValid = (c, national) => (national ? c.valid.test(nsnOf(c, national)) : null)
/** True once the number has as many digits as its kind can take, which is when a wrong number can be called wrong. */
export function phoneComplete(c, national) { const n = nsnOf(c, national); return !!national && n.length >= maxOf(c, n) }

/** International digits (what follows the +) -> { iso, national, shift }. shift: how many digits the national form gained or lost in front. */
export function readInternational(digits) {
  const d = digitsOf(digits)
  const c = byDial(d)
  if (!c) return { iso: 'ZZ', national: d.slice(0, PHONE_OTHER.max), shift: 0 }
  const full = toNational(c, d.slice(c.dial.length))
  return { iso: c.iso, national: capNational(c, full), shift: full.length - d.length }
}

/** Read stored or pasted text. country: where a number without a country code belongs. */
export function parsePhone(value, { country = 'AU' } = {}) {
  const t = String(value ?? '').trim()
  let d = digitsOf(t)
  let c = phoneCountry(country)
  let national = ''
  const idd = !t.startsWith('+') && d.match(/^(?:0011|00)(?=[1-9])/)
  if (t.startsWith('+') || idd || c.iso === 'ZZ') {
    const r = readInternational(idd ? d.slice(idd[0].length) : d)
    c = phoneCountry(r.iso)
    national = r.national
  } else {
    national = capNational(c, toNational(c, d))
    // "61412345678": the country code without its +. Believe it only when the plain reading is wrong and this one is right.
    if (!phoneValid(c, national) && d.startsWith(c.dial)) {
      const alt = capNational(c, toNational(c, d.slice(c.dial.length)))
      if (phoneValid(c, alt)) national = alt
    }
  }
  return { iso: c.iso, national, e164: toE164(c, national), valid: phoneValid(c, national), complete: phoneComplete(c, national) }
}

export function formatPhone(value, { home = 'AU', intl = false } = {}) {
  const p = parsePhone(value, { country: home })
  const c = phoneCountry(p.iso)
  return intl || p.iso !== home ? formatInternational(c, p.national) : formatNational(c, p.national)
}
export const isValidPhone = (value, opts) => parsePhone(value, opts).valid === true
