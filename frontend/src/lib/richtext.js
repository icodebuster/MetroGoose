/**
 * Rich text helpers shared by <RichTextEditor> and <RichTextView>.
 * - sanitizeHtml(html): keeps a small safe set of tags and attributes and tidies the result into blocks. Everything a
 *   user types, pastes or loads goes through it, so the string is safe to show with v-html.
 * - htmlToText(html): the plain text, one line per block, for counting and for search.
 * - fillTokens(html, values): replaces token spans with sample values, for a preview.
 * - RICH_TEXT: the classes that style the content (lists, links, headings, quotes, tokens). Use the same string wherever
 *   the HTML is shown so the editor and the read view match.
 * A placeholder token is stored as <span data-token="contact_first_name">%{contact_first_name}</span>.
 */

/** Tag -> attributes it may keep. */
const ALLOWED = { P: [], BR: [], B: [], STRONG: [], I: [], EM: [], U: [], S: [], STRIKE: [], UL: [], OL: [], LI: [], H2: [], BLOCKQUOTE: [], A: ['href'], SPAN: ['data-token', 'data-filled'], DIV: [] }
/** Removed with their content; any other unknown tag is unwrapped and its text kept. */
const DROP = new Set(['SCRIPT', 'STYLE', 'IFRAME', 'OBJECT', 'EMBED', 'TEMPLATE', 'NOSCRIPT', 'SVG', 'MATH', 'LINK', 'META', 'HEAD', 'TITLE', 'FORM', 'INPUT', 'BUTTON', 'SELECT', 'TEXTAREA', 'IMG', 'VIDEO', 'AUDIO'])
const BLOCK = new Set(['P', 'UL', 'OL', 'H2', 'BLOCKQUOTE'])
const SAFE_URL = /^(https?:|mailto:|tel:)/i

const parse = (html) => { const t = document.createElement('template'); t.innerHTML = String(html ?? ''); return t }

function clean(node) {
  for (const child of [...node.childNodes]) {
    if (child.nodeType === 3) continue
    if (child.nodeType !== 1 || DROP.has(child.tagName)) { child.remove(); continue }
    const tag = child.tagName
    clean(child)
    const keep = ALLOWED[tag]
    if (!keep || (tag === 'SPAN' && !child.hasAttribute('data-token'))) { child.replaceWith(...child.childNodes); continue }
    for (const a of [...child.attributes]) if (!keep.includes(a.name)) child.removeAttribute(a.name)
    if (tag === 'A') {
      const href = child.getAttribute('href') || ''
      if (!SAFE_URL.test(href)) { child.replaceWith(...child.childNodes); continue }
    }
    if (tag === 'DIV') { const p = document.createElement('p'); p.append(...child.childNodes); child.replaceWith(p) }
    // A list made inside a paragraph serialises as <p></p><ul>...</ul><p></p>: drop the hollow paragraphs (a blank line is <p><br></p> and stays).
    else if (tag === 'P' && !child.childNodes.length) child.remove()
  }
}

/** Top level is blocks only: loose text and inline tags (a first line typed into an empty editor) are wrapped in <p>. */
function blocks(root) {
  let run = null
  for (const child of [...root.childNodes]) {
    if (child.nodeType === 1 && BLOCK.has(child.tagName)) { run = null; continue }
    if (!run) { if (child.nodeType === 3 && !child.textContent.trim()) { child.remove(); continue } run = document.createElement('p'); child.before(run) }
    run.append(child)
  }
}

export function sanitizeHtml(html) {
  const t = parse(html)
  clean(t.content)
  blocks(t.content)
  return t.innerHTML
}

export function htmlToText(html) {
  const t = parse(html)
  let out = ''
  const walk = (n) => {
    for (const c of n.childNodes) {
      if (c.nodeType === 3) out += c.textContent
      else if (c.nodeType === 1) { if (c.tagName === 'BR') out += '\n'; else { walk(c); if (BLOCK.has(c.tagName) || c.tagName === 'LI') out += '\n' } }
    }
  }
  walk(t.content)
  return out.replace(/ /g, ' ').replace(/\n{3,}/g, '\n\n').trim()
}

/** Links in shown content open in a new tab. The stored HTML keeps only href, so saving never changes it. */
export function openInNewTab(root) { for (const a of root.querySelectorAll('a')) { a.setAttribute('target', '_blank'); a.setAttribute('rel', 'noopener noreferrer') } }

/** Tokens that have a value become that value (marked data-filled so the view can highlight it); the rest stay as chips. */
export function fillTokens(html, values = {}) {
  const t = parse(sanitizeHtml(html))
  openInNewTab(t.content)
  for (const el of t.content.querySelectorAll('[data-token]')) {
    const v = values[el.getAttribute('data-token')]
    if (v == null || v === '') continue
    // A filled token stops being a chip: it reads as ordinary text with a highlight, so only data-filled stays.
    el.textContent = String(v); el.removeAttribute('data-token'); el.setAttribute('data-filled', '')
  }
  return t.innerHTML
}

/** Token names used in the HTML, in order, without repeats. */
export function tokensIn(html) {
  return [...new Set([...parse(html).content.querySelectorAll('[data-token]')].map((el) => el.getAttribute('data-token')))]
}

export const RICH_TEXT = [
  'break-words text-[13.5px] leading-[21px] text-ink [&>*+*]:mt-2.5',
  '[&_ul]:list-disc [&_ul]:pl-5 [&_ol]:list-decimal [&_ol]:pl-5 [&_li]:my-0.5',
  '[&_a]:font-medium [&_a]:text-brand-700 [&_a]:underline [&_a]:underline-offset-2',
  '[&_h2]:text-[16px] [&_h2]:font-semibold [&_h2]:leading-6',
  '[&_blockquote]:border-l-2 [&_blockquote]:border-line-strong [&_blockquote]:pl-3 [&_blockquote]:text-ink-3',
  '[&_[data-token]]:whitespace-nowrap [&_[data-token]]:rounded-[5px] [&_[data-token]]:border [&_[data-token]]:border-brand-200 [&_[data-token]]:bg-brand-50 [&_[data-token]]:px-1.5 [&_[data-token]]:py-px [&_[data-token]]:font-mono [&_[data-token]]:text-[12px] [&_[data-token]]:font-medium [&_[data-token]]:text-brand-700',
  '[&_[data-filled]]:rounded-[4px] [&_[data-filled]]:border [&_[data-filled]]:border-amber-200 [&_[data-filled]]:bg-amber-50 [&_[data-filled]]:px-1 dark:[&_[data-filled]]:border-amber-500/30 dark:[&_[data-filled]]:bg-amber-500/15',
].join(' ')
