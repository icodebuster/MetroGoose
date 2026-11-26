<script setup>
/**
 * Categories and the tagging rules that put bank transactions into them.
 * Rules are tried from the top; the first one whose keyword is in the description wins.
 */
import { computed, ref } from 'vue'
import { api } from '@/lib/api'
import { confirm, toast } from '@/lib/ui'
import { useLoad } from '@/composables/useLoad'
import { useTable } from '@/composables/useTable'
import { meta, reloadMeta } from '@/stores/meta'
import DataFrame from '@/components/app/DataFrame.vue'
import { day, NATURE_LABEL } from '@/lib/money'
import CategoryForm from './_parts/CategoryForm.vue'
import RuleForm from './_parts/RuleForm.vue'

const load = useLoad(async () => {
  const [categories, rules] = await Promise.all([api.get('/settings/categories'), api.get('/settings/rules')])
  return { categories, rules: rules.map((r, i) => ({ ...r, order: i + 1 })) }
})
const d = computed(() => load.data.value)
const tab = ref('categories')
const tabs = computed(() => [
  { key: 'categories', label: 'Categories', icon: 'tag', count: d.value?.categories.length ?? 0 },
  { key: 'rules', label: 'Rules', icon: 'filter', count: d.value?.rules.length ?? 0 },
])
async function refresh() { await Promise.all([load.reload(), reloadMeta().catch(() => {})]) }

/* ---- categories ---- */
const KIND = { income: ['Income', 'green'], expense: ['Expense', 'gray'], savings_in: ['Savings in', 'violet'], savings_out: ['Savings out', 'violet'], transfer: ['Internal transfer', 'blue'] }
const badgeTone = (t) => (t === 'brand' ? 'teal' : t || 'gray')
const cats = useTable({
  key: '/settings/categories',
  rows: () => d.value?.categories || [],
  columns: [
    { key: 'name', label: 'Category', sort: (r) => r.name.toLowerCase(), class: 'sm:min-w-[180px]' },
    { key: 'kind', label: 'Side', sort: true, class: 'max-sm:hidden' },
    { key: 'default_nature', label: 'Usual nature', sort: true, class: 'max-lg:hidden' },
    { key: 'transactions', label: 'Used', align: 'right', sort: true },
    { key: 'rules', label: 'Rules', align: 'right', sort: true, class: 'max-md:hidden' },
    { key: 'actions', label: '', align: 'right', nowrap: true, csv: () => '' },
  ],
  search: (r) => `${r.name} ${r.description || ''} ${KIND[r.kind]?.[0] || ''}`,
  views: [
    { key: 'all', label: 'All categories', match: () => true },
    { key: 'expense', label: 'Expenses', match: (r) => r.kind === 'expense' },
    { key: 'income', label: 'Income', match: (r) => r.kind === 'income' },
    { key: 'other', label: 'Savings and transfers', match: (r) => !['income', 'expense'].includes(r.kind) },
    { key: 'custom', label: 'Added by us', match: (r) => !r.is_system },
  ],
  pageSize: 50,
})
const catForm = ref(null)
async function removeCategory(c) {
  if (!(await confirm({ title: `Delete ${c.name}?`, body: 'The category is removed from every picker. This cannot be undone.', confirmLabel: 'Delete category', danger: true }))) return
  try { await api.del(`/settings/categories/${c.id}`); toast('Category deleted'); await refresh() } catch (e) { toast(e.message, 'error') }
}
const deleteBlock = (c) => (c.is_system ? 'Built-in categories cannot be deleted' : c.transactions || c.rules ? 'Move its transactions and rules to another category first' : '')

/* ---- rules ---- */
const DIRECTION = { debit: 'Money out', credit: 'Money in', any: 'Either' }
const SOURCE = { seed: ['Starter', 'gray'], user: ['Ours', 'teal'], ai: ['AI', 'violet'] }
const rules = useTable({
  key: '/settings/rules',
  rows: () => d.value?.rules || [],
  columns: [
    { key: 'order', label: '#', sort: true, width: '56px', class: 'max-sm:hidden' },
    { key: 'keyword', label: 'Description contains', sort: true, class: 'sm:min-w-[190px]' },
    { key: 'merchant', label: 'Merchant', sort: true, class: 'max-md:hidden' },
    { key: 'category', label: 'Category', sort: true, class: 'max-sm:hidden' },
    { key: 'nature', label: 'Nature', sort: true, class: 'max-xl:hidden' },
    { key: 'source', label: 'From', sort: true, class: 'max-lg:hidden' },
    { key: 'is_active', label: 'Active', sort: (r) => (r.is_active ? 1 : 0), align: 'center', csv: (r) => (r.is_active ? 'yes' : 'no') },
    { key: 'actions', label: '', align: 'right', nowrap: true, csv: () => '' },
  ],
  search: (r) => `${r.keyword} ${r.keyword2 || ''} ${r.merchant} ${r.category} ${r.subcategory || ''}`,
  views: [
    { key: 'all', label: 'All rules', match: () => true },
    { key: 'ours', label: 'Ours', match: (r) => r.source === 'user' },
    { key: 'ai', label: 'From AI', match: (r) => r.source === 'ai' },
    { key: 'dated', label: 'With an end date', match: (r) => !!r.date_to },
    { key: 'paused', label: 'Paused', match: (r) => !r.is_active },
  ],
  filters: {
    category: { label: 'Category', options: () => [...new Set((d.value?.rules || []).map((r) => r.category))].sort(), match: (r, v) => r.category === v },
    direction: { label: 'Applies to', options: () => Object.entries(DIRECTION).map(([value, label]) => ({ label, value })), match: (r, v) => r.direction === v },
  },
  sort: { key: 'order', dir: 'asc' },
  pageSize: 25,
})
const ruleForm = ref(null)
const merchantNames = computed(() => meta.merchants.map((m) => m.name))
const toggling = ref(null)
const ruleBody = (r, patch = {}) => ({ keyword: r.keyword, keyword2: r.keyword2, direction: r.direction, date_to: r.date_to, merchant_name: r.merchant, category_id: r.category_id,
  subcategory: r.subcategory, nature: r.nature, frequency: r.frequency, is_active: r.is_active, ...patch })
async function toggleRule(r) {
  toggling.value = r.id
  try {
    await api.put(`/settings/rules/${r.id}`, ruleBody(r, { is_active: !r.is_active }))
    toast(r.is_active ? `Rule for ${r.keyword} paused` : `Rule for ${r.keyword} is active`)
    await load.reload()
  } catch (e) { toast(e.message, 'error') } finally { toggling.value = null }
}
async function removeRule(r) {
  if (!(await confirm({ title: `Delete the rule for ${r.keyword}?`, body: 'Transactions already tagged keep their category. Future statements will no longer match this keyword.', confirmLabel: 'Delete rule', danger: true }))) return
  try { await api.del(`/settings/rules/${r.id}`); toast('Rule deleted'); await refresh() } catch (e) { toast(e.message, 'error') }
}
const reapplying = ref(false)
async function reapply() {
  if (!(await confirm({ title: 'Re-apply the rules?', body: 'Every transaction that was not categorised by hand is tagged again with the current rules. Choices made by hand are kept.', confirmLabel: 'Re-apply rules' }))) return
  reapplying.value = true
  try {
    const res = await api.post('/settings/rules/reapply')
    toast(res.changed ? `${res.changed} of ${res.checked} transactions re-tagged` : `Checked ${res.checked} transactions. Nothing changed`, res.changed ? 'success' : 'info')
    await refresh()
  } catch (e) { toast(e.message, 'error') } finally { reapplying.value = false }
}
function saved() { catForm.value = null; ruleForm.value = null; refresh() }
</script>
<template>
  <DataFrame title="Categories and rules" sub="How transactions are grouped, and the rules that tag new statements." :crumbs="['Settings', 'Categories and rules']" :load="load" period="none">
    <template #actions>
      <Btn v-if="tab === 'rules'" icon="refresh" :loading="reapplying" @click="reapply">Re-apply rules</Btn>
      <Btn v-if="tab === 'rules'" variant="primary" icon="plus" @click="ruleForm = { rule: null }">Add rule</Btn>
      <Btn v-else variant="primary" icon="plus" @click="catForm = { category: null }">Add category</Btn>
    </template>
    <template v-if="d">
      <Tabs v-model:active="tab" :items="tabs" />

      <template v-if="tab === 'categories'">
        <div class="mb-3"><ViewChips :table="cats" /></div>
        <DataTable :columns="cats.columns.value" :rows="cats.pageRows.value" @sort="cats.setSort">
          <template #toolbar>
            <Toolbar v-model:q="cats.q.value" search="Search categories">
              <template #right><TableControls :table="cats" export-name="categories" /></template>
            </Toolbar>
          </template>
          <template #cell-name="{ row }">
            <Badge :tone="badgeTone(row.tone)" dot>{{ row.name }}</Badge>
            <Badge v-if="!row.is_system" tone="teal" outline class="ml-2">Added by us</Badge>
            <span v-if="row.description" class="mt-1 block max-w-[440px] text-xs text-ink-3 max-sm:hidden">{{ row.description }}</span>
          </template>
          <template #cell-kind="{ row }"><Badge :tone="KIND[row.kind]?.[1] || 'gray'">{{ KIND[row.kind]?.[0] || row.kind }}</Badge></template>
          <template #cell-default_nature="{ row }">{{ NATURE_LABEL[row.default_nature] || row.default_nature }}</template>
          <template #cell-actions="{ row }">
            <RowActions always :actions="[
              { icon: 'edit', title: `Edit ${row.name}`, click: () => (catForm = { category: row }) },
              { icon: 'trash', title: deleteBlock(row) || `Delete ${row.name}`, danger: true, disabled: !!deleteBlock(row), click: () => removeCategory(row) },
            ]" />
          </template>
          <template #empty><EmptyState icon="tag" title="No categories match" text="Clear the search or pick another view." small /></template>
          <template #footer><Pager :table="cats" /></template>
        </DataTable>
        <p class="mt-3 text-xs text-ink-3">Built-in categories can be renamed but not deleted. A category you added can be deleted once no transaction or rule uses it.</p>
      </template>

      <template v-else>
        <Alert tone="blue" title="How rules work" class="mb-4">
          When a statement is imported, each bank description is checked against these rules from the top. The first rule whose keyword is in the description wins, so order matters:
          rules we add go to the top, ahead of the starter set. Money out that no rule covers is sent to the AI and lands in Review.
        </Alert>
        <div class="mb-3"><ViewChips :table="rules" /></div>
        <DataTable :columns="rules.columns.value" :rows="rules.pageRows.value" @sort="rules.setSort">
          <template #toolbar>
            <Toolbar v-model:q="rules.q.value" search="Keyword, merchant or category">
              <FilterChip :table="rules" name="category" icon="tag" />
              <FilterChip :table="rules" name="direction" icon="filter" />
              <template #right><TableControls :table="rules" export-name="rules" /></template>
            </Toolbar>
          </template>
          <template #cell-order="{ row }"><span class="text-ink-3">{{ row.order }}</span></template>
          <template #cell-keyword="{ row }">
            <span :class="['break-words font-mono text-[12.5px] font-semibold', row.is_active ? 'text-ink' : 'text-ink-4 line-through']">{{ row.keyword }}</span>
            <span v-if="row.keyword2" class="font-mono text-[12.5px] text-ink-3"> + {{ row.keyword2 }}</span>
            <span class="mt-0.5 block text-xs text-ink-3">{{ DIRECTION[row.direction] }}<template v-if="row.date_to"> · until {{ day(row.date_to) }}</template><span class="md:hidden"> · {{ row.merchant }}</span><span class="sm:hidden"> · {{ row.category }}</span></span>
          </template>
          <template #cell-category="{ row }">{{ row.category }}<span v-if="row.subcategory" class="mt-0.5 block text-xs text-ink-3">{{ row.subcategory }}</span></template>
          <template #cell-nature="{ row }">{{ NATURE_LABEL[row.nature] || row.nature }}<span class="block text-xs text-ink-3">{{ row.frequency }}</span></template>
          <template #cell-source="{ row }"><Badge :tone="SOURCE[row.source]?.[1] || 'gray'">{{ SOURCE[row.source]?.[0] || row.source }}</Badge></template>
          <template #cell-is_active="{ row }">
            <Switch :checked="row.is_active" :disabled="toggling === row.id" :aria-label="`Rule for ${row.keyword} is ${row.is_active ? 'active' : 'paused'}`" @click="toggleRule(row)" />
          </template>
          <template #cell-actions="{ row }">
            <RowActions always :actions="[{ icon: 'edit', title: `Edit the rule for ${row.keyword}`, click: () => (ruleForm = { rule: row }) }, { icon: 'trash', title: `Delete the rule for ${row.keyword}`, danger: true, click: () => removeRule(row) }]" />
          </template>
          <template #empty><EmptyState icon="filter" title="No rules match" text="Clear the search and filters, or add a rule." small /></template>
          <template #footer><Pager :table="rules" /></template>
        </DataTable>
      </template>
    </template>

    <CategoryForm v-if="catForm" :category="catForm.category" @close="catForm = null" @saved="saved" />
    <RuleForm v-if="ruleForm" :rule="ruleForm.rule" :merchants="merchantNames" @close="ruleForm = null" @saved="saved" />
  </DataFrame>
</template>
