/**
 * App-wide feedback: toasts, confirm/prompt dialogs and the document viewer. Hosted once in App.vue.
 *   toast('Lead created')                          toast('Could not save', 'error')
 *   if (await confirm({ title: 'Delete company?', body: '...', confirmLabel: 'Delete', danger: true })) ...
 *   const name = await prompt({ title: 'Save view', label: 'View name', value: 'My view' })   // null when cancelled
 *   viewFiles([pdfFile(documentId, 'statement.pdf', 'Imported 3 Sep')])            // an imported PDF, over the page
 *   viewFiles(files, 2)                                                            // several, opened on the third
 */
import { reactive } from 'vue'

export const toasts = reactive([])
let tid = 0
export function toast(message, kind = 'success', opts = {}) {
  const t = { id: ++tid, message, kind, action: opts.action, actionLabel: opts.actionLabel }
  toasts.push(t)
  setTimeout(() => dismissToast(t.id), opts.duration || 3500)
  return t.id
}
export function dismissToast(id) { const i = toasts.findIndex((t) => t.id === id); if (i >= 0) toasts.splice(i, 1) }

export const dialog = reactive({ open: false, kind: 'confirm', title: '', body: '', confirmLabel: 'Confirm', cancelLabel: 'Cancel', danger: false, label: '', value: '', placeholder: '', resolve: null })
function ask(cfg) {
  return new Promise((resolve) => Object.assign(dialog, { open: true, danger: false, confirmLabel: 'Confirm', cancelLabel: 'Cancel', body: '', label: '', value: '', placeholder: '', ...cfg, resolve }))
}
export const confirm = (cfg) => ask({ kind: 'confirm', ...cfg })
export const prompt = (cfg) => ask({ kind: 'prompt', confirmLabel: 'Save', ...cfg })
export function settleDialog(result) { dialog.open = false; dialog.resolve?.(result); dialog.resolve = null }

/* ---- document viewer: the original PDFs kept from each import ---- */
export const viewer = reactive({ open: false, index: 0, items: [] })
/** Open the viewer on items [{ src, name, type, meta }], starting at index. With several, the viewer steps between them. */
export function viewFiles(items, index = 0) { Object.assign(viewer, { items, index: Math.max(0, index), open: true }) }
/** The stored PDF of one imported document (a statement or a receipt), as a viewer item. meta is a line shown under its name. */
export const pdfFile = (documentId, name, meta) => ({ src: `/api/imports/${documentId}/file`, name: name || 'Document.pdf', type: 'pdf', meta })
