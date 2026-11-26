/**
 * Class strings for the tables on a printed document (PrintPaper, DocHeader, DocMeta, DocSignOff, PaperBox).
 * They are strings, not a component, so a document table stays a plain <table> with its own columns:
 *   <table :class="DOC_TABLE"><thead><tr><th class="w-11 !text-right">Qty</th><th>Description</th></tr></thead> ... </table>
 * Kept here in full so Tailwind sees every class name.
 */
/** Ruled document table. Right or centre align a cell with !text-right or !text-center. */
export const DOC_TABLE = 'w-full border-collapse text-[12.5px] [&_th]:border-b-[1.5px] [&_th]:border-ink [&_th]:px-1.5 [&_th]:py-2 [&_th]:text-left [&_th]:text-[10.5px] [&_th]:font-bold [&_th]:uppercase [&_th]:tracking-[0.06em] [&_th]:text-ink-3 [&_td]:border-b [&_td]:border-line [&_td]:px-1.5 [&_td]:py-[9px] [&_td]:align-top [&_td]:text-ink'
/** A group row inside DOC_TABLE: <td colspan="5" :class="DOC_GROUP">Crate 1 · 4 lines</td> */
export const DOC_GROUP = 'bg-surface-3 !py-1.5 text-[11.5px] font-bold uppercase tracking-[0.03em] !text-ink-2'
/** A total row cell inside DOC_TABLE. */
export const DOC_TOTAL = 'border-t-[1.5px] !border-b-0 !border-t-ink font-bold'
/** A section heading on a sheet: <h3 :class="DOC_HEADING">Labour</h3> */
export const DOC_HEADING = 'mb-2 text-[13px] font-bold text-ink'
/** A ruled line to write on: <div v-for="n in 4" :key="n" :class="DOC_RULE" /> */
export const DOC_RULE = 'h-[30px] border-b border-line-strong'
