/**
 * QR code encoder (ISO/IEC 18004 model 2) for QrCode.vue. No dependencies.
 *   qrEncode('https://example.com/wo/1042', { level: 'M' })
 *     -> { version, size, level, mask, bytes, capacity, modules }   modules: Uint8Array(size * size), 1 = dark, row by row
 *   Throws an Error with code 'too-long' (plus .bytes and .capacity) when the text does not fit.
 *   qrCapacity('M') -> the most bytes that level can hold (2331 at version 40).
 *   qrPath(qr, quiet) -> SVG path data for the dark modules, one unit per module, offset by the quiet zone.
 *   qrSvg(qr, { quiet, px }) -> a complete standalone <svg> string, black on white.
 * What it does: byte mode (the text as UTF-8), versions 1 to 40 with the smallest that fits chosen for you,
 * error correction L, M, Q and H (Reed-Solomon over GF(256)), all eight masks scored with the four standard penalty
 * rules, format and version information. It does not do numeric, alphanumeric or kanji mode, or ECI.
 */
export const QR_LEVELS = ['L', 'M', 'Q', 'H']
const FORMAT_BITS = { L: 1, M: 0, Q: 3, H: 2 }

// Error correction codewords per block and number of blocks, by level then version (index 0 unused).
const ECC_PER_BLOCK = {
  L: [0, 7, 10, 15, 20, 26, 18, 20, 24, 30, 18, 20, 24, 26, 30, 22, 24, 28, 30, 28, 28, 28, 28, 30, 30, 26, 28, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30],
  M: [0, 10, 16, 26, 18, 24, 16, 18, 22, 22, 26, 30, 22, 22, 24, 24, 28, 28, 26, 26, 26, 26, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28],
  Q: [0, 13, 22, 18, 26, 18, 24, 18, 22, 20, 24, 28, 26, 24, 20, 30, 24, 28, 28, 26, 30, 28, 30, 30, 30, 30, 28, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30],
  H: [0, 17, 28, 22, 16, 22, 28, 26, 26, 24, 28, 24, 28, 22, 24, 24, 30, 28, 28, 26, 28, 30, 24, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30],
}
const NUM_BLOCKS = {
  L: [0, 1, 1, 1, 1, 1, 2, 2, 2, 2, 4, 4, 4, 4, 4, 6, 6, 6, 6, 7, 8, 8, 9, 9, 10, 12, 12, 12, 13, 14, 15, 16, 17, 18, 19, 19, 20, 21, 22, 24, 25],
  M: [0, 1, 1, 1, 2, 2, 4, 4, 4, 5, 5, 5, 8, 9, 9, 10, 10, 11, 13, 14, 16, 17, 17, 18, 20, 21, 23, 25, 26, 28, 29, 31, 33, 35, 37, 38, 40, 43, 45, 47, 49],
  Q: [0, 1, 1, 2, 2, 4, 4, 6, 6, 8, 8, 8, 10, 12, 16, 12, 17, 16, 18, 21, 20, 23, 23, 25, 27, 29, 34, 34, 35, 38, 40, 43, 45, 48, 51, 53, 56, 59, 62, 65, 68],
  H: [0, 1, 1, 2, 4, 4, 4, 5, 6, 8, 8, 11, 11, 16, 16, 18, 16, 19, 21, 25, 25, 25, 34, 30, 32, 35, 37, 40, 42, 45, 48, 51, 54, 57, 60, 63, 66, 70, 74, 77, 81],
}

/* ---- Reed-Solomon over GF(256), polynomial x^8 + x^4 + x^3 + x^2 + 1 ---- */
const EXP = new Uint8Array(510), LOG = new Uint8Array(256)
for (let i = 0, x = 1; i < 255; i++) { EXP[i] = EXP[i + 255] = x; LOG[x] = i; x <<= 1; if (x & 0x100) x ^= 0x11d }
const mul = (a, b) => (a && b ? EXP[LOG[a] + LOG[b]] : 0)
/** Coefficients of (x - a^0)(x - a^1)...(x - a^(degree - 1)), highest power first, without the leading 1. */
function rsDivisor(degree) {
  const out = new Uint8Array(degree)
  out[degree - 1] = 1
  let root = 1
  for (let i = 0; i < degree; i++) {
    for (let j = 0; j < degree; j++) { out[j] = mul(out[j], root); if (j + 1 < degree) out[j] ^= out[j + 1] }
    root = mul(root, 2)
  }
  return out
}
function rsRemainder(data, divisor) {
  const out = new Uint8Array(divisor.length)
  for (const b of data) {
    const factor = b ^ out[0]
    out.copyWithin(0, 1); out[out.length - 1] = 0
    for (let i = 0; i < out.length; i++) out[i] ^= mul(divisor[i], factor)
  }
  return out
}

/* ---- sizes ---- */
/** Modules left for data and error correction once the function patterns are placed. */
function rawModules(ver) {
  let n = (16 * ver + 128) * ver + 64
  if (ver >= 2) { const a = Math.floor(ver / 7) + 2; n -= (25 * a - 10) * a - 55; if (ver >= 7) n -= 36 }
  return n
}
const rawCodewords = (ver) => Math.floor(rawModules(ver) / 8)
const dataCodewords = (ver, level) => rawCodewords(ver) - ECC_PER_BLOCK[level][ver] * NUM_BLOCKS[level][ver]
const countBits = (ver) => (ver < 10 ? 8 : 16)
/** Bytes of text a version holds at a level: its data bits less the mode (4) and length fields. */
const byteCapacity = (ver, level) => Math.floor((dataCodewords(ver, level) * 8 - 4 - countBits(ver)) / 8)
export const qrCapacity = (level = 'M', maxVersion = 40) => byteCapacity(Math.min(40, Math.max(1, maxVersion)), QR_LEVELS.includes(level) ? level : 'M')
function alignmentCentres(ver) {
  if (ver === 1) return []
  const n = Math.floor(ver / 7) + 2, size = ver * 4 + 17
  const step = ver === 32 ? 26 : Math.ceil((ver * 4 + 4) / (n * 2 - 2)) * 2
  const out = [6]
  for (let pos = size - 7; out.length < n; pos -= step) out.splice(1, 0, pos)
  return out
}

/* ---- data: mode, length, bytes, padding, then split into blocks with their error correction and interleaved ---- */
function codewords(bytes, ver, level) {
  const total = dataCodewords(ver, level)
  const out = new Uint8Array(total)
  let bit = 0
  const put = (value, len) => { for (let i = len - 1; i >= 0; i--, bit++) if ((value >>> i) & 1) out[bit >>> 3] |= 0x80 >>> (bit & 7) }
  put(0b0100, 4)
  put(bytes.length, countBits(ver))
  for (const b of bytes) put(b, 8)
  bit += Math.min(4, total * 8 - bit) // terminator
  bit = Math.ceil(bit / 8) * 8
  for (let pad = 0xec; bit < total * 8; pad ^= 0xec ^ 0x11) put(pad, 8)

  const blocks = NUM_BLOCKS[level][ver], eccLen = ECC_PER_BLOCK[level][ver], raw = rawCodewords(ver)
  const shortBlocks = blocks - (raw % blocks), shortLen = Math.floor(raw / blocks) - eccLen
  const divisor = rsDivisor(eccLen)
  const data = [], ecc = []
  for (let i = 0, k = 0; i < blocks; i++) {
    const len = shortLen + (i < shortBlocks ? 0 : 1)
    const d = out.subarray(k, k + len); k += len
    data.push(d); ecc.push(rsRemainder(d, divisor))
  }
  const all = new Uint8Array(raw)
  let n = 0
  for (let i = 0; i <= shortLen; i++) for (const d of data) if (i < d.length) all[n++] = d[i]
  for (let i = 0; i < eccLen; i++) for (const e of ecc) all[n++] = e[i]
  return all
}

/* ---- the matrix ---- */
const MASKS = [
  (x, y) => (x + y) % 2 === 0,
  (x, y) => y % 2 === 0,
  (x) => x % 3 === 0,
  (x, y) => (x + y) % 3 === 0,
  (x, y) => (Math.floor(x / 3) + Math.floor(y / 2)) % 2 === 0,
  (x, y) => ((x * y) % 2) + ((x * y) % 3) === 0,
  (x, y) => (((x * y) % 2) + ((x * y) % 3)) % 2 === 0,
  (x, y) => (((x + y) % 2) + ((x * y) % 3)) % 2 === 0,
]

function build(ver, level, data) {
  const size = ver * 4 + 17
  const m = new Uint8Array(size * size), fn = new Uint8Array(size * size)
  const set = (x, y, dark) => { m[y * size + x] = dark ? 1 : 0; fn[y * size + x] = 1 }

  for (let i = 0; i < size; i++) { set(6, i, i % 2 === 0); set(i, 6, i % 2 === 0) } // timing
  for (const [cx, cy] of [[3, 3], [size - 4, 3], [3, size - 4]]) { // finders with their separators
    for (let dy = -4; dy <= 4; dy++) for (let dx = -4; dx <= 4; dx++) {
      const x = cx + dx, y = cy + dy, d = Math.max(Math.abs(dx), Math.abs(dy))
      if (x >= 0 && x < size && y >= 0 && y < size) set(x, y, d !== 2 && d !== 4)
    }
  }
  const al = alignmentCentres(ver), last = al.length - 1
  for (let i = 0; i <= last; i++) for (let j = 0; j <= last; j++) {
    if ((i === 0 && j === 0) || (i === 0 && j === last) || (i === last && j === 0)) continue // the finder corners
    for (let dy = -2; dy <= 2; dy++) for (let dx = -2; dx <= 2; dx++) set(al[i] + dx, al[j] + dy, Math.max(Math.abs(dx), Math.abs(dy)) !== 1)
  }
  /** 15 format bits (level and mask, BCH 15,5), written twice. */
  function format(mask) {
    const d = (FORMAT_BITS[level] << 3) | mask
    let rem = d
    for (let i = 0; i < 10; i++) rem = (rem << 1) ^ ((rem >>> 9) * 0x537)
    const bits = ((d << 10) | rem) ^ 0x5412
    const b = (i) => (bits >>> i) & 1
    for (let i = 0; i <= 5; i++) set(8, i, b(i))
    set(8, 7, b(6)); set(8, 8, b(7)); set(7, 8, b(8))
    for (let i = 9; i < 15; i++) set(14 - i, 8, b(i))
    for (let i = 0; i < 8; i++) set(size - 1 - i, 8, b(i))
    for (let i = 8; i < 15; i++) set(8, size - 15 + i, b(i))
    set(8, size - 8, 1) // the module that is always dark
  }
  format(0) // reserves the area; the real bits follow once the mask is chosen
  if (ver >= 7) { // 18 version bits (BCH 18,6), written twice
    let rem = ver
    for (let i = 0; i < 12; i++) rem = (rem << 1) ^ ((rem >>> 11) * 0x1f25)
    const bits = (ver << 12) | rem
    for (let i = 0; i < 18; i++) { const a = size - 11 + (i % 3), b = Math.floor(i / 3), dark = (bits >>> i) & 1; set(a, b, dark); set(b, a, dark) }
  }

  // Data goes in two-module columns from the right edge, snaking up and down, skipping the timing column.
  for (let right = size - 1, i = 0; right >= 1; right -= 2) {
    if (right === 6) right = 5
    for (let v = 0; v < size; v++) for (let j = 0; j < 2; j++) {
      const x = right - j, y = ((right + 1) & 2) === 0 ? size - 1 - v : v
      if (!fn[y * size + x] && i < data.length * 8) { m[y * size + x] = (data[i >>> 3] >>> (7 - (i & 7))) & 1; i++ }
    }
  }

  const flip = (mask) => { const f = MASKS[mask]; for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) if (!fn[y * size + x] && f(x, y)) m[y * size + x] ^= 1 }
  let best = 0, low = Infinity
  for (let mask = 0; mask < 8; mask++) {
    flip(mask); format(mask)
    const p = penalty(m, size)
    if (p < low) { low = p; best = mask }
    flip(mask) // XOR again puts the data back
  }
  flip(best); format(best)
  return { modules: m, size, mask: best }
}

/** The four penalty rules of the standard: long runs, 2 x 2 blocks, finder look-alikes, and dark/light balance. */
function penalty(m, size) {
  let score = 0, dark = 0
  const at = (x, y) => m[y * size + x]
  const light = (get, from, to) => { for (let i = Math.max(from, 0); i < Math.min(to, size); i++) if (get(i)) return false; return true }
  for (let pass = 0; pass < 2; pass++) for (let a = 0; a < size; a++) {
    const get = pass ? (i) => at(a, i) : (i) => at(i, a)
    for (let i = 0, run = 0; i < size; i++) { // rule 1: five or more in a row
      run = i && get(i) === get(i - 1) ? run + 1 : 1
      if (run === 5) score += 3; else if (run > 5) score += 1
    }
    for (let i = 0; i + 6 < size; i++) { // rule 3: 1:1:3:1:1 with four light modules on either side
      if (get(i) && !get(i + 1) && get(i + 2) && get(i + 3) && get(i + 4) && !get(i + 5) && get(i + 6) && (light(get, i - 4, i) || light(get, i + 7, i + 11))) score += 40
    }
  }
  for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) {
    const c = at(x, y)
    dark += c
    if (x + 1 < size && y + 1 < size && c === at(x + 1, y) && c === at(x, y + 1) && c === at(x + 1, y + 1)) score += 3 // rule 2
  }
  return score + Math.floor((Math.abs(dark * 2 - size * size) * 10) / (size * size)) * 10 // rule 4: every 5% away from half dark
}

/** Encode `text` at `level`. maxVersion caps the size (40 is the largest the standard defines). */
export function qrEncode(text, { level = 'M', maxVersion = 40 } = {}) {
  const lv = QR_LEVELS.includes(level) ? level : 'M'
  const bytes = new TextEncoder().encode(String(text ?? ''))
  const max = Math.min(40, Math.max(1, Math.floor(maxVersion) || 40))
  let ver = 1
  while (ver <= max && byteCapacity(ver, lv) < bytes.length) ver++
  if (ver > max) throw Object.assign(new Error(`${bytes.length} bytes will not fit: level ${lv} holds ${byteCapacity(max, lv)} at most`), { code: 'too-long', bytes: bytes.length, capacity: byteCapacity(max, lv) })
  return { version: ver, level: lv, bytes: bytes.length, capacity: byteCapacity(ver, lv), ...build(ver, lv, codewords(bytes, ver, lv)) }
}

/** SVG path data for the dark modules: one unit per module, dark runs merged along each row. */
export function qrPath({ modules, size }, quiet = 4) {
  let d = ''
  for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) {
    if (!modules[y * size + x]) continue
    let end = x
    while (end + 1 < size && modules[y * size + end + 1]) end++
    d += `M${x + quiet} ${y + quiet}h${end - x + 1}v1h-${end - x + 1}z`
    x = end
  }
  return d
}

/** A standalone SVG file of the code: black on white, `px` pixels square, with the quiet zone included. */
export function qrSvg(qr, { quiet = 4, px = 256 } = {}) {
  const n = qr.size + quiet * 2
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${px}" height="${px}" viewBox="0 0 ${n} ${n}" shape-rendering="crispEdges"><rect width="${n}" height="${n}" fill="white"/><path d="${qrPath(qr, quiet)}" fill="black"/></svg>`
}
