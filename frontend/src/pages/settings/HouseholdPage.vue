<script setup>
/**
 * Household settings: the averaging and projection settings, who is in the household, their bank accounts,
 * who can sign in, your own password, and whether the AI categoriser is on.
 */
import { computed, reactive, ref, watch } from 'vue'
import { api } from '@/lib/api'
import { toast } from '@/lib/ui'
import { useLoad } from '@/composables/useLoad'
import { auth } from '@/stores/auth'
import { meta, reloadMeta } from '@/stores/meta'
import DataFrame from '@/components/app/DataFrame.vue'
import { day, dollars } from '@/lib/money'
import UserForm from './_parts/UserForm.vue'

const load = useLoad(() => api.get('/settings/household'))
const d = computed(() => load.data.value)
const memberOptions = computed(() => (d.value?.members || []).map((m) => ({ label: m.display_name, value: m.id })))
const memberName = (id) => d.value?.members.find((m) => m.id === id)?.display_name || '-'
async function refresh() { await Promise.all([load.reload(), reloadMeta().catch(() => {})]) }

/* ---- general ---- */
const general = reactive({ average_from: '', projection_months: 3, receipt_member: '', location: '' })
watch(d, (v) => { if (v) Object.assign(general, { average_from: v.general.average_from || '', projection_months: Number(v.general.projection_months) || 3, receipt_member: v.general.receipt_member || '', location: v.general.location || '' }) }, { immediate: true })
const generalDirty = computed(() => !!d.value && (general.average_from !== (d.value.general.average_from || '') || general.projection_months !== (Number(d.value.general.projection_months) || 3)
  || general.receipt_member !== (d.value.general.receipt_member || '') || general.location.trim() !== (d.value.general.location || '')))
const savingGeneral = ref(false)
async function saveGeneral() {
  if (!general.average_from) { toast('Pick the date averages start from', 'error'); return }
  savingGeneral.value = true
  try {
    await api.put('/settings/general', { average_from: general.average_from, projection_months: general.projection_months, receipt_member: general.receipt_member || null,
      location: general.location.trim() })
    toast('Settings saved')
    await refresh()
  } catch (e) { toast(e.message, 'error') } finally { savingGeneral.value = false }
}

/* ---- members ---- */
const memberForm = reactive({ open: false, display_name: '', full_name: '', error: '', busy: false })
async function addMember() {
  memberForm.error = memberForm.display_name.trim() ? '' : 'Enter a name.'
  if (memberForm.error) return
  memberForm.busy = true
  try {
    await api.post('/settings/members', { display_name: memberForm.display_name.trim(), full_name: memberForm.full_name.trim() || null })
    toast(`${memberForm.display_name.trim()} added to the household`)
    Object.assign(memberForm, { open: false, display_name: '', full_name: '' })
    await refresh()
  } catch (e) { memberForm.error = e.message } finally { memberForm.busy = false }
}

/* ---- accounts ---- */
const accountForm = reactive({ open: false, member_id: null, number_last4: '', bank: 'CommBank', account_type: '', errors: {}, failure: '', busy: false })
function openAccount() { Object.assign(accountForm, { open: true, member_id: d.value?.members[0]?.id ?? null, number_last4: '', bank: 'CommBank', account_type: '', errors: {}, failure: '' }) }
async function addAccount() {
  const errors = {}
  if (!accountForm.member_id) errors.member_id = 'Pick whose account it is.'
  if (!/^\d{4}$/.test(String(accountForm.number_last4))) errors.number_last4 = 'Enter the last 4 digits of the account number.'
  accountForm.errors = errors
  if (Object.keys(errors).length) return
  accountForm.busy = true
  accountForm.failure = ''
  try {
    await api.post('/settings/accounts', { member_id: accountForm.member_id, number_last4: String(accountForm.number_last4), bank: accountForm.bank.trim() || 'CommBank', account_type: accountForm.account_type.trim() || null })
    toast('Account added. Its statements can now be imported')
    accountForm.open = false
    await refresh()
  } catch (e) { accountForm.failure = e.message } finally { accountForm.busy = false }
}

/* ---- sign-ins ---- */
const userForm = ref(null)
function userSaved() { userForm.value = null; refresh() }

/* ---- my password ---- */
const pw = reactive({ current: '', next: '', again: '', errors: {}, failure: '', busy: false })
async function changePassword() {
  const errors = {}
  if (!pw.current) errors.current = 'Enter your current password.'
  if (pw.next.length < 10) errors.next = 'Use at least 10 characters.'
  else if (pw.next !== pw.again) errors.again = 'The two new passwords do not match.'
  pw.errors = errors
  if (Object.keys(errors).length) return
  pw.busy = true
  pw.failure = ''
  try {
    await api.post('/auth/password', { current_password: pw.current, new_password: pw.next })
    toast('Password changed')
    Object.assign(pw, { current: '', next: '', again: '' })
  } catch (e) { pw.failure = e.message } finally { pw.busy = false }
}

const accountCols = [
  { key: 'member', label: 'Account', class: 'min-w-[160px]' },
  { key: 'number', label: 'Number', class: 'max-sm:hidden' },
  { key: 'cover', label: 'Statements cover', class: 'max-md:hidden' },
  { key: 'balance', label: 'Balance', align: 'right' },
]
const userCols = [
  { key: 'display_name', label: 'Sign-in', class: 'min-w-[180px]' },
  { key: 'member', label: 'Member', class: 'max-sm:hidden' },
  { key: 'last', label: 'Last signed in', class: 'max-md:hidden' },
  { key: 'actions', label: '', align: 'right', width: '56px' },
]
const lastSeen = (iso) => (iso ? `${day(iso)}, ${new Date(iso).toLocaleTimeString('en-AU', { hour: 'numeric', minute: '2-digit' })}` : 'Never')
</script>
<template>
  <DataFrame title="Household" sub="People, bank accounts, sign-ins and the settings the figures depend on." :crumbs="['Settings', 'Household']" :load="load" period="none">
    <template v-if="d">
      <div class="grid items-start gap-4 xl:grid-cols-2">
        <Card title="General" sub="Used by the run-rate, the projections, the receipt import and the AI." icon="sliders">
          <FormGrid :cols="2">
            <Field label="Averages start from" hint="Spending before this day is left out of weekly averages. Use the day everyday life settled.">
              <DateInput v-model="general.average_from" :clearable="false" :quick-picks="false" />
            </Field>
            <Field label="Months to project" hint="How far ahead the balance projection runs.">
              <NumberInput v-model="general.projection_months" :min="1" :max="12" suffix="months" aria-label="Months to project" />
            </Field>
            <Field label="Receipts belong to" span="all" hint="Whose card pays for the supermarket receipts. Unlinked receipts wait for this person's statement.">
              <SelectInput v-model="general.receipt_member" :options="d.members.map((m) => m.display_name)" placeholder="Select a person..." />
            </Field>
            <Field label="Where the household lives" opt span="all" hint="Town or region. Given to the AI so it recognises local shops. Leave empty to send nothing.">
              <TextInput v-model="general.location" placeholder="e.g. Newcastle, New South Wales" />
            </Field>
          </FormGrid>
          <template #footer>
            <span v-if="generalDirty" class="mr-auto text-[13px] text-ink-3">Unsaved changes</span>
            <Btn variant="primary" :disabled="!generalDirty" :loading="savingGeneral" @click="saveGeneral">Save settings</Btn>
          </template>
        </Card>

        <Card title="AI categoriser" sub="Suggests a category for merchants and products no rule covers." icon="sparkles">
          <template #actions><Badge :tone="meta.ai?.enabled ? 'green' : 'gray'" dot>{{ meta.ai?.enabled ? 'On' : 'Off' }}</Badge></template>
          <template v-if="meta.ai?.enabled">
            <KeyValueList><KeyValue label="Model"><span class="font-mono text-[12.5px]">{{ meta.ai.model }}</span></KeyValue></KeyValueList>
            <p class="mt-3 text-[13px] text-ink-3">Only the bank description, or the printed product name, is sent. Amounts, balances and account numbers never are. Every suggestion waits in Review until someone confirms it.</p>
          </template>
          <template v-else>
            <p class="text-[13.5px] text-ink-2">New merchants stay Uncategorised until someone sets them in Review.</p>
            <ol class="mt-3 list-decimal space-y-1 pl-5 text-[13px] text-ink-3">
              <li>Open the <span class="font-mono text-[12.5px] text-ink-2">.env</span> file in the project folder.</li>
              <li>Set <span class="font-mono text-[12.5px] text-ink-2">ANTHROPIC_API_KEY</span> to your Anthropic key.</li>
              <li>Restart the API, then reload this page.</li>
            </ol>
          </template>
        </Card>

        <Card title="Household members" :sub="`${d.members.length} ${d.members.length === 1 ? 'person' : 'people'}`" icon="users" flush>
          <template #actions><Btn size="sm" icon="plus" @click="memberForm.open = true">Add member</Btn></template>
          <ItemList>
            <ListItem v-for="m in d.members" :key="m.id" :title="m.display_name" :sub="m.full_name || 'No full name'" :avatar="m.display_name">
              <template #right><span class="text-xs text-ink-3">{{ d.accounts.filter((a) => a.member_id === m.id).length }} account{{ d.accounts.filter((a) => a.member_id === m.id).length === 1 ? '' : 's' }}</span></template>
            </ListItem>
          </ItemList>
        </Card>

        <Card title="Bank accounts" sub="A statement is matched to its account by the last 4 digits." icon="building" flush>
          <template #actions><Btn size="sm" icon="plus" @click="openAccount">Add account</Btn></template>
          <DataTable :columns="accountCols" :rows="d.accounts" bare>
            <template #cell-member="{ row }">
              <span class="font-medium text-ink">{{ row.member }}</span><Badge v-if="row.behind" tone="amber" class="ml-2">Behind</Badge>
              <span class="mt-0.5 block text-xs text-ink-3">{{ row.bank }}{{ row.account_type ? `, ${row.account_type}` : '' }}<span class="sm:hidden"> · ..{{ row.number_last4 }}</span></span>
            </template>
            <template #cell-number="{ row }"><span class="num">..{{ row.number_last4 }}</span></template>
            <template #cell-cover="{ row }">{{ row.covered_to ? `${day(row.covered_from)} to ${day(row.covered_to)}` : 'No statements yet' }}</template>
            <template #cell-balance="{ row }"><span class="font-semibold text-ink">{{ dollars(row.balance) }}</span></template>
            <template #empty><EmptyState icon="building" title="No accounts yet" text="Add an account, then import its statements." small /></template>
          </DataTable>
          <template #footer><TextLink to="/accounts">Open the accounts page</TextLink></template>
        </Card>

        <Card title="Sign-ins" sub="Who can open MetroGoose." icon="key" flush>
          <template #actions><Btn size="sm" icon="plus" @click="userForm = { user: null }">Add sign-in</Btn></template>
          <DataTable :columns="userCols" :rows="d.users" bare>
            <template #cell-display_name="{ row }">
              <span class="font-medium text-ink">{{ row.display_name }}</span>
              <Badge v-if="row.id === auth.user?.id" tone="teal" class="ml-2">You</Badge>
              <Badge v-if="!row.is_active" tone="gray" class="ml-2">Turned off</Badge>
              <span class="mt-0.5 block break-all text-xs text-ink-3">{{ row.email }}</span>
            </template>
            <template #cell-member="{ row }">{{ row.member_id ? memberName(row.member_id) : 'Not linked' }}</template>
            <template #cell-last="{ row }">{{ lastSeen(row.last_login_at) }}</template>
            <template #cell-actions="{ row }"><RowActions always :actions="[{ icon: 'edit', title: `Edit ${row.display_name}'s sign-in`, click: () => (userForm = { user: row }) }]" /></template>
          </DataTable>
        </Card>

        <Card title="Change my password" :sub="auth.user ? `Signed in as ${auth.user.email}` : undefined" icon="lock">
          <Alert v-if="pw.failure" tone="red" title="Password not changed" class="mb-4">{{ pw.failure }}</Alert>
          <FormGrid :cols="2">
            <Field label="Current password" req :err="pw.errors.current" span="all">
              <PasswordInput v-model="pw.current" autocomplete="current-password" :error="!!pw.errors.current" aria-label="Current password" />
            </Field>
            <Field label="New password" req :err="pw.errors.next" hint="At least 10 characters.">
              <PasswordInput v-model="pw.next" autocomplete="new-password" :min-length="10" strength :error="!!pw.errors.next" aria-label="New password" />
            </Field>
            <Field label="New password again" req :err="pw.errors.again">
              <PasswordInput v-model="pw.again" autocomplete="new-password" :error="!!pw.errors.again" aria-label="New password again" />
            </Field>
          </FormGrid>
          <template #footer><Btn variant="primary" :loading="pw.busy" @click="changePassword">Change password</Btn></template>
        </Card>
      </div>
    </template>

    <Overlay v-if="memberForm.open" @close="memberForm.open = false">
      <Modal title="Add a household member" sub="A member can own bank accounts and be linked to a sign-in." icon="user-plus" size="sm" @close="memberForm.open = false">
        <FormGrid :cols="1">
          <Field label="Name" req :err="memberForm.error"><TextInput v-model="memberForm.display_name" placeholder="e.g. Alex" :error="!!memberForm.error" /></Field>
          <Field label="Full name" opt><TextInput v-model="memberForm.full_name" placeholder="As printed on statements" /></Field>
        </FormGrid>
        <template #footer>
          <Btn @click="memberForm.open = false">Cancel</Btn>
          <Btn variant="primary" :loading="memberForm.busy" @click="addMember">Add member</Btn>
        </template>
      </Modal>
    </Overlay>

    <Overlay v-if="accountForm.open" @close="accountForm.open = false">
      <Modal title="Add a bank account" sub="Statements for an account that is not listed are rejected, so add it first." icon="building" @close="accountForm.open = false">
        <Alert v-if="accountForm.failure" tone="red" title="Could not add the account" class="mb-4">{{ accountForm.failure }}</Alert>
        <FormGrid :cols="2">
          <Field label="Whose account" req :err="accountForm.errors.member_id"><SelectInput v-model="accountForm.member_id" :options="memberOptions" placeholder="Select a person..." :error="!!accountForm.errors.member_id" /></Field>
          <Field label="Last 4 digits" req :err="accountForm.errors.number_last4" hint="Of the account number, not the BSB.">
            <MaskedInput v-model="accountForm.number_last4" mask="####" placeholder="0000" :error="!!accountForm.errors.number_last4" aria-label="Last 4 digits of the account number" />
          </Field>
          <Field label="Bank"><TextInput v-model="accountForm.bank" placeholder="CommBank" /></Field>
          <Field label="Account type" opt><TextInput v-model="accountForm.account_type" placeholder="e.g. Smart Access" /></Field>
        </FormGrid>
        <template #footer>
          <Btn @click="accountForm.open = false">Cancel</Btn>
          <Btn variant="primary" :loading="accountForm.busy" @click="addAccount">Add account</Btn>
        </template>
      </Modal>
    </Overlay>

    <UserForm v-if="userForm" :user="userForm.user" :members="d.members" :is-me="userForm.user?.id === auth.user?.id" @close="userForm = null" @saved="userSaved" />
  </DataFrame>
</template>
