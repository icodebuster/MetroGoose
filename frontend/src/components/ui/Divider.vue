<script setup>
/**
 * Separator line. <Divider />  <Divider label="Sub projects" align="left" />  <Divider dashed />
 * <div class="flex items-center gap-3">Expo<Divider vertical />M & E</div>
 * label (or the default slot): text in the line, read as plain text by screen readers. align: center (default) | left | right.
 * vertical: a full-height line for toolbars and rows (the parent should be a flex row). Spacing comes from the parent's gap or margin classes.
 */
defineProps({ label: String, align: { type: String, default: 'center' }, vertical: Boolean, dashed: Boolean })
</script>
<template>
  <div v-if="vertical" :role="$slots.default || label ? undefined : 'separator'" :aria-orientation="$slots.default || label ? undefined : 'vertical'"
    :class="['flex shrink-0 flex-col items-center self-stretch', ($slots.default || label) && 'gap-2 text-[12px] font-medium text-ink-4']">
    <span aria-hidden="true" :class="['min-h-3 flex-1 border-l border-line', dashed && 'border-dashed']" />
    <template v-if="$slots.default || label">
      <span class="whitespace-nowrap"><slot>{{ label }}</slot></span>
      <span aria-hidden="true" :class="['min-h-3 flex-1 border-l border-line', dashed && 'border-dashed']" />
    </template>
  </div>
  <div v-else-if="$slots.default || label" class="flex w-full items-center gap-3 text-[12px] font-medium text-ink-3">
    <span aria-hidden="true" :class="['border-t border-line', dashed && 'border-dashed', align === 'left' ? 'w-4 shrink-0' : 'flex-1']" />
    <span class="flex min-w-0 items-center gap-1.5 [&_svg]:size-3.5"><slot>{{ label }}</slot></span>
    <span aria-hidden="true" :class="['border-t border-line', dashed && 'border-dashed', align === 'right' ? 'w-4 shrink-0' : 'flex-1']" />
  </div>
  <hr v-else :class="['w-full border-0 border-t border-line', dashed && 'border-dashed']" />
</template>
