<script setup>
/**
 * Add or edit one tagging rule in a modal: when a bank description contains the keyword, tag the row this way.
 * <RuleForm :rule="row | null" :merchants="['Coles', ...]" @close @saved />
 */
import { computed, reactive, ref } from 'vue'
import { api } from '@/lib/api'
import { toast } from '@/lib/ui'
import { categoryById, categoryOptions, meta } from '@/stores/meta'
import { NATURE_LABEL } from '@/lib/money'

const props = defineProps({ rule: Object, merchants: { type: Array, default: () => [] } })
const emit = defineEmits(['close', 'saved'])
const r = props.rule
const f = reactive({
  keyword: r?.keyword || '', keyword2: r?.keyword2 || '', direction: r?.direction || 'debit', date_to: r?.date_to || '', merchant_name: r?.merchant || '',
  category_id: r?.category_id ?? null, subcategory: r?.subcategory || '', nature: r?.nature || 'variable', frequency: r?.frequency || 'Ad hoc', is_active: r?.is_active ?? true,
})
const DIRECTIONS = [{ key: 'debit', label: 'Money out' }, { key: 'credit', label: 'Money in' }, { key: 'any', label: 'Either' }]
const natureOptions = computed(() => (meta.natures.length ? meta.natures : ['fixed', 'variable', 'one_time']).map((n) => ({ value: n, label: NATURE_LABEL[n] || n })))
const frequencyOptions = computed(() => (meta.frequencies.length ? meta.frequencies : ['Weekly', 'Monthly', 'Ad hoc', 'One-off']))
const errors = reactive({})
const failure = ref('')
const busy = ref(false)

// picking a category sets the nature that category usually has, unless this rule already had one
function onCategory(id) {
  f.category_id = id
  const c = categoryById(id)
  if (c && !r?.id) f.nature = c.default_nature
}

async function save() {
  for (const k of Object.keys(errors)) delete errors[k]
  if (f.keyword.trim().length < 3) errors.keyword = 'Enter at least 3 characters from the bank description.'
  if (!String(f.merchant_name || '').trim()) errors.merchant_name = 'Name the merchant these rows belong to.'
  if (!f.category_id) errors.category_id = 'Pick a category.'
  if (Object.keys(errors).length) return
  busy.value = true
  failure.value = ''
  const body = { keyword: f.keyword.trim(), keyword2: f.keyword2.trim() || null, direction: f.direction, date_to: f.date_to || null, merchant_name: String(f.merchant_name).trim(),
    category_id: f.category_id, subcategory: f.subcategory.trim() || null, nature: f.nature, frequency: f.frequency, is_active: f.is_active }
  try {
    if (r?.id) await api.put(`/settings/rules/${r.id}`, body)
    else await api.post('/settings/rules', body)
    toast(r?.id ? 'Rule saved' : 'Rule added. It is tried first')
    emit('saved')
  } catch (e) { failure.value = e.message } finally { busy.value = false }
}
</script>
<template>
  <Overlay @close="emit('close')">
    <Modal :title="r?.id ? 'Edit rule' : 'Add a rule'" sub="Matching ignores upper and lower case. A new rule is tried before the existing ones." icon="filter" size="lg" @close="emit('close')">
      <Alert v-if="failure" tone="red" title="Could not save" class="mb-4">{{ failure }}</Alert>
      <FormGrid :cols="2">
        <Field label="Description contains" req :err="errors.keyword" hint="A stable piece of the bank description, such as CHEMIST WAREHOUSE.">
          <TextInput v-model="f.keyword" placeholder="e.g. CHEMIST WAREHOUSE" :error="!!errors.keyword" />
        </Field>
        <Field label="And also contains" opt hint="Narrows the rule, such as BOND for a one-off payment to the same payee.">
          <TextInput v-model="f.keyword2" placeholder="e.g. BOND" />
        </Field>
        <Field label="Applies to"><Segmented v-model="f.direction" :items="DIRECTIONS" size="sm" /></Field>
        <Field label="Only up to" opt hint="Leave empty for a rule with no end date.">
          <DateInput v-model="f.date_to" :quick-picks="false" placeholder="No end date" />
        </Field>
        <Field label="Merchant" req :err="errors.merchant_name" hint="The clean name shown instead of the bank description.">
          <Combobox v-model="f.merchant_name" :options="merchants" placeholder="Search or create a merchant..." creatable clearable :error="!!errors.merchant_name" @create="(text) => text" />
        </Field>
        <Field label="Category" req :err="errors.category_id">
          <SelectInput :model-value="f.category_id" :options="categoryOptions()" placeholder="Select a category..." :error="!!errors.category_id" @update:model-value="onCategory" />
        </Field>
        <Field label="Subcategory" opt hint="Leave empty to use the merchant name."><TextInput v-model="f.subcategory" placeholder="e.g. Phone - Telstra" /></Field>
        <Field label="Nature"><SelectMenu v-model="f.nature" :options="natureOptions" size="md" aria-label="Nature" /></Field>
        <Field label="Frequency"><SelectMenu v-model="f.frequency" :options="frequencyOptions" size="md" aria-label="Frequency" /></Field>
        <Field label="Status">
          <label class="flex h-10 items-center gap-3 text-[13.5px] text-ink-2"><Switch v-model="f.is_active" />{{ f.is_active ? 'Active' : 'Paused: skipped when tagging' }}</label>
        </Field>
      </FormGrid>
      <template #footer>
        <Btn @click="emit('close')">Cancel</Btn>
        <Btn variant="primary" :loading="busy" @click="save">{{ r?.id ? 'Save changes' : 'Add rule' }}</Btn>
      </template>
    </Modal>
  </Overlay>
</template>
