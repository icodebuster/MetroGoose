/**
 * Fixed-format codes: the mask rules behind <MaskedInput>, the Australian presets and their checksums.
 * Import these to print or check a stored code anywhere else.
 *   formatMasked('84612447903', 'abn')     // '84 612 447 903'   (a preset name or a mask)
 *   unmask('062-000', 'bsb')               // '062000'
 *   isValidAbn('51 824 753 556')           // true        isValidAcn('004 085 616')   // true
 * Mask characters: # a digit, A a letter, * a letter or digit. Anything else is a literal that the field types for the user.
 * Put a backslash before #, A or * to use it as a literal: '\AU-####'.
 */
const digitsOf = (s) => String(s ?? '').replace(/\D/g, '')

/** Australian Business Number: 11 digits, weighted sum (first digit less 1) divisible by 89. */
export function isValidAbn(v) {
  const d = digitsOf(v)
  if (d.length !== 11 || d[0] === '0') return false
  const w = [10, 1, 3, 5, 7, 9, 11, 13, 15, 17, 19]
  return w.reduce((s, k, i) => s + k * (Number(d[i]) - (i === 0 ? 1 : 0)), 0) % 89 === 0
}
/** Australian Company Number: 9 digits, the last is a check digit over the first eight. */
export function isValidAcn(v) {
  const d = digitsOf(v)
  if (d.length !== 9) return false
  const sum = [8, 7, 6, 5, 4, 3, 2, 1].reduce((s, k, i) => s + k * Number(d[i]), 0)
  return (10 - (sum % 10)) % 10 === Number(d[8])
}

export const MASK_PRESETS = {
  abn: { mask: '## ### ### ###', name: 'ABN', check: isValidAbn },
  acn: { mask: '### ### ###', name: 'ACN', check: isValidAcn },
  bsb: { mask: '###-###', name: 'BSB' },
  postcode: { mask: '####', name: 'postcode' },
  tfn: { mask: '### ### ###', name: 'TFN' },
}

const TEST = { '#': /\d/, A: /[a-z]/i, '*': /[a-z\d]/i }
const SHAPE = { '#': '0', A: 'A', '*': '_' }

/**
 * Break a mask (or preset name) into tokens, one per character shown.
 * slots: the positions the user fills, each with its test and `lead`, the literals written just before it.
 */
export function compileMask(mask) {
  const pattern = MASK_PRESETS[mask]?.mask ?? String(mask ?? '')
  const tokens = [], slots = []
  let lead = ''
  for (let i = 0; i < pattern.length; i++) {
    let ch = pattern[i]
    const escaped = ch === '\\' && i + 1 < pattern.length
    if (escaped) ch = pattern[++i]
    if (!escaped && TEST[ch]) { slots.push({ at: tokens.length, test: TEST[ch], lead }); tokens.push({ kind: ch }); lead = '' }
    else { tokens.push({ lit: ch }); lead += ch }
  }
  return { tokens, slots, shape: tokens.map((t) => t.lit ?? SHAPE[t.kind]).join(''), numeric: slots.length > 0 && tokens.every((t) => t.lit != null || t.kind === '#') }
}

/** The raw characters written into the mask. Literals up to the next empty slot are included, so they appear as soon as they are due. */
export function fillMask(c, raw) {
  if (!raw) return ''
  let out = '', n = 0
  for (const t of c.tokens) {
    if (t.lit != null) out += t.lit
    else if (n < raw.length) out += raw[n++]
    else break
  }
  return out
}

/**
 * The characters of `text` that fit the slots from slot `from` on, at most `room` of them.
 * literals: text of more than one character (pasted, or a stored value) may repeat the mask's literals, so those are skipped in step.
 */
export function fitMask(c, text, { from = 0, room = Infinity, upper = false, literals = true } = {}) {
  const chars = [...String(text ?? '')]
  const inStep = literals && chars.length > 1
  let out = ''
  let lead = inStep ? c.slots[from]?.lead ?? '' : ''
  for (let ch of chars) {
    const slot = c.slots[from + out.length]
    if (!slot || out.length >= room) break
    if (lead && ch === lead[0]) { lead = lead.slice(1); continue }
    if (upper) ch = ch.toUpperCase()
    if (slot.test.test(ch)) { out += ch; lead = inStep ? c.slots[from + out.length]?.lead ?? '' : '' }
  }
  return out
}

/**
 * Reads text that may be raw or may carry the mask's literals (a stored value, a paste). Raw wins when every character
 * fits as it stands, so 'AB12CD' in '\AX-*** ***' is not mistaken for a value that repeats the A of the prefix.
 */
export function readMask(c, text, { from = 0, room = Infinity, upper = false } = {}) {
  const chars = [...String(text ?? '')]
  const plain = fitMask(c, text, { from, upper, literals: false })
  const head = chars.slice(0, plain.length).join('')
  const asIs = (upper ? head.toUpperCase() : head) === plain && (plain.length === chars.length || plain.length === c.slots.length - from)
  return (asIs ? plain : fitMask(c, text, { from, upper })).slice(0, room)
}

/** Where the caret goes after `n` raw characters. back: stay left of the literals (after a backspace); otherwise step over them. */
export function maskCaret(c, raw, n, back = false) {
  if (!raw.length) return 0
  if (n >= raw.length) return fillMask(c, raw).length
  if (back) return n > 0 ? c.slots[n - 1].at + 1 : c.slots[0].at
  return c.slots[Math.max(0, n)].at
}

export function unmask(value, mask, { uppercase = false } = {}) { return readMask(compileMask(mask), value, { upper: uppercase }) }
export function formatMasked(value, mask, { uppercase = false } = {}) { const c = compileMask(mask); return fillMask(c, readMask(c, value, { upper: uppercase })) }
