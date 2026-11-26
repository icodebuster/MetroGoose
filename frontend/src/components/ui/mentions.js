/**
 * @mention parsing shared by <CommentComposer> (which names were mentioned) and <CommentThread> (highlighting them).
 *   splitMentions('Thanks @Sam Rivera, see you there', ['Sam Rivera', 'Morgan Lee'])
 *     -> [{ text: 'Thanks ' }, { text: '@Sam Rivera', name: 'Sam Rivera' }, { text: ', see you there' }]
 *   mentionsIn(text, names) -> ['Sam Rivera']   each name once, in the order written
 * Only names from the list count, the longest name wins ("@Sam Lee" is not "@Sam") and case is ignored.
 * An @ in the middle of a word (an email address) is left alone.
 */
const esc = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')

export function splitMentions(text, names = []) {
  const src = String(text ?? '')
  const list = [...new Set(names.filter(Boolean).map(String))].sort((a, b) => b.length - a.length)
  if (!src) return []
  if (!list.length || !src.includes('@')) return [{ text: src }]
  const re = new RegExp(`(^|[^\\w@])@(${list.map(esc).join('|')})(?!\\w)`, 'gi')
  const out = []
  let last = 0, m
  while ((m = re.exec(src))) {
    const at = m.index + m[1].length
    if (at > last) out.push({ text: src.slice(last, at) })
    out.push({ text: src.slice(at, re.lastIndex), name: list.find((n) => n.toLowerCase() === m[2].toLowerCase()) })
    last = re.lastIndex
  }
  if (last < src.length) out.push({ text: src.slice(last) })
  return out
}

export const mentionsIn = (text, names) => [...new Set(splitMentions(text, names).filter((s) => s.name).map((s) => s.name))]

/**
 * The @word being typed just before the caret, or null: { start, text } where start is the index of the @.
 * One space is allowed, so "@sam ri" keeps matching "Sam Rivera".
 */
export function mentionQuery(value, caret) {
  const m = String(value ?? '').slice(0, caret).match(/(?:^|[\s(])@([^\s@]*(?: [^\s@]*)?)$/)
  return m ? { start: caret - m[1].length - 1, text: m[1] } : null
}
