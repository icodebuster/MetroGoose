/**
 * A small text diff for DiffView: lines first, then words inside the lines that changed. No packages.
 * It is a plain longest-common-subsequence table, which is exact but needs rows x columns of memory,
 * so every entry point has a size guard and reports "too long" instead of freezing the page.
 */

/** Guards. cells: the most table cells (lines x lines, after the common start and end are cut off). chars: the most text in total.
 *  wordCells: the same limit for the words of one pair of lines. */
export const DIFF_LIMITS = { cells: 4_000_000, chars: 400_000, wordCells: 250_000 }

/** Text to lines. An empty text has no lines, and a final newline does not add an empty last line. */
export function splitLines(text) {
  const s = String(text ?? '')
  if (!s) return []
  const lines = s.split(/\r\n|\r|\n/)
  if (lines.length > 1 && lines[lines.length - 1] === '') lines.pop()
  return lines
}

/**
 * The edit script between two arrays, as [['same' | 'del' | 'add', indexInA, indexInB], ...] in reading order
 * (a removal comes before the addition that replaces it). Returns null when the table would pass `maxCells`.
 */
export function lcsOps(a, b, maxCells = DIFF_LIMITS.cells) {
  const ops = []
  let start = 0, endA = a.length, endB = b.length
  while (start < endA && start < endB && a[start] === b[start]) start++
  while (endA > start && endB > start && a[endA - 1] === b[endB - 1]) { endA--; endB-- }
  const n = endA - start, m = endB - start
  if (n * m > maxCells) return null
  for (let i = 0; i < start; i++) ops.push(['same', i, i])
  if (n && m) {
    // t[i][j] = length of the longest common subsequence of a[start + i ...] and b[start + j ...]
    const w = m + 1
    const t = Math.min(n, m) < 65535 ? new Uint16Array((n + 1) * w) : new Uint32Array((n + 1) * w)
    for (let i = n - 1; i >= 0; i--) {
      const ai = a[start + i]
      for (let j = m - 1; j >= 0; j--) t[i * w + j] = ai === b[start + j] ? t[(i + 1) * w + j + 1] + 1 : Math.max(t[(i + 1) * w + j], t[i * w + j + 1])
    }
    let i = 0, j = 0
    while (i < n && j < m) {
      if (a[start + i] === b[start + j]) { ops.push(['same', start + i, start + j]); i++; j++ }
      else if (t[(i + 1) * w + j] >= t[i * w + j + 1]) { ops.push(['del', start + i, -1]); i++ }
      else { ops.push(['add', -1, start + j]); j++ }
    }
    for (; i < n; i++) ops.push(['del', start + i, -1])
    for (; j < m; j++) ops.push(['add', -1, start + j])
  } else {
    for (let i = 0; i < n; i++) ops.push(['del', start + i, -1])
    for (let j = 0; j < m; j++) ops.push(['add', -1, start + j])
  }
  for (let k = 0; endA + k < a.length; k++) ops.push(['same', endA + k, endB + k])
  return ops
}

/** Words, runs of spaces and single punctuation marks: the pieces a word-level diff compares. */
export function tokenize(line) {
  return String(line).match(/\s+|[\p{L}\p{N}_]+|[^\s\p{L}\p{N}_]/gu) || []
}

/**
 * Word-level diff of two lines. Returns { before: [{ t: 'same' | 'del', text }], after: [{ t: 'same' | 'add', text }], ratio },
 * where ratio (0 to 1) is how much of the longer line the two share. Returns null when the lines have too many words to compare.
 */
export function diffWords(a, b) {
  const x = tokenize(a), y = tokenize(b)
  const ops = lcsOps(x, y, DIFF_LIMITS.wordCells)
  if (!ops) return null
  const before = [], after = []
  const push = (list, t, text) => { const last = list[list.length - 1]; if (last && last.t === t) last.text += text; else list.push({ t, text }) }
  let shared = 0
  for (const [t, i, j] of ops) {
    if (t === 'same') { push(before, 'same', x[i]); push(after, 'same', y[j]); if (x[i].trim()) shared += x[i].length }
    else if (t === 'del') push(before, 'del', x[i])
    else push(after, 'add', y[j])
  }
  const size = (s) => String(s).replace(/\s+/g, '').length
  return { before, after, ratio: shared / Math.max(1, size(a), size(b)) }
}

/**
 * Line diff of two texts. Returns { tooLong: true } when the texts are past the guards, otherwise
 * { blocks, added, removed, lines: [linesBefore, linesAfter] }. blocks alternate between
 *   { t: 'same', lines: [{ a, b, text }] }                         a and b are 1-based line numbers
 *   { t: 'change', del: [{ a, text, parts? }], add: [{ b, text, parts? }] }
 * A removed line and the added line in the same place are compared word by word; when they share enough (`similar`, 0 to 1)
 * each carries `parts`, the pieces from diffWords, so only the words that changed are highlighted.
 */
export function diffText(before, after, { similar = 0.3, limits = DIFF_LIMITS } = {}) {
  const sa = String(before ?? ''), sb = String(after ?? '')
  if (sa.length + sb.length > limits.chars) return { tooLong: true }
  const A = splitLines(sa), B = splitLines(sb)
  const ops = lcsOps(A, B, limits.cells)
  if (!ops) return { tooLong: true }
  const blocks = []
  let added = 0, removed = 0
  for (const [t, i, j] of ops) {
    let last = blocks[blocks.length - 1]
    if (t === 'same') {
      if (!last || last.t !== 'same') blocks.push(last = { t: 'same', lines: [] })
      last.lines.push({ a: i + 1, b: j + 1, text: A[i] })
    } else {
      if (!last || last.t !== 'change') blocks.push(last = { t: 'change', del: [], add: [] })
      if (t === 'del') { last.del.push({ a: i + 1, text: A[i] }); removed++ } else { last.add.push({ b: j + 1, text: B[j] }); added++ }
    }
  }
  for (const blk of blocks) {
    if (blk.t !== 'change') continue
    for (let k = 0; k < Math.min(blk.del.length, blk.add.length); k++) {
      const d = blk.del[k], a = blk.add[k]
      if (!d.text.trim() || !a.text.trim()) continue
      const w = diffWords(d.text, a.text)
      if (w && w.ratio >= similar) { d.parts = w.before; a.parts = w.after }
    }
  }
  return { blocks, added, removed, lines: [A.length, B.length] }
}
