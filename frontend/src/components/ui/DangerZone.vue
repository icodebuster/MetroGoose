<script setup>
/**
 * Red-bordered box of destructive actions, kept at the bottom of a detail or settings page.
 * <DangerZone :rows="[
 *   { title: 'Archive company', desc: 'Hides it from lists and search. Projects and quotes are kept.', label: 'Archive', icon: 'archive', click: archive },
 *   { title: 'Delete company', desc: 'Removes it for good. This cannot be undone.', label: 'Delete', icon: 'trash', variant: 'danger-solid', click: remove }]" />
 * rows: [{ title, desc, label, icon, variant (default danger), to | click, loading, disabled, reason }]. Confirm inside click.
 * A disabled row shows `reason` under its text ("Only admins can delete companies").
 * title / sub: an optional heading above the box. #action="{ row, index }" replaces a row's button (a switch, a menu).
 * Default slot: your own rows, after `rows`. Each direct child becomes a row, so a plain <div> with text and a control is enough.
 */
import Btn from './Btn.vue'
import Icon from './Icon.vue'
defineProps({ rows: { type: Array, default: () => [] }, title: String, sub: String })
const ROW = 'flex flex-col items-start gap-3 @md:flex-row @md:items-center @md:justify-between @md:gap-4'
</script>
<template>
  <section class="@container min-w-0">
    <div v-if="title || sub" class="mb-2.5">
      <h3 v-if="title" class="flex items-center gap-1.5 text-[14px] font-semibold text-red-700 dark:text-red-300 [&_svg]:size-4"><Icon name="alert-triangle" />{{ title }}</h3>
      <p v-if="sub" class="mt-0.5 text-[13px] leading-[18px] text-ink-3">{{ sub }}</p>
    </div>
    <div class="divide-y divide-line overflow-hidden rounded-xl border border-red-200 bg-surface dark:border-red-500/40 [&>*]:px-4 [&>*]:py-3.5 @md:[&>*]:px-5 @md:[&>*]:py-4">
      <div v-for="(r, i) in rows" :key="r.title" :class="ROW">
        <div class="min-w-0">
          <div class="text-[14px] font-semibold text-ink">{{ r.title }}</div>
          <div v-if="r.desc" class="mt-0.5 text-[13px] leading-[18px] text-ink-3">{{ r.desc }}</div>
          <div v-if="r.disabled && r.reason" class="mt-1 flex items-center gap-1 text-[12.5px] text-ink-3 [&_svg]:size-3.5 [&_svg]:text-ink-4"><Icon name="lock" />{{ r.reason }}</div>
        </div>
        <div class="shrink-0">
          <slot name="action" :row="r" :index="i">
            <Btn :variant="r.variant || 'danger'" :icon="r.icon" :to="r.to" :loading="r.loading" :disabled="r.disabled" @click="r.click && r.click(r)">{{ r.label }}</Btn>
          </slot>
        </div>
      </div>
      <slot />
    </div>
  </section>
</template>
