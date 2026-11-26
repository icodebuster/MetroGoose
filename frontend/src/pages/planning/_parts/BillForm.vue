<script setup>
/**
 * Add or edit one scheduled bill in a modal. The fields follow what the API insists on for each cadence:
 *   monthly      -> the usual day of the month; amount optional (empty = average of the real bills)
 *   quarterly    -> the next due date and an amount
 *   every N days -> the number of days, a known payment date and an amount
 * <BillForm :bill="row | null" :members="[{ id, display_name }]" :merchants="['Telstra', ...]" @close @saved />
 */
import { computed, reactive, ref } from 'vue'
import { api } from '@/lib/api'
import { toast } from '@/lib/ui'

const props = defineProps({ bill: Object, members: { type: Array, default: () => [] }, merchants: { type: Array, default: () => [] } })
const emit = defineEmits(['close', 'saved'])

const b = props.bill
const f = reactive({
  name: b?.name || '', kind: b?.kind || 'bill', merchant_name: b?.merchant || '', member_id: b?.member_id ?? props.members[0]?.id ?? null,
  cadence: b?.cadence || 'monthly', amount: b?.amount ?? null, every_days: b?.every_days ?? 14, anchor_date: b?.anchor_date || '',
  day_of_month: b?.day_of_month ?? 1, note: b?.note || '', is_active: b?.is_active ?? true,
})
const CADENCES = [{ key: 'monthly', label: 'Monthly' }, { key: 'quarterly', label: 'Quarterly' }, { key: 'every_n_days', label: 'Every N days' }]
const KINDS = [{ key: 'bill', label: 'Bill' }, { key: 'rent', label: 'Rent' }]
const memberOptions = computed(() => props.members.map((m) => ({ label: m.display_name, value: m.id })))
const errors = reactive({})
const busy = ref(false)
const failure = ref('')

function validate() {
  for (const k of Object.keys(errors)) delete errors[k]
  if (!f.name.trim()) errors.name = 'Give the bill a name.'
  if (f.cadence === 'monthly' && !(f.day_of_month >= 1 && f.day_of_month <= 31)) errors.day_of_month = 'Enter the day of the month, 1 to 31.'
  if (f.cadence !== 'monthly' && f.amount == null) errors.amount = 'Enter the amount.'
  if (f.cadence !== 'monthly' && !f.anchor_date) errors.anchor_date = f.cadence === 'quarterly' ? 'Pick the next due date.' : 'Pick a date it was, or will be, paid.'
  if (f.cadence === 'every_n_days' && !(f.every_days >= 1 && f.every_days <= 366)) errors.every_days = 'Enter 1 to 366 days.'
  return !Object.keys(errors).length
}

async function save() {
  if (!validate()) return
  busy.value = true
  failure.value = ''
  const body = {
    name: f.name.trim(), kind: f.kind, merchant_name: f.merchant_name?.trim() || null, member_id: f.member_id || null, cadence: f.cadence,
    amount: f.amount == null ? null : Number(f.amount).toFixed(2),
    every_days: f.cadence === 'every_n_days' ? f.every_days : null,
    anchor_date: f.cadence === 'monthly' ? null : f.anchor_date || null,
    day_of_month: f.cadence === 'monthly' ? f.day_of_month : null,
    note: f.note.trim() || null, is_active: f.is_active,
  }
  try {
    if (b?.id) await api.put(`/planning/bills/${b.id}`, body)
    else await api.post('/planning/bills', body)
    toast(b?.id ? 'Bill saved' : 'Bill added')
    emit('saved')
  } catch (e) { failure.value = e.message } finally { busy.value = false }
}
</script>
<template>
  <Overlay @close="emit('close')">
    <Modal :title="b?.id ? 'Edit bill' : 'Add a bill'" sub="Scheduled bills feed the run-rate, the upcoming list and the projection." icon="calendar-check" size="lg" @close="emit('close')">
      <Alert v-if="failure" tone="red" title="Could not save" class="mb-4">{{ failure }}</Alert>
      <FormGrid :cols="2">
        <Field label="Name" req :err="errors.name" span="all"><TextInput v-model="f.name" placeholder="e.g. Internet - Telstra" :error="!!errors.name" /></Field>
        <Field label="Type"><Segmented v-model="f.kind" :items="KINDS" size="sm" /></Field>
        <Field label="Paid by"><SelectInput v-model="f.member_id" :options="memberOptions" placeholder="Select a person..." /></Field>
        <Field label="Merchant on the statement" opt span="all" hint="The cleaned-up payee name. It is how a missed payment is spotted and how an averaged amount is worked out.">
          <Combobox v-model="f.merchant_name" :options="merchants" placeholder="Search merchants..." creatable clearable @create="(text) => text" />
        </Field>
        <Field label="How often" span="all"><Segmented v-model="f.cadence" :items="CADENCES" size="sm" /></Field>
        <Field v-if="f.cadence === 'monthly'" label="Day of the month" req :err="errors.day_of_month" hint="Days after the 28th are treated as the 28th.">
          <NumberInput v-model="f.day_of_month" :min="1" :max="31" aria-label="Day of the month" :error="!!errors.day_of_month" />
        </Field>
        <Field v-if="f.cadence === 'every_n_days'" label="Days between payments" req :err="errors.every_days">
          <NumberInput v-model="f.every_days" :min="1" :max="366" suffix="days" aria-label="Days between payments" :error="!!errors.every_days" />
        </Field>
        <Field v-if="f.cadence !== 'monthly'" :label="f.cadence === 'quarterly' ? 'Next due date' : 'A known payment date'" req :err="errors.anchor_date">
          <DateInput v-model="f.anchor_date" :error="!!errors.anchor_date" :quick-picks="false" />
        </Field>
        <Field label="Amount" :req="f.cadence !== 'monthly'" :opt="f.cadence === 'monthly'" :err="errors.amount"
          :hint="f.cadence === 'monthly' ? 'Leave empty to use the average of what the merchant really charged.' : undefined">
          <MoneyInput v-model="f.amount" :min="0" aria-label="Amount" :error="!!errors.amount" />
        </Field>
        <Field label="Note" opt span="all"><TextInput v-model="f.note" placeholder="e.g. $35 monthly on the 11th" /></Field>
        <Field span="all">
          <label class="flex items-center gap-3 text-[13.5px] text-ink-2"><Switch v-model="f.is_active" />Active: counted in the run-rate and projections</label>
        </Field>
      </FormGrid>
      <template #footer>
        <Btn @click="emit('close')">Cancel</Btn>
        <Btn variant="primary" :loading="busy" @click="save">{{ b?.id ? 'Save changes' : 'Add bill' }}</Btn>
      </template>
    </Modal>
  </Overlay>
</template>
