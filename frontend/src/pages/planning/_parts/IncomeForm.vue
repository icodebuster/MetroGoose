<script setup>
/**
 * Add or edit one regular income source (pay). Projections count paydays from it.
 * <IncomeForm :income="row | null" :members="[{ id, display_name }]" @close @saved />
 */
import { computed, reactive, ref } from 'vue'
import { api } from '@/lib/api'
import { toast } from '@/lib/ui'

const props = defineProps({ income: Object, members: { type: Array, default: () => [] } })
const emit = defineEmits(['close', 'saved'])
const i = props.income
const f = reactive({ name: i?.name || '', member_id: i?.member_id ?? props.members[0]?.id ?? null, amount: i?.amount ?? null, cadence: i?.cadence || 'weekly',
  weekday: i?.weekday ?? 0, is_active: i?.is_active ?? true })
const CADENCES = [{ key: 'weekly', label: 'Weekly' }, { key: 'fortnightly', label: 'Fortnightly' }, { key: 'monthly', label: 'Monthly' }]
const DAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'].map((label, value) => ({ label, value }))
const memberOptions = computed(() => props.members.map((m) => ({ label: m.display_name, value: m.id })))
const errors = reactive({})
const busy = ref(false)
const failure = ref('')

async function save() {
  for (const k of Object.keys(errors)) delete errors[k]
  if (!f.name.trim()) errors.name = 'Give the income a name.'
  if (!(f.amount > 0)) errors.amount = 'Enter the amount of each pay.'
  if (Object.keys(errors).length) return
  busy.value = true
  failure.value = ''
  const body = { name: f.name.trim(), member_id: f.member_id || null, amount: Number(f.amount).toFixed(2), cadence: f.cadence,
    weekday: f.cadence === 'weekly' ? f.weekday : null, is_active: f.is_active }
  try {
    if (i?.id) await api.put(`/planning/income-sources/${i.id}`, body)
    else await api.post('/planning/income-sources', body)
    toast(i?.id ? 'Income saved' : 'Income added')
    emit('saved')
  } catch (e) { failure.value = e.message } finally { busy.value = false }
}
</script>
<template>
  <Overlay @close="emit('close')">
    <Modal :title="i?.id ? 'Edit income' : 'Add regular income'" sub="Regular pay drives the income side of the run-rate and the projection." icon="trending" @close="emit('close')">
      <Alert v-if="failure" tone="red" title="Could not save" class="mb-4">{{ failure }}</Alert>
      <FormGrid :cols="2">
        <Field label="Name" req :err="errors.name" span="all"><TextInput v-model="f.name" placeholder="e.g. Salary - Acme Pty Ltd" :error="!!errors.name" /></Field>
        <Field label="Paid to"><SelectInput v-model="f.member_id" :options="memberOptions" placeholder="Select a person..." /></Field>
        <Field label="Amount of each pay" req :err="errors.amount"><MoneyInput v-model="f.amount" :min="0" aria-label="Amount of each pay" :error="!!errors.amount" /></Field>
        <Field label="How often" span="all"><Segmented v-model="f.cadence" :items="CADENCES" size="sm" /></Field>
        <Field v-if="f.cadence === 'weekly'" label="Payday"><SelectMenu v-model="f.weekday" :options="DAYS" size="md" aria-label="Payday" /></Field>
        <Field span="all">
          <label class="flex items-center gap-3 text-[13.5px] text-ink-2"><Switch v-model="f.is_active" />Active: counted in the run-rate and projections</label>
        </Field>
      </FormGrid>
      <template #footer>
        <Btn @click="emit('close')">Cancel</Btn>
        <Btn variant="primary" :loading="busy" @click="save">{{ i?.id ? 'Save changes' : 'Add income' }}</Btn>
      </template>
    </Modal>
  </Overlay>
</template>
