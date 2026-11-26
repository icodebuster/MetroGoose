/**
 * Code 128 encoder for Barcode.vue. No dependencies.
 *   code128('WO-20057-014') -> { values, runs, check, symbols, width, modules }
 *     values: every symbol value in order (start, data and code switches, check, stop).
 *     runs: [{ set: 'B' | 'C', text }] how the value was split between the code sets.
 *     modules: a string of 1 (bar) and 0 (space), `width` characters long, without quiet zones.
 *   Throws an Error with code 'empty', or code 'invalid' and .chars (the characters it cannot encode).
 * Code set B carries the printable ASCII characters (space to ~). Code set C carries two digits per symbol, so the
 * encoder switches to it wherever that makes the barcode shorter: it picks the split with the fewest symbols.
 * The check character is (start + sum of value x position) mod 103. Code set A (control characters) and FNC1 are not done.
 */
// Bar and space widths for symbol values 0 to 105, each 11 modules wide, starting with a bar. 106 is the 13-module stop.
const WIDTHS = [
  '212222', '222122', '222221', '121223', '121322', '131222', '122213', '122312', '132212', '221213',
  '221312', '231212', '112232', '122132', '122231', '113222', '123122', '123221', '223211', '221132',
  '221231', '213212', '223112', '312131', '311222', '321122', '321221', '312212', '322112', '322211',
  '212123', '212321', '232121', '111323', '131123', '131321', '112313', '132113', '132311', '211313',
  '231113', '231311', '112133', '112331', '132131', '113123', '113321', '133121', '313121', '211331',
  '231131', '213113', '213311', '213131', '311123', '311321', '331121', '312113', '312311', '332111',
  '314111', '221411', '431111', '111224', '111422', '121124', '121421', '141122', '141221', '112214',
  '112412', '122114', '122411', '142112', '142211', '241211', '221114', '413111', '241112', '134111',
  '111242', '121142', '121241', '114212', '124112', '124211', '411212', '421112', '421211', '212141',
  '214121', '412121', '111143', '111341', '131141', '114113', '114311', '411113', '411311', '113141',
  '114131', '311141', '411131', '211412', '211214', '211232', '2331112',
]
const START_B = 104, START_C = 105, STOP = 106, TO_C = 99, TO_B = 100
export const CODE128_WIDTHS = WIDTHS

const isDigit = (c) => c >= 48 && c <= 57

/**
 * The cheapest split between sets B and C. cost[i][set] is the fewest symbols that encode the text from i on when
 * already in that set; a switch costs one symbol and is only taken to encode something straight away.
 */
function plan(codes) {
  const n = codes.length
  const pair = (i) => i + 1 < n && isDigit(codes[i]) && isDigit(codes[i + 1])
  const B = new Array(n + 1).fill(0), C = new Array(n + 1).fill(0)
  for (let i = n - 1; i >= 0; i--) {
    C[i] = pair(i) ? 1 + C[i + 2] : Infinity
    B[i] = Math.min(1 + B[i + 1], 1 + C[i])
    C[i] = Math.min(C[i], 2 + B[i + 1]) // leave C and take one character in B
  }
  const sets = []
  let set = pair(0) && C[0] < B[0] ? 'C' : 'B' // a tie stays in B: no switch to read
  for (let i = 0; i < n;) {
    if (set === 'B' && pair(i) && 1 + C[i] < 1 + B[i + 1]) set = 'C'
    else if (set === 'C' && !(pair(i) && 1 + C[i + 2] <= 2 + B[i + 1])) set = 'B'
    if (set === 'C') { sets.push('C', 'C'); i += 2 } else { sets.push('B'); i += 1 }
  }
  return sets
}

export function code128(text) {
  const s = String(text ?? '')
  if (!s) throw Object.assign(new Error('Nothing to encode'), { code: 'empty' })
  const codes = [...s].map((ch) => ch.codePointAt(0))
  const bad = [...new Set([...s].filter((ch, i) => codes[i] < 32 || codes[i] > 126))]
  if (bad.length) throw Object.assign(new Error(`Code 128 cannot carry ${bad.map((c) => JSON.stringify(c)).join(', ')}`), { code: 'invalid', chars: bad })

  const sets = plan(codes)
  const values = [sets[0] === 'C' ? START_C : START_B]
  const runs = []
  for (let i = 0, set = sets[0]; i < codes.length;) {
    if (sets[i] !== set) { set = sets[i]; values.push(set === 'C' ? TO_C : TO_B) }
    const len = set === 'C' ? 2 : 1
    values.push(set === 'C' ? (codes[i] - 48) * 10 + (codes[i + 1] - 48) : codes[i] - 32)
    const part = s.slice(i, i + len)
    if (runs.length && runs[runs.length - 1].set === set) runs[runs.length - 1].text += part; else runs.push({ set, text: part })
    i += len
  }
  const check = values.reduce((sum, v, i) => sum + v * (i || 1), 0) % 103
  values.push(check, STOP)

  let modules = ''
  for (const v of values) for (let k = 0; k < WIDTHS[v].length; k++) modules += (k % 2 ? '0' : '1').repeat(Number(WIDTHS[v][k]))
  return { values, runs, check, symbols: values.length, width: modules.length, modules }
}

/** Rectangles for the bars: [{ x, w }] in modules, measured from the left quiet zone. */
export function code128Bars(modules, quiet = 10) {
  const bars = []
  for (let i = 0; i < modules.length; i++) {
    if (modules[i] !== '1') continue
    let end = i
    while (modules[end + 1] === '1') end++
    bars.push({ x: i + quiet, w: end - i + 1 })
    i = end
  }
  return bars
}
