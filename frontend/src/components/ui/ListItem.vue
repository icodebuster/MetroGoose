<script setup>
/**
 * <ListItem title="Respond to JK-Lead" sub="enquired 30 Sep" icon="send" tone="red" to="/leads/1">
 *   <template #right><Badge tone="red">Overdue</Badge></template>
 * </ListItem>
 * Lead visual: avatar="Name" | icon (+tone) | #lead slot.
 */
import Icon from './Icon.vue'
import Avatar from './Avatar.vue'
import { tone as toneOf } from '@/lib/tones'
defineProps({ title: String, sub: String, icon: String, tone: String, avatar: String, avatarSize: { type: String, default: 'md' }, to: String, compact: Boolean })
</script>
<template>
  <component :is="to ? 'RouterLink' : 'div'" :to="to" :class="['flex items-center gap-3 hover:bg-surface-2 dark:hover:bg-surface-3', compact ? 'px-4 py-[9px]' : 'px-5 py-3']">
    <slot name="lead">
      <Avatar v-if="avatar" :name="avatar" :size="avatarSize" />
      <div v-else-if="icon" :class="['grid size-[34px] shrink-0 place-items-center rounded-[9px] [&_svg]:size-[17px]', tone ? toneOf(tone).soft : 'bg-surface-3 text-ink-2']"><Icon :name="icon" /></div>
    </slot>
    <div class="min-w-0 flex-1">
      <div class="truncate text-sm font-semibold text-ink"><slot name="title">{{ title }}</slot></div>
      <div v-if="sub || $slots.sub" class="mt-px truncate text-[12.5px] text-ink-3"><slot name="sub">{{ sub }}</slot></div>
      <slot />
    </div>
    <div v-if="$slots.right" class="flex shrink-0 items-center gap-2 text-[13px] text-ink-3"><slot name="right" /></div>
  </component>
</template>
