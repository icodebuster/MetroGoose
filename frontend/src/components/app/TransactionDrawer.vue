<script setup>
/**
 * One bank transaction in a right-hand drawer: what it is, its category, the rule to remember it by,
 * and the breakdown into items when one payment covered several things (an Amazon order, a Kmart trip).
 * <Overlay v-if="id" side="right" @close="id = null"><TransactionDrawer :id="id" @close="id = null" @changed="reload" /></Overlay>
 * id: the bank transaction id. Emits `changed` after anything is saved, so the page behind can reload.
 */
import { computed, reactive, ref, watch } from 'vue'
import { api } from '@/lib/api'
import { toast, confirm, pdfFile, viewFiles } from '@/lib/ui'
import { loadMeta, meta, reloadMeta } from '@/stores/meta'
import { refreshReviewCount } from '@/stores/review'
import { day, dollars, signed, FLOW_LABEL, FLOW_TONE, NATURE_LABEL } from '@/lib/money'

const props = defineProps({ id: { type: [Number, String], required: true } })
const emit = defineEmits(['close', 'changed'])

const txn = ref(null)
const error = ref('')
const busy = ref('')
const form = reactive({ category_id: null, subcategory: '', nature: 'variable', merchant_name: '', note: '', save_rule: false, rule_keyword: '' })
const items = ref([])
let nextKey = 1

function fill(t) {
  txn.value = t
  Object.assign(form, {
    category_id: t.category_id, subcategory: t.subcategory || '', nature: t.nature, merchant_name: t.merchant || '', note: t.note || '',
    save_rule: false, rule_keyword: t.ai_keyword || '',
  })
  items.value = t.items.map((i) => ({ id: nextKey++, description: i.description, category_id: i.category_id, subcategory: i.subcategory || '', amount: i.amount }))
}
async function load() {
  error.value = ''
  txn.value = null
  try { await loadMeta(); fill(await api.get(`/transactions/${props.id}`)) } catch (e) { error.value = e.message }
}
watch(() => props.id, load, { immediate: true })

const moneyIn = computed(() => (txn.value?.amount || 0) > 0)
const isExpense = computed(() => txn.value?.flow === 'expense')
// money in can only be income, savings in or a transfer; money out an expense, savings sent back or a transfer
const categoryChoices = computed(() => {
  const kinds = moneyIn.value ? ['income', 'savings_in', 'transfer'] : ['expense', 'savings_out', 'transfer']
  return meta.categories.filter((c) => kinds.includes(c.kind)).map((c) => ({ label: c.name, value: c.id, sub: c.description || undefined }))
})
const expenseChoices = computed(() => meta.categories.filter((c) => c.kind === 'expense' && c.key !== 'uncategorised').map((c) => ({ label: c.name, value: c.id })))
const pickedKind = computed(() => meta.categories.find((c) => c.id === form.category_id)?.kind)
const natureItems = [{ key: 'variable', label: 'Variable' }, { key: 'fixed', label: 'Fixed' }, { key: 'one_time', label: 'One-time' }]
const keywordOk = computed(() => {
  const k = form.rule_keyword.trim().toUpperCase()
  return k.length >= 3 && (txn.value?.description || '').toUpperCase().includes(k)
})
const dirty = computed(() => {
  const t = txn.value
  return !!t && (form.category_id !== t.category_id || form.subcategory !== (t.subcategory || '') || form.nature !== t.nature
    || form.merchant_name !== (t.merchant || '') || form.note !== (t.note || '') || form.save_rule)
})

async function save(confirmOnly = false) {
  if (form.save_rule && !keywordOk.value) return toast('The rule text must be at least 3 characters that appear in the description.', 'error')
  busy.value = confirmOnly ? 'confirm' : 'save'
  try {
    const body = confirmOnly ? { confirm: true } : {
      category_id: form.category_id, subcategory: form.subcategory.trim() || null, nature: pickedKind.value === 'expense' ? form.nature : undefined,
      merchant_name: form.merchant_name.trim() || undefined, note: form.note.trim() || null, confirm: true,
      save_rule: form.save_rule, rule_keyword: form.save_rule ? form.rule_keyword.trim() : undefined,
    }
    const remembered = !confirmOnly && form.save_rule
    const t = await api.patch(`/transactions/${props.id}`, body)
    fill(t)
    const extra = t.retagged ? ` ${t.retagged} similar transaction${t.retagged === 1 ? '' : 's'} updated too.` : ''
    toast((confirmOnly ? 'Category confirmed.' : remembered ? 'Saved, and remembered for future statements.' : 'Transaction saved.') + extra)
    if (!confirmOnly) reloadMeta().catch(() => {})
    refreshReviewCount()
    emit('changed')
  } catch (e) { toast(e.message, 'error') } finally { busy.value = '' }
}

/* ---- breakdown into items ---- */
const paid = computed(() => Math.abs(txn.value?.amount || 0))
const itemsTotal = computed(() => Math.round(items.value.reduce((a, r) => a + (Number(r.amount) || 0), 0) * 100) / 100)
const unassigned = computed(() => Math.round((paid.value - itemsTotal.value) * 100) / 100)
const itemColumns = computed(() => [
  { key: 'description', label: 'Item', required: true, placeholder: 'Office chair' },
  { key: 'category_id', label: 'Category', type: 'select', options: expenseChoices.value, width: '170px', required: true },
  { key: 'subcategory', label: 'Label (optional)', placeholder: 'Furniture', width: '150px' },
  { key: 'amount', label: 'Amount', type: 'money', width: '120px', required: true, total: 'sum' },
])
const newItem = () => ({ id: nextKey++, description: '', category_id: txn.value?.category_id && expenseChoices.value.some((o) => o.value === txn.value.category_id) ? txn.value.category_id : null, subcategory: '', amount: items.value.length ? null : null })
const itemsValid = computed(() => items.value.every((r) => r.description?.trim() && r.category_id && Number(r.amount) > 0) && unassigned.value >= 0)
const itemsDirty = computed(() => JSON.stringify(items.value.map((r) => [r.description, r.category_id, r.subcategory || '', Number(r.amount)]))
  !== JSON.stringify((txn.value?.items || []).map((i) => [i.description, i.category_id, i.subcategory || '', i.amount])))
function fillRest() {
  if (unassigned.value <= 0) return
  const last = items.value[items.value.length - 1]
  if (last && !Number(last.amount)) items.value = items.value.map((r) => (r === last ? { ...r, amount: unassigned.value } : r))
  else items.value = [...items.value, { ...newItem(), amount: unassigned.value }]
}
async function saveItems(list = items.value) {
  busy.value = 'items'
  try {
    const t = await api.put(`/transactions/${props.id}/items`, list.map((r) => ({
      description: r.description.trim(), amount: Number(r.amount).toFixed(2), category_id: r.category_id, subcategory: r.subcategory?.trim() || null })))
    fill(t)
    toast(list.length ? `Breakdown saved: ${list.length} item${list.length === 1 ? '' : 's'}.` : 'Breakdown cleared.')
    emit('changed')
  } catch (e) { toast(e.message, 'error') } finally { busy.value = '' }
}
async function clearItems() {
  if (!txn.value.items.length) { items.value = []; return }
  if (await confirm({ title: 'Clear the breakdown?', body: `The whole ${dollars(paid.value)} goes back to ${txn.value.category}.`, confirmLabel: 'Clear breakdown', danger: true })) saveItems([])
}
const reviewNote = computed(() => {
  const t = txn.value
  if (!t || t.review_status !== 'needs_review') return null
  if (t.categorised_by === 'ai') return { title: 'Suggested by AI - please check', text: `${t.ai_reason || ''}${t.ai_confidence != null ? ` Confidence ${Math.round(t.ai_confidence * 100)}%.` : ''}`.trim() }
  return { title: 'Not recognised yet', text: 'No rule matches this description. Pick a category below, and switch on "Remember" so the next statement gets it right.' }
})
</script>
<template>
  <Drawer :title="txn ? (txn.merchant || 'Transaction') : 'Transaction'" :sub="txn ? `${day(txn.date)} - ${txn.account}'s account` : ''" icon="dollar" size="lg" @close="emit('close')">
    <EmptyState v-if="error" icon="alert-triangle" title="This transaction did not load" :text="error">
      <template #actions><Btn icon="refresh" @click="load">Try again</Btn></template>
    </EmptyState>
    <Skeleton v-else-if="!txn" variant="card" label="Loading the transaction" />
    <div v-else class="flex flex-col gap-6">
      <div>
        <div class="flex flex-wrap items-baseline justify-between gap-2">
          <div :class="['num text-2xl font-semibold', moneyIn ? 'text-emerald-700 dark:text-emerald-300' : 'text-ink']">{{ signed(txn.amount) }}</div>
          <div class="flex flex-wrap gap-2">
            <Badge :tone="FLOW_TONE[txn.flow]">{{ FLOW_LABEL[txn.flow] }}</Badge>
            <Badge v-if="txn.review_status === 'needs_review'" tone="amber" dot>Needs review</Badge>
            <Badge v-if="txn.items_count" tone="violet">{{ txn.items_count }} item{{ txn.items_count === 1 ? '' : 's' }}</Badge>
            <Badge v-if="txn.invoice" tone="green" dot>Receipt linked</Badge>
          </div>
        </div>
        <p class="mt-2 break-words font-mono text-[13px] text-ink-2">{{ txn.description }}</p>
      </div>

      <Alert v-if="reviewNote" tone="amber" :title="reviewNote.title">
        {{ reviewNote.text }}
        <template v-if="txn.categorised_by === 'ai'" #actions><Btn size="sm" icon="check" :loading="busy === 'confirm'" @click="save(true)">Confirm as is</Btn></template>
      </Alert>

      <section aria-labelledby="txn-cat">
        <h3 id="txn-cat" class="mb-3 text-sm font-semibold text-ink">Category</h3>
        <FormGrid :cols="2">
          <Field label="Category" req><SelectInput v-model="form.category_id" :options="categoryChoices" placeholder="Pick a category" /></Field>
          <Field label="Label" hint="A finer split inside the category, like Phone - Telstra."><TextInput v-model="form.subcategory" placeholder="Same as the merchant" /></Field>
          <Field label="Merchant" hint="The clean name this shop or person is grouped under."><TextInput v-model="form.merchant_name" placeholder="Merchant name" /></Field>
          <Field v-if="pickedKind === 'expense'" label="Kind of cost" hint="One-time costs stay out of averages and projections.">
            <Segmented v-model="form.nature" :items="natureItems" size="sm" />
          </Field>
          <Field label="Note" span="all"><TextInput v-model="form.note" placeholder="Anything worth remembering about this payment" /></Field>
        </FormGrid>
        <div class="mt-4 rounded-lg border border-line bg-surface-2 p-3">
          <label class="flex items-start gap-3">
            <Switch v-model="form.save_rule" class="mt-0.5" />
            <span><span class="block text-sm font-medium text-ink">Remember this for future statements</span>
              <span class="block text-xs text-ink-3">Saves a rule: any transaction whose description contains the text below gets this merchant and category.</span></span>
          </label>
          <div v-if="form.save_rule" class="mt-3">
            <TextInput v-model="form.rule_keyword" placeholder="Text from the description, like CHEMIST WAREHOUSE" :error="!!form.rule_keyword && !keywordOk" aria-label="Rule text" />
            <p :class="['mt-1 text-xs', form.rule_keyword && !keywordOk ? 'text-red-700 dark:text-red-300' : 'text-ink-3']">
              {{ form.rule_keyword && !keywordOk ? 'This text is not in the description above.' : 'Use the shortest text that identifies the merchant. Never a date or an amount.' }}</p>
          </div>
        </div>
        <div class="mt-4 flex flex-wrap gap-2">
          <Btn variant="primary" icon="check" :loading="busy === 'save'" :disabled="!dirty || !form.category_id" @click="save()">Save category</Btn>
          <Btn v-if="dirty" variant="ghost" @click="fill(txn)">Undo changes</Btn>
        </div>
      </section>

      <section v-if="isExpense && !txn.invoice" aria-labelledby="txn-items">
        <h3 id="txn-items" class="text-sm font-semibold text-ink">What was bought</h3>
        <p class="mb-3 mt-1 text-sm text-ink-3">When one payment covered several things, list them here with a category each. Totals by category then follow the items.
          Anything you leave out stays in {{ txn.category }}.</p>
        <LineItemGrid v-model="items" :columns="itemColumns" :new-row="newItem" add-label="Add item" total-label="Items total" empty-text="No items yet. The whole payment counts as one." min-width="520px" label="Items in this payment" :confirm-remove="false" />
        <div class="mt-3 flex flex-wrap items-center justify-between gap-3">
          <p class="text-sm" :class="unassigned < 0 ? 'font-semibold text-red-700 dark:text-red-300' : 'text-ink-2'">
            <template v-if="unassigned < 0">The items add up to {{ dollars(-unassigned) }} more than the {{ dollars(paid) }} paid.</template>
            <template v-else-if="!items.length">Paid {{ dollars(paid) }}.</template>
            <template v-else-if="unassigned === 0">All {{ dollars(paid) }} is assigned.</template>
            <template v-else>{{ dollars(unassigned) }} of {{ dollars(paid) }} is not assigned and stays in {{ txn.category }}.</template>
          </p>
          <div class="flex flex-wrap gap-2">
            <Btn v-if="items.length && unassigned > 0" size="sm" icon="plus" @click="fillRest">Put the rest on a line</Btn>
            <Btn v-if="items.length || txn.items.length" size="sm" variant="ghost" @click="clearItems">Clear</Btn>
            <Btn size="sm" variant="primary" icon="check" :loading="busy === 'items'" :disabled="!itemsDirty || !itemsValid" @click="saveItems()">Save breakdown</Btn>
          </div>
        </div>
      </section>

      <section v-if="txn.invoice" aria-labelledby="txn-receipt">
        <div class="mb-3 flex items-center justify-between gap-3">
          <h3 id="txn-receipt" class="text-sm font-semibold text-ink">Receipt for this payment</h3>
          <div class="flex items-center gap-2">
            <Btn v-if="txn.invoice.document_id" size="sm" icon="eye" @click="viewFiles([pdfFile(txn.invoice.document_id, txn.invoice.file_name, `Receipt, ${dollars(txn.invoice.amount_paid)}`)])">View PDF</Btn>
            <Btn size="sm" icon-right="arrow-right" :to="`/spending/invoices/${txn.invoice.id}`">Open receipt</Btn>
          </div>
        </div>
        <ul class="divide-y divide-line rounded-lg border border-line">
          <li v-for="i in txn.invoice.items" :key="i.line_no" class="flex items-baseline justify-between gap-3 px-3 py-2 text-sm">
            <span class="min-w-0"><span class="text-ink">{{ i.name }}</span><span v-if="i.quantity > 1" class="text-ink-3"> x {{ i.quantity }}</span>
              <span class="block truncate text-xs text-ink-3">{{ i.category }}</span></span>
            <span class="num shrink-0 text-ink-2">{{ dollars(i.net_amount) }}</span>
          </li>
        </ul>
        <p class="mt-2 text-xs text-ink-3">{{ txn.invoice.item_count }} items, {{ dollars(txn.invoice.total_amount) }} on the receipt. The bank row carries the money; the receipt carries the detail.</p>
      </section>

      <section aria-labelledby="txn-meta">
        <h3 id="txn-meta" class="mb-2 text-sm font-semibold text-ink">Details</h3>
        <KeyValueList>
          <KeyValue label="Posted">{{ day(txn.date) }}</KeyValue>
          <KeyValue v-if="txn.value_date" label="Card used">{{ day(txn.value_date) }}</KeyValue>
          <KeyValue label="Balance after">{{ dollars(txn.balance) }}</KeyValue>
          <KeyValue label="Kind of cost">{{ NATURE_LABEL[txn.nature] || txn.nature }} - {{ txn.frequency }}</KeyValue>
          <KeyValue label="Categorised by">{{ { rule: 'A rule', ai: 'AI suggestion', user: 'You', none: 'Nobody yet' }[txn.categorised_by] || txn.categorised_by }}</KeyValue>
          <KeyValue v-if="txn.document_id" label="Statement"><TextLink @click="viewFiles([pdfFile(txn.document_id, txn.document_name, 'The statement this row came from')])">View the PDF</TextLink></KeyValue>
        </KeyValueList>
      </section>
    </div>
  </Drawer>
</template>
