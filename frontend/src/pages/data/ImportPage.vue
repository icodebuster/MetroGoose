<script setup>
/**
 * Import: drop bank statement and receipt PDFs. Each file is recognised, checked (balances reconcile, receipts add up),
 * tagged and saved on its own. "Check first" shows what would happen without saving anything.
 */
import { computed, ref } from 'vue'
import { api } from '@/lib/api'
import { pdfFile, toast, viewFiles } from '@/lib/ui'
import { useLoad } from '@/composables/useLoad'
import { useTable } from '@/composables/useTable'
import { meta, reloadMeta } from '@/stores/meta'
import { refreshReviewCount } from '@/stores/review'
import { useSpending } from '@/stores/spending'
import { day, dollars } from '@/lib/money'
import DataFrame from '@/components/app/DataFrame.vue'

const files = ref([])
const busy = ref('')
const results = ref(null) // { results, counts, dryRun }
const history = useLoad(() => api.get('/imports'))
const spending = useSpending()

const STATUS = {
  imported: { label: 'Imported', tone: 'green' }, duplicate: { label: 'Already loaded', tone: 'gray' },
  rejected: { label: 'Not imported', tone: 'red' }, preview: { label: 'Looks good', tone: 'blue' },
}
const KIND = { bank_statement: 'Bank statement', receipt: 'Receipt', unknown: 'Unknown' }

async function send(dryRun) {
  if (!files.value.length) return
  busy.value = dryRun ? 'check' : 'import'
  try {
    const form = new FormData()
    for (const f of files.value) form.append('files', f.file, f.name)
    form.append('dry_run', dryRun ? 'true' : 'false')
    const r = await api.upload('/imports', form)
    results.value = { ...r, dryRun }
    if (dryRun) { toast(`${r.counts.preview} file${r.counts.preview === 1 ? '' : 's'} ready to import${r.counts.rejected ? `, ${r.counts.rejected} with a problem` : ''}.`, r.counts.rejected ? 'error' : 'info'); return }
    files.value = []
    const linked = r.results.reduce((a, x) => a + (x.receipts_linked || 0), 0)
    toast(`${r.counts.imported} imported${r.counts.duplicate ? `, ${r.counts.duplicate} already loaded` : ''}${r.counts.rejected ? `, ${r.counts.rejected} not imported` : ''}${linked ? `. ${linked} receipt${linked === 1 ? '' : 's'} linked to bank payments` : ''}.`,
      r.counts.rejected ? 'error' : 'success')
    history.reload()
    reloadMeta().catch(() => {})
    refreshReviewCount()
    spending.reload().catch(() => {})
  } catch (e) { toast(e.message, 'error') } finally { busy.value = '' }
}
// The stored PDF opens in the viewer, which steps through the other files listed.
function viewFile(row) {
  const withFile = t.rows.value.filter((r) => r.has_file)
  viewFiles(withFile.map((r) => pdfFile(r.id, r.file_name, `${KIND[r.kind] || 'Document'}, imported ${day(r.created_at)}`)), withFile.indexOf(row))
}
const toReview = computed(() => (results.value?.dryRun ? 0 : (results.value?.results || []).reduce((a, r) => a + (r.uncategorised || 0) + (r.ai_suggested || 0) + (r.new_products || 0), 0)))

const t = useTable({
  key: '/imports',
  rows: () => history.data.value || [],
  columns: [
    { key: 'file_name', label: 'File', sort: true, class: 'min-w-[220px]' },
    { key: 'kind', label: 'Type', sort: true },
    { key: 'status', label: 'Result', sort: true },
    { key: 'period_to', label: 'Period', sort: true, nowrap: true },
    { key: 'rows_new', label: 'New rows', align: 'right', sort: true },
    { key: 'created_at', label: 'Imported', sort: true, nowrap: true },
  ],
  search: (r) => `${r.file_name} ${r.account || ''} ${r.message || ''}`,
  views: [
    { key: 'all', label: 'All files', match: () => true },
    { key: 'statements', label: 'Bank statements', match: (r) => r.kind === 'bank_statement' },
    { key: 'receipts', label: 'Receipts', match: (r) => r.kind === 'receipt' },
    { key: 'rejected', label: 'Not imported', match: (r) => r.status === 'rejected' },
  ],
  sort: { key: 'created_at', dir: 'desc' },
  pageSize: 20,
})
</script>
<template>
  <DataFrame title="Import" sub="Upload CommBank transaction listings and Coles receipts as PDF. Nothing is saved unless it adds up." :crumbs="['Data', 'Import']" :load="history" period="none">
    <div class="mb-6 grid gap-6 lg:grid-cols-[minmax(0,1fr)_320px]">
      <Card title="Upload PDFs" icon="upload">
        <FileDrop v-model="files" accept=".pdf" multiple manual :max-size="20" :max-files="60" title="Drag statement and receipt PDFs here" hint="PDF only, up to 20 MB each. Mix statements and receipts freely." :disabled="!!busy" />
        <div class="mt-4 flex flex-wrap items-center gap-2">
          <Btn variant="primary" icon="upload" :loading="busy === 'import'" :disabled="!files.length || !!busy" @click="send(false)">Import {{ files.length || '' }} file{{ files.length === 1 ? '' : 's' }}</Btn>
          <Btn icon="eye" :loading="busy === 'check'" :disabled="!files.length || !!busy" @click="send(true)">Check first</Btn>
          <span class="text-sm text-ink-3">Check first reads the files and reports what would happen. Nothing is saved.</span>
        </div>
      </Card>
      <Card title="How it works" icon="info">
        <ul class="flex flex-col gap-3 text-sm text-ink-2">
          <li><span class="font-semibold text-ink">Bank statements.</span> Every row is read and the running balance is checked. Rows already loaded are skipped, so overlapping statements are fine.</li>
          <li><span class="font-semibold text-ink">Receipts.</span> Item lines, deals and totals must add up to the printed total. Each receipt is then bound to the bank payment that paid for it.</li>
          <li><span class="font-semibold text-ink">Categories.</span> Known merchants and products are tagged by your rules.
            <template v-if="meta.ai.enabled">New ones are categorised by AI ({{ meta.ai.model }}) and placed in Review.</template>
            <template v-else>AI is off, so new ones wait in Review as uncategorised. Add ANTHROPIC_API_KEY to .env to switch it on.</template></li>
        </ul>
      </Card>
    </div>

    <Card v-if="results" :title="results.dryRun ? 'Check result - nothing saved yet' : 'Import result'" icon="list-checks" class="mb-6">
      <template #actions>
        <Btn v-if="toReview" size="sm" variant="primary" to="/review" icon-right="arrow-right">Review {{ toReview }} item{{ toReview === 1 ? '' : 's' }}</Btn>
        <Btn size="sm" variant="ghost" icon="x" @click="results = null">Dismiss</Btn>
      </template>
      <ul class="flex flex-col divide-y divide-line">
        <li v-for="r in results.results" :key="r.file_name" class="py-3 first:pt-0 last:pb-0">
          <div class="flex flex-wrap items-center gap-2">
            <FileIcon :name="r.file_name" />
            <span class="min-w-0 break-all font-medium text-ink">{{ r.file_name }}</span>
            <Badge :tone="STATUS[r.status]?.tone || 'gray'" dot>{{ STATUS[r.status]?.label || r.status }}</Badge>
            <Badge v-if="r.kind !== 'unknown'" tone="gray">{{ KIND[r.kind] }}</Badge>
          </div>
          <p class="mt-1 text-sm" :class="r.status === 'rejected' ? 'text-red-700 dark:text-red-300' : 'text-ink-2'">{{ r.message }}</p>
          <p v-for="w in r.warnings" :key="w" class="mt-1 text-sm text-amber-700 dark:text-amber-300">{{ w }}</p>
          <p v-if="r.status !== 'rejected' && r.status !== 'duplicate' && (r.uncategorised || r.ai_suggested || r.new_products || r.receipts_linked)" class="mt-1 text-xs text-ink-3">
            <template v-if="r.ai_suggested">{{ r.ai_suggested }} categorised by AI. </template>
            <template v-if="r.uncategorised">{{ r.uncategorised }} still uncategorised. </template>
            <template v-if="r.new_products">{{ r.new_products }} new product{{ r.new_products === 1 ? '' : 's' }}. </template>
            <template v-if="r.receipts_linked">{{ r.receipts_linked }} receipt{{ r.receipts_linked === 1 ? '' : 's' }} linked to bank payments.</template>
          </p>
          <template v-if="results.dryRun && r.preview_rows.length">
            <ul class="mt-2 rounded-lg border border-line text-sm">
              <li v-for="(p, i) in r.preview_rows.slice(0, 8)" :key="i" class="flex items-baseline justify-between gap-3 border-b border-line px-3 py-1.5 last:border-b-0">
                <span class="min-w-0 truncate"><span v-if="p.date" class="mr-2 text-ink-3">{{ day(p.date) }}</span><span class="text-ink-2">{{ p.description }}</span>
                  <span v-if="p.category" class="ml-2 text-xs text-ink-3">{{ p.category }}</span></span>
                <span class="num shrink-0 text-ink">{{ dollars(p.amount) }}</span>
              </li>
            </ul>
            <p v-if="r.preview_rows.length > 8" class="mt-1 text-xs text-ink-3">and {{ r.preview_rows.length - 8 }} more new row{{ r.preview_rows.length - 8 === 1 ? '' : 's' }}.</p>
          </template>
        </li>
      </ul>
    </Card>

    <div class="mb-3 flex flex-wrap items-center justify-between gap-3"><h2 class="text-base font-semibold text-ink">Import history</h2><ViewChips :table="t" /></div>
    <DataTable :columns="t.columns.value" :rows="t.pageRows.value" @sort="t.setSort">
      <template #toolbar><Toolbar v-model:q="t.q.value" search="Search file name or message"><template #right><TableControls :table="t" export-name="import-history" /></template></Toolbar></template>
      <template #cell-file_name="{ row }">
        <TextLink v-if="row.has_file" :title="`View ${row.file_name}`" @click="viewFile(row)">{{ row.file_name }}</TextLink><span v-else class="text-ink">{{ row.file_name }}</span>
        <span v-if="row.message" class="block max-w-[520px] truncate text-xs text-ink-3" :title="row.message">{{ row.message }}</span>
      </template>
      <template #cell-kind="{ row }">{{ KIND[row.kind] || row.kind }}<span v-if="row.account" class="block text-xs text-ink-3">{{ row.account }}</span></template>
      <template #cell-status="{ row }"><Badge :tone="STATUS[row.status]?.tone || 'gray'" dot>{{ STATUS[row.status]?.label || row.status }}</Badge></template>
      <template #cell-period_to="{ row }">
        <template v-if="row.period_from && row.period_from !== row.period_to">{{ day(row.period_from) }} to {{ day(row.period_to) }}</template>
        <template v-else-if="row.period_to">{{ day(row.period_to) }}</template>
      </template>
      <template #cell-rows_new="{ row }"><span class="num">{{ row.rows_new }}</span><span v-if="row.rows_duplicate" class="block text-xs text-ink-3">{{ row.rows_duplicate }} already loaded</span></template>
      <template #cell-created_at="{ row }">{{ day(row.created_at) }}<span v-if="row.uploaded_by" class="block text-xs text-ink-3">{{ row.uploaded_by }}</span></template>
      <template #empty><EmptyState icon="upload" title="Nothing imported yet" text="Drop your first bank statement or receipt above." small /></template>
      <template #footer><Pager :table="t" /></template>
    </DataTable>
  </DataFrame>
</template>
