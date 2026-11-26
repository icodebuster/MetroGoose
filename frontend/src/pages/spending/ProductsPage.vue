<script setup>
/**
 * What was bought at Coles, by everyday name (all brands and sizes of an item together) or by exact product.
 * Select a row to see its price history and every purchase. Opens filtered from the overview (?name=) and categories (?sub=).
 */
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { useTable } from '@/composables/useTable'
import { useSpending } from '@/stores/spending'
import { productStats, unitPriceOf, unitsOf } from '@/lib/spending/analytics'
import { dateFull, dateMedium, dateShort, money, sizeText } from '@/lib/spending/format'
import SpendingFrame from './_parts/SpendingFrame.vue'

const route = useRoute()
const { db, scope, resetFilters } = useSpending()

const mode = ref('name') // 'name' = everyday names, 'product' = exact products
const selectedKey = ref(null)
watch(mode, () => { selectedKey.value = null })

const detailLine = (r) => {
  if (r.mode === 'product') return [r.product.brand, sizeText(r.product)].filter(Boolean).join(', ')
  return [r.brands.slice(0, 3).join(', '), r.products.length > 1 ? `${r.products.length} products` : sizeText(r.product)].filter(Boolean).join(', ')
}
const priceLabel = (r) => (r.lastPrice == null ? '' : r.products.every((p) => p.is_sold_by_weight) ? `${money(r.lastPrice)}/kg` : money(r.lastPrice))

const stats = computed(() => productStats(scope.value.items, mode.value).map((r) => ({
  ...r,
  id: r.key,
  detail: detailLine(r),
  sub: r.category.subcategory_name,
  price: priceLabel(r),
  text: `${r.name} ${r.brands.join(' ')} ${r.products.map((p) => p.receipt_name).join(' ')}`,
  _class: r.key === selectedKey.value ? '[&>td]:!bg-brand-50' : '',
})))

const t = useTable({
  key: '/spending/products',
  rows: () => stats.value,
  columns: [
    { key: 'name', label: 'Name', sort: (r) => r.name.toLowerCase(), class: 'min-w-[200px]' },
    { key: 'sub', label: 'Category', sort: true, class: 'max-md:hidden' },
    { key: 'times', label: 'Bought', align: 'right', sort: true },
    { key: 'price', label: 'Last price', align: 'right', sort: (r) => r.lastPrice, class: 'max-sm:hidden' },
    { key: 'lastDate', label: 'Last bought', sort: true, nowrap: true, class: 'max-xl:hidden' },
    { key: 'spent', label: 'Spent', align: 'right', sort: true },
  ],
  search: (r) => r.text,
  filters: {
    category: {
      label: 'Category',
      options: () => [...(db.value?.categories || [])].sort((a, b) => a.sort_order - b.sort_order).map((c) => ({ label: `${c.category_name}: ${c.subcategory_name}`, value: c.category_id })),
      match: (r, v) => r.category.category_id === v,
    },
  },
  sort: { key: 'spent', dir: 'desc' },
  pageSize: 25,
})

onMounted(() => {
  if (route.query.name) { t.q.value = String(route.query.name); selectedKey.value = `name:${route.query.name}` }
  if (route.query.sub) t.filters.category = [Number(route.query.sub)]
})

const selected = computed(() => stats.value.find((r) => r.key === selectedKey.value) || null)
const singleProduct = computed(() => (selected.value?.products.length === 1 ? selected.value.products[0] : null))
const history = computed(() => (selected.value && singleProduct.value ? selected.value.items.map((it) => ({ label: dateShort(it.invoice.purchase_date), price: unitPriceOf(it) })) : []))
const select = (r) => { selectedKey.value = selectedKey.value === r.key ? null : r.key }
function clearAll() { t.clearFilters(); resetFilters() }
</script>
<template>
  <SpendingFrame title="Products" sub="Everything bought at Coles. Select a row to see its price history and every time it was bought." :crumbs="[['Coles spending', '/spending'], 'Products']">
    <div class="grid items-start gap-4 lg:grid-cols-[minmax(0,1fr)_380px]">
      <DataTable :columns="t.columns.value" :rows="t.pageRows.value" @sort="t.setSort">
        <template #toolbar>
          <Toolbar v-model:q="t.q.value" search="Name or brand">
            <template #left><Segmented v-model="mode" :items="[{ key: 'name', label: 'Everyday names' }, { key: 'product', label: 'Exact products' }]" size="sm" /></template>
            <FilterChip :table="t" name="category" icon="filter" />
            <template #right><TableControls :table="t" export-name="coles-products" no-save /></template>
          </Toolbar>
        </template>
        <template #cell-name="{ row }">
          <button type="button" class="rounded text-left font-semibold text-ink outline-none hover:underline focus-visible:focus-ring" :aria-pressed="selectedKey === row.key" @click="select(row)">{{ row.name }}</button>
          <span v-if="row.detail" class="block text-xs text-ink-3">{{ row.detail }}</span>
        </template>
        <template #cell-sub="{ row }"><span class="text-ink-3">{{ row.sub }}</span></template>
        <template #cell-times="{ row }">{{ row.times }}<span class="text-ink-4">x</span></template>
        <template #cell-lastDate="{ row }">{{ row.lastDate ? dateMedium(row.lastDate) : '' }}</template>
        <template #cell-spent="{ row }"><span class="font-semibold text-ink">{{ money(row.spent) }}</span></template>
        <template #empty>
          <EmptyState icon="search" title="No products match" text="Try a shorter search or another category.">
            <template #actions><Btn icon="x" @click="clearAll">Clear search and filters</Btn></template>
          </EmptyState>
        </template>
        <template #footer><Pager :table="t" /></template>
      </DataTable>

      <aside class="max-lg:order-first lg:sticky lg:top-[84px]">
        <Card v-if="!selected" class="max-lg:hidden"><EmptyState icon="pointer" title="Select a product" text="Its price history and every purchase show here." small /></Card>
        <Card v-else :title="selected.name" :sub="`${selected.category.group_name} / ${selected.category.category_name} / ${selected.category.subcategory_name}`">
          <template #actions><Btn variant="ghost" size="sm" icon="x" title="Close" @click="selectedKey = null" /></template>
          <StatGrid :items="[{ l: 'Spent', v: money(selected.spent) }, { l: 'Times', v: selected.times }, { l: 'Saved', v: money(selected.discount), vtone: selected.discount ? 'green' : undefined }]" compact inline />

          <div v-if="history.length > 1" class="mb-5">
            <h3 class="mb-2 text-[13px] font-semibold text-ink-2">Price {{ singleProduct.is_sold_by_weight ? 'per kg' : 'each' }}</h3>
            <LineChart :labels="history.map((h) => h.label)" :series="[{ label: 'Price', data: history.map((h) => h.price) }]" :format="money" :tick-format="money" :from-zero="false" :height="180" :label="`Price history for ${selected.name}`" />
          </div>
          <p v-else-if="history.length === 1" class="mb-5 text-[13px] text-ink-3">Bought once, at {{ money(history[0].price) }}{{ singleProduct.is_sold_by_weight ? ' per kg' : '' }}. A price history shows from the second purchase.</p>
          <div v-else-if="selected.products.length > 1" class="mb-5">
            <h3 class="mb-2 text-[13px] font-semibold text-ink-2">Products under this name</h3>
            <ul class="flex flex-col gap-1 text-[13px]">
              <li v-for="p in selected.products" :key="p.product_id" class="flex justify-between gap-3">
                <span class="font-mono text-xs text-ink-2">{{ p.receipt_name }} {{ p.size_text }}</span>
                <span class="shrink-0 text-ink-3">{{ p.brand || 'No brand' }}</span>
              </li>
            </ul>
            <p class="mt-2 text-xs text-ink-3">Switch to Exact products to see a price history for one of them.</p>
          </div>

          <h3 class="mb-1 text-[13px] font-semibold text-ink-2">Purchases</h3>
          <ul class="divide-y divide-line text-[13px]">
            <li v-for="it in [...selected.items].reverse()" :key="it.invoice_item_id" class="flex items-baseline justify-between gap-3 py-2">
              <TextLink :to="`/spending/invoices/${it.invoice_id}`" class="shrink-0">{{ dateMedium(it.invoice.purchase_date) }}</TextLink>
              <span class="min-w-0 flex-1 truncate text-xs text-ink-3">{{ unitsOf(it) > 1 ? `${it.quantity} x ` : '' }}{{ it.receipt_text }}</span>
              <span class="num shrink-0 text-ink">{{ money(it.net_amount) }}</span>
            </li>
          </ul>
          <p v-if="selected.lastDate" class="mt-2 text-xs text-ink-3">Last bought {{ dateFull(selected.lastDate) }}.</p>
        </Card>
      </aside>
    </div>
  </SpendingFrame>
</template>
