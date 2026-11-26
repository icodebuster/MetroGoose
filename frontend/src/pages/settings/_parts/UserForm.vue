<script setup>
/**
 * Add or edit a sign-in. A new sign-in needs a password of at least 10 characters; when editing, leave the password
 * empty to keep the current one.
 * <UserForm :user="row | null" :members="[{ id, display_name }]" :is-me="false" @close @saved />
 */
import { computed, reactive, ref } from 'vue'
import { api } from '@/lib/api'
import { toast } from '@/lib/ui'

const props = defineProps({ user: Object, members: { type: Array, default: () => [] }, isMe: Boolean })
const emit = defineEmits(['close', 'saved'])
const u = props.user
const f = reactive({ email: u?.email || '', display_name: u?.display_name || '', member_id: u?.member_id ?? null, password: '', is_active: u?.is_active ?? true })
const memberOptions = computed(() => props.members.map((m) => ({ label: m.display_name, value: m.id })))
const errors = reactive({})
const failure = ref('')
const busy = ref(false)

async function save() {
  for (const k of Object.keys(errors)) delete errors[k]
  if (!/^[^@\s]+@[^@\s]+$/.test(f.email.trim())) errors.email = 'Enter an email address.'
  if (!f.display_name.trim()) errors.display_name = 'Enter a name.'
  if (!u?.id && f.password.length < 10) errors.password = 'A new sign-in needs a password of at least 10 characters.'
  else if (f.password && f.password.length < 10) errors.password = 'Use at least 10 characters, or leave it empty to keep the current password.'
  if (Object.keys(errors).length) return
  busy.value = true
  failure.value = ''
  const body = { email: f.email.trim(), display_name: f.display_name.trim(), member_id: f.member_id || null, password: f.password || null, is_active: f.is_active }
  try {
    if (u?.id) await api.put(`/settings/users/${u.id}`, body)
    else await api.post('/settings/users', body)
    toast(u?.id ? (f.password ? 'Sign-in saved and password changed' : 'Sign-in saved') : 'Sign-in added')
    emit('saved')
  } catch (e) { failure.value = e.message } finally { busy.value = false }
}
</script>
<template>
  <Overlay @close="emit('close')">
    <Modal :title="u?.id ? `Edit ${u.display_name}'s sign-in` : 'Add a sign-in'" sub="Everyone who signs in sees the whole household's money." icon="user-plus" @close="emit('close')">
      <Alert v-if="failure" tone="red" title="Could not save" class="mb-4">{{ failure }}</Alert>
      <FormGrid :cols="2">
        <Field label="Email" req :err="errors.email" span="all"><TextInput v-model="f.email" type="email" placeholder="name@example.com" :error="!!errors.email" /></Field>
        <Field label="Name shown" req :err="errors.display_name"><TextInput v-model="f.display_name" placeholder="e.g. Alex" :error="!!errors.display_name" /></Field>
        <Field label="Household member" opt><SelectInput v-model="f.member_id" :options="memberOptions" placeholder="Not linked" clearable /></Field>
        <Field :label="u?.id ? 'New password' : 'Password'" :req="!u?.id" :opt="!!u?.id" :err="errors.password" span="all"
          :hint="u?.id ? 'Leave empty to keep the current password.' : 'At least 10 characters. They can change it after signing in.'">
          <PasswordInput v-model="f.password" autocomplete="new-password" :min-length="10" strength :error="!!errors.password" :aria-label="u?.id ? 'New password' : 'Password'" />
        </Field>
        <Field span="all" :hint="isMe ? 'You cannot turn off the sign-in you are using.' : undefined">
          <label class="flex items-center gap-3 text-[13.5px] text-ink-2"><Switch v-model="f.is_active" :disabled="isMe" />Can sign in</label>
        </Field>
      </FormGrid>
      <template #footer>
        <Btn @click="emit('close')">Cancel</Btn>
        <Btn variant="primary" :loading="busy" @click="save">{{ u?.id ? 'Save changes' : 'Add sign-in' }}</Btn>
      </template>
    </Modal>
  </Overlay>
</template>
