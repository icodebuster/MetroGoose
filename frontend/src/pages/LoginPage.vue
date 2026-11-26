<script setup>
/** Sign-in: the one screen outside the app shell. On success it goes to ?next= (a same-site path) or the overview. */
import { reactive } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { auth, login } from '@/stores/auth'
import { safeNext } from '@/router'

const route = useRoute()
const router = useRouter()
const EMAIL = /^\S+@\S+\.\S+$/
const s = reactive({ email: '', password: '', errors: {}, error: '', busy: false })

async function signIn() {
  if (s.busy) return
  s.error = ''
  s.errors = { email: EMAIL.test(s.email.trim()) ? '' : 'Enter your email address', password: s.password ? '' : 'Enter your password' }
  if (s.errors.email || s.errors.password) return
  s.busy = true
  try {
    await login(s.email.trim(), s.password)
    await router.replace(safeNext(route.query.next))
  } catch (e) {
    s.password = ''
    // Never say which of the two details was wrong.
    s.error = e.status === 401 || e.status === 400 || e.status === 422 ? 'That email and password do not match.' : e.status === 429 ? 'Too many attempts. Wait a minute, then try again.' : e.message
  } finally {
    s.busy = false
  }
}
// Enter in a field signs in. (A form with two fields and no submit button does not submit on its own.)
const onEnter = (e) => { if (e.target.tagName === 'INPUT') signIn() }
</script>
<template>
  <main class="grid min-h-[var(--vh)] place-items-center bg-canvas px-4 py-10">
    <div class="w-full max-w-[400px]">
      <div class="mb-5 flex items-center justify-center gap-2.5">
        <span class="grid size-9 place-items-center rounded-[10px] bg-brand-500 text-on-brand [&_svg]:size-5"><Icon name="route" /></span>
        <span class="text-[18px] font-semibold tracking-[-0.01em] text-ink">MetroGoose</span>
      </div>

      <Card>
        <form class="flex flex-col gap-4" novalidate @submit.prevent @keydown.enter="onEnter">
          <div>
            <h1 class="text-[18px] font-semibold text-ink">Sign in</h1>
            <p class="mt-1 text-[13.5px] text-ink-3">See where the household's money comes from and where it goes.</p>
          </div>
          <Alert v-if="s.error" tone="red" title="Sign-in failed">{{ s.error }}</Alert>
          <Alert v-else-if="auth.error" tone="amber" title="The server is not answering">{{ auth.error }}</Alert>
          <Alert v-else-if="route.query.next" tone="blue" title="Sign in to continue">Your session ended. Sign in to pick up where you left off.</Alert>
          <Field label="Email" :err="s.errors.email">
            <TextInput v-model="s.email" type="email" name="email" autocomplete="username" icon="mail" placeholder="you@example.com" :error="!!s.errors.email" />
          </Field>
          <Field label="Password" :err="s.errors.password">
            <PasswordInput v-model="s.password" name="password" autocomplete="current-password" placeholder="Your password" aria-label="Password" :error="!!s.errors.password" />
          </Field>
          <Btn variant="primary" size="lg" block :loading="s.busy" @click="signIn">Sign in</Btn>
        </form>
      </Card>

      <p class="mt-4 text-center text-[12.5px] text-ink-4">Accounts are set up for the household. Passwords are changed in Settings, Household.</p>
    </div>
  </main>
</template>
