<script setup>
/** The bar across the top of every page: menu button (small screens), where you are, the colour mode and the account menu. */
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ui } from '@/lib/state'
import { navGroupOf } from '@/lib/nav'
import { theme, MODES } from '@/lib/theme'
import { toast } from '@/lib/ui'
import { auth, logout } from '@/stores/auth'

const route = useRoute()
const router = useRouter()
const title = computed(() => route.meta.title || 'MetroGoose')
// The group is left out when it would only repeat the title (Coles spending / Coles spending).
const group = computed(() => { const g = navGroupOf(route.meta.nav); return g && g !== title.value ? g : '' })

const mode = computed(() => MODES.find((m) => m.key === theme.mode) || MODES[0])
const modeItems = computed(() => [
  { heading: 'Appearance' },
  ...MODES.map((m) => ({ label: m.label, icon: m.icon, right: theme.mode === m.key ? 'On' : undefined, click: () => { theme.mode = m.key } })),
])

const name = computed(() => auth.user?.display_name || auth.user?.email || 'Account')
const userItems = computed(() => [
  ...(auth.user?.email ? [{ heading: auth.user.email }] : []),
  { label: 'Household settings', icon: 'users', to: '/settings/household' },
  '-',
  { label: 'Sign out', icon: 'logout', click: signOut },
])
async function signOut() {
  await logout()
  await router.replace({ name: 'login' })
  toast('Signed out', 'info')
}
</script>
<template>
  <header class="sticky top-0 z-[15] flex h-[60px] items-center gap-3 border-b border-line bg-surface/90 px-6 backdrop-blur-md backdrop-saturate-150 max-md:px-3">
    <Btn class="md:hidden" variant="ghost" icon="menu" title="Open menu" @click="ui.mobileNav = true" />
    <div class="flex min-w-0 items-baseline gap-2">
      <span v-if="group" class="shrink-0 text-[13px] text-ink-3 max-sm:hidden">{{ group }}</span>
      <span v-if="group" class="text-ink-4 max-sm:hidden" aria-hidden="true">/</span>
      <span class="truncate text-[15px] font-semibold text-ink">{{ title }}</span>
    </div>
    <div class="ml-auto flex shrink-0 items-center gap-1.5">
      <Dropdown :items="modeItems" :icon="mode.icon" variant="ghost" :title="`Appearance: ${mode.label}`" />
      <span class="mx-1 h-6 w-px bg-line" />
      <Dropdown :items="userItems" title="Account menu">
        <template #trigger>
          <div class="flex items-center gap-2.5 rounded-full py-1 pl-1 pr-2 hover:bg-surface-3 [&>svg]:size-4 [&>svg]:text-ink-3">
            <Avatar :name="name" size="sm" />
            <span class="max-w-[160px] truncate text-[13.5px] font-semibold text-ink max-sm:hidden">{{ name }}</span>
            <Icon name="chevron-down" />
          </div>
        </template>
      </Dropdown>
    </div>
  </header>
</template>
