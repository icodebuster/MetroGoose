<script setup>
/**
 * Coles spending by group, category and subcategory (the product categories on the receipts, not the bank categories).
 * Open a group or category, then select a subcategory to see what was bought in it. Opens on one category from the overview (?category=).
 */
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useSpending } from '@/stores/spending'
import { breakdown, sum } from '@/lib/spending/analytics'
import { money, moneyWhole, pct } from '@/lib/spending/format'
import SpendingFrame from './_parts/SpendingFrame.vue'
import RankList from './_parts/RankList.vue'

const route = useRoute()
const router = useRouter()
const { db, scope, resetFilters } = useSpending()
const items = computed(() => scope.value.items)
const total = computed(() => sum(items.value, (i) => i.net_amount))
const essentials = computed(() => sum(items.value.filter((i) => i.category.is_essential), (i) => i.net_amount))

// Group > category > subcategory, each with its total.
const tree = computed(() => {
  const groups = new Map()
  const node = (key, name, extra = {}) => ({ key, name, value: 0, count: 0, discount: 0, children: new Map(), ...extra })
  for (const it of items.value) {
    const c = it.category
    if (!groups.has(c.group_name)) groups.set(c.group_name, node(`g:${c.group_name}`, c.group_name))
    const g = groups.get(c.group_name)
    if (!g.children.has(c.category_name)) g.children.set(c.category_name, node(`c:${c.category_name}`, c.category_name))
    const cat = g.children.get(c.category_name)
    if (!cat.children.has(c.category_id)) cat.children.set(c.category_id, node(`s:${c.category_id}`, c.subcategory_name, { subId: c.category_id, essential: c.is_essential }))
    const sub = cat.children.get(c.category_id)
    for (const n of [g, cat, sub]) { n.value += it.net_amount; n.count += 1; n.discount += it.discount_amount }
  }
  const finish = (map) => [...map.values()]
    .map((n) => ({ ...n, share: total.value ? n.value / total.value : 0, children: n.children.size ? finish(n.children) : [] }))
    .sort((a, b) => b.value - a.value)
  return finish(groups)
})

const expanded = ref(new Set())
const selectedSub = ref(null)
// Open every group once the data is there, and the category named in the link.
let opened = false
watch(tree, (groups) => {
  if (opened || !groups.length) return
  opened = true
  const open = new Set(groups.map((g) => g.key))
  const wanted = route.query.category ? `c:${route.query.category}` : null
  if (wanted) {
    open.add(wanted)
    const cat = groups.flatMap((g) => g.children).find((c) => c.key === wanted)
    if (cat?.children.length) selectedSub.value = cat.children[0].subId
  }
  expanded.value = open
}, { immediate: true })

function toggle(key) {
  const next = new Set(expanded.value)
  next.has(key) ? next.delete(key) : next.add(key)
  expanded.value = next
}
const allOpen = computed(() => tree.value.every((g) => expanded.value.has(g.key) && g.children.every((c) => expanded.value.has(c.key))))
function toggleAll() {
  expanded.value = allOpen.value ? new Set() : new Set(tree.value.flatMap((g) => [g.key, ...g.children.map((c) => c.key)]))
}

const COLS = [
  { key: 'name', label: 'Category', class: 'min-w-[160px] sm:min-w-[220px]' },
  { key: 'value', label: 'Spent', align: 'right' },
  { key: 'share', label: 'Share', align: 'right' },
  { key: 'count', label: 'Lines', align: 'right', class: 'max-sm:hidden' },
  { key: 'discount', label: 'Saved', align: 'right', class: 'max-sm:hidden' },
]
const INDENT = ['pl-0', 'pl-5', 'pl-10']
const rows = computed(() => {
  const out = []
  const push = (n, level) => out.push({
    ...n, id: n.key, level,
    _class: level === 0 ? '[&>td]:bg-surface-2 [&>td]:font-semibold [&>td]:text-ink' : level === 2 && selectedSub.value === n.subId ? '[&>td]:!bg-brand-50' : '',
  })
  for (const g of tree.value) {
    push(g, 0)
    if (!expanded.value.has(g.key)) continue
    for (const c of g.children) {
      push(c, 1)
      if (!expanded.value.has(c.key)) continue
      for (const s of c.children) push(s, 2)
    }
  }
  return out
})
const pick = (r) => (r.level === 2 ? (selectedSub.value = r.subId) : toggle(r.key))

const selectedCategory = computed(() => db.value?.categories.find((c) => c.category_id === selectedSub.value) || null)
const subItems = computed(() => items.value.filter((i) => i.category.category_id === selectedSub.value))
const subProducts = computed(() => breakdown(subItems.value, (i) => i.product.standard_name).map((r) => ({ ...r, sublabel: `${r.count} ${r.count === 1 ? 'purchase' : 'purchases'}` })))
const openProduct = (row) => router.push({ name: 'spending-products', query: { name: row.key } })
</script>
<template>
  <SpendingFrame title="Categories" :sub="`${moneyWhole(total)} across ${items.length} item lines. Open a group, then select a subcategory to see what is in it.`" :crumbs="[['Coles spending', '/spending'], 'Categories']">
    <Card v-if="!items.length">
      <EmptyState icon="search" title="No spending matches these filters" text="Try a wider date range, or clear the filters.">
        <template #actions><Btn icon="x" @click="resetFilters">Clear filters</Btn></template>
      </EmptyState>
    </Card>

    <template v-else>
      <Card class="mb-4" title="Essentials and extras" sub="Snacks, sweets, ice cream, soft drinks, kitchenware, party supplies and toys count as extras." icon="pie">
        <SegmentBar :data="[{ label: 'Essentials', value: essentials }, { label: 'Treats and extras', value: Math.max(0, total - essentials), tone: 'amber' }]" :format="moneyWhole" />
      </Card>

      <div class="grid items-start gap-4 lg:grid-cols-[minmax(0,1fr)_360px]">
        <Card title="Groups, categories and subcategories" flush bordered>
          <template #actions><Btn size="sm" variant="ghost" :icon="allOpen ? 'chevrons-down-up' : 'chevrons-up-down'" @click="toggleAll">{{ allOpen ? 'Collapse all' : 'Expand all' }}</Btn></template>
          <DataTable :columns="COLS" :rows="rows" bare compact>
            <template #cell-name="{ row }">
              <button type="button" :class="['flex items-center gap-1.5 rounded text-left outline-none focus-visible:focus-ring', INDENT[row.level], row.level === 2 && 'hover:underline']"
                :aria-expanded="row.level < 2 ? expanded.has(row.key) : undefined" :aria-pressed="row.level === 2 ? selectedSub === row.subId : undefined" @click="pick(row)">
                <Icon v-if="row.level < 2" name="chevron-right" :class="['!size-4 shrink-0 text-ink-4 transition-transform motion-reduce:transition-none', expanded.has(row.key) && 'rotate-90']" />
                <span v-else class="w-4 shrink-0" />
                <span>{{ row.name }}</span>
                <Badge v-if="row.level === 2 && !row.essential" size="sm" outline>Extra</Badge>
              </button>
            </template>
            <template #cell-value="{ row }">{{ money(row.value) }}</template>
            <template #cell-share="{ row }"><span class="font-normal text-ink-3">{{ pct(row.share, 1) }}</span></template>
            <template #cell-discount="{ row }"><span v-if="row.discount" class="text-emerald-700 dark:text-emerald-300">{{ money(row.discount) }}</span></template>
          </DataTable>
        </Card>

        <aside class="lg:sticky lg:top-[84px]">
          <Card v-if="!selectedCategory"><EmptyState icon="pointer" title="Select a subcategory" text="What was bought in it shows here." small /></Card>
          <Card v-else :title="selectedCategory.subcategory_name" :sub="`${selectedCategory.group_name} / ${selectedCategory.category_name}, ${money(sum(subItems, (i) => i.net_amount))}`">
            <template #actions><TextLink :to="`/spending/products?sub=${selectedCategory.category_id}`">Products</TextLink></template>
            <RankList v-if="subProducts.length" :rows="subProducts" :format="moneyWhole" @select="openProduct" />
            <p v-else class="text-[13.5px] text-ink-3">Nothing bought here in this period.</p>
          </Card>
        </aside>
      </div>
    </template>
  </SpendingFrame>
</template>
