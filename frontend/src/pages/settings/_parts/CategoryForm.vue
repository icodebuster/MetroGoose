<script setup>
/**
 * Add or edit one category in a modal.
 * Built-in categories keep their side (income / expense / savings / transfer) and cannot be deleted; everything else,
 * the name included, can change. New categories are income or expense.
 * <CategoryForm :category="row | null" @close @saved />
 */
import { computed, reactive, ref } from 'vue'
import { api } from '@/lib/api'
import { toast } from '@/lib/ui'

const props = defineProps({ category: Object })
const emit = defineEmits(['close', 'saved'])
const c = props.category
const f = reactive({ name: c?.name || '', kind: c?.kind || 'expense', default_nature: ['fixed', 'variable', 'one_time'].includes(c?.default_nature) ? c.default_nature : 'variable',
  tone: c?.tone || 'gray', description: c?.description || '' })
const KINDS = [{ key: 'expense', label: 'Expense' }, { key: 'income', label: 'Income' }]
const NATURES = [{ key: 'variable', label: 'Variable' }, { key: 'fixed', label: 'Fixed' }, { key: 'one_time', label: 'One-time' }]
// the API's tone names; "brand" is the app's own teal
const TONES = [['brand', 'Teal', 'teal'], ['violet', 'Violet', 'violet'], ['amber', 'Amber', 'amber'], ['blue', 'Blue', 'blue'], ['orange', 'Orange', 'orange'],
  ['green', 'Green', 'green'], ['red', 'Red', 'red'], ['gray', 'Gray', 'gray']].map(([value, label, badge]) => ({ value, label, badge }))
const KIND_LABEL = { income: 'Income', expense: 'Expense', savings_in: 'Savings in', savings_out: 'Savings out', transfer: 'Internal transfer' }
const isExpense = computed(() => f.kind === 'expense')
const error = ref('')
const failure = ref('')
const busy = ref(false)

async function save() {
  error.value = f.name.trim() ? '' : 'Give the category a name.'
  if (error.value) return
  busy.value = true
  failure.value = ''
  // the API only accepts fixed, variable or one_time here, and ignores it for anything that is not an expense
  const body = { name: f.name.trim(), kind: f.kind, default_nature: isExpense.value ? f.default_nature : 'variable', tone: f.tone || null, description: f.description.trim() || null }
  try {
    if (c?.id) await api.put(`/settings/categories/${c.id}`, body)
    else await api.post('/settings/categories', body)
    toast(c?.id ? 'Category saved' : 'Category added')
    emit('saved')
  } catch (e) { failure.value = e.message } finally { busy.value = false }
}
</script>
<template>
  <Overlay @close="emit('close')">
    <Modal :title="c?.id ? `Edit ${c.name}` : 'Add a category'" :sub="c?.is_system ? 'A built-in category. It can be renamed to suit the household, but not deleted.' : 'Categories group transactions and the items inside them.'" icon="tag" @close="emit('close')">
      <Alert v-if="failure" tone="red" title="Could not save" class="mb-4">{{ failure }}</Alert>
      <FormGrid :cols="2">
        <Field label="Name" req :err="error" span="all">
          <TextInput v-model="f.name" placeholder="e.g. Pets" :error="!!error" />
        </Field>
        <Field label="Side of the ledger" :hint="c?.id ? 'This cannot change once the category exists.' : undefined">
          <Segmented v-if="!c?.id" v-model="f.kind" :items="KINDS" size="sm" />
          <div v-else><Badge :tone="f.kind === 'expense' ? 'gray' : 'green'">{{ KIND_LABEL[f.kind] }}</Badge></div>
        </Field>
        <Field label="Colour" hint="Used for this category in charts and badges.">
          <div class="flex items-center gap-2">
            <SelectMenu v-model="f.tone" :options="TONES" size="md" aria-label="Colour" class="min-w-[130px]" />
            <Badge :tone="TONES.find((t) => t.value === f.tone)?.badge || 'gray'" dot>{{ f.name || 'Preview' }}</Badge>
          </div>
        </Field>
        <Field v-if="isExpense" label="Usual nature" span="all" hint="Fixed costs are regular bills, one-time costs stay out of averages, everything else is variable. A transaction can still be set differently.">
          <Segmented v-model="f.default_nature" :items="NATURES" size="sm" />
        </Field>
        <Field label="Description" opt span="all" hint="Also given to the AI categoriser, so say what belongs here.">
          <TextInput v-model="f.description" placeholder="e.g. Vet, food and insurance for the dog" />
        </Field>
      </FormGrid>
      <template #footer>
        <Btn @click="emit('close')">Cancel</Btn>
        <Btn variant="primary" :loading="busy" @click="save">{{ c?.id ? 'Save changes' : 'Add category' }}</Btn>
      </template>
    </Modal>
  </Overlay>
</template>
