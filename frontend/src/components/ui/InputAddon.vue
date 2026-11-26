<script setup>
/**
 * A static part of an InputGroup: a few characters of text or an icon that explain the field beside it. It cannot be clicked or typed in.
 * <InputGroup aria-label="Website"><InputAddon>https://</InputAddon><TextInput v-model="domain" /><InputAddon>.com.au</InputAddon></InputGroup>
 * <InputAddon icon="mail" label="Email" />   an icon needs a label for screen readers
 * <InputAddon for="stand-width">W</InputAddon>   `for` makes it a <label> for the input with that id: clicking it focuses the input
 * Keep the text short (a unit, a prefix, "to"): it never wraps and never shrinks.
 */
import Icon from './Icon.vue'
defineProps({ icon: String, label: String, for: String })
</script>
<template>
  <component :is="$props.for ? 'label' : 'span'" :for="$props.for || undefined" data-input-addon
    class="inline-flex shrink-0 select-none items-center justify-center gap-1.5 whitespace-nowrap rounded-lg border border-line-strong bg-surface-2 px-3 text-[13.5px] text-ink-3 dark:bg-surface-3 [&_svg]:size-4">
    <Icon v-if="icon" :name="icon" /><span v-if="label" class="sr-only">{{ label }}</span><slot />
  </component>
</template>
