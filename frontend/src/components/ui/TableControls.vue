<script setup>
/** Columns picker, Save view and Export buttons for a useTable() instance. <TableControls :table="t" export-name="companies" /> */
import { ref } from 'vue'
import { usePopover } from './usePopover'
const props = defineProps({ table: { type: Object, required: true }, exportName: { type: String, default: 'export' }, noExport: Boolean, noSave: Boolean })
const { open, trigger, panel, style, show, hide } = usePopover({ minWidth: 240 })
</script>
<template>
  <div class="flex items-center gap-2 max-sm:flex-wrap">
    <Btn ref="trigger" size="sm" icon="columns" @click="open ? hide() : show()">Columns<span v-if="table.hidden.size" class="rounded-full bg-brand-50 px-1.5 text-[11px] text-brand-700">{{ table.allColumns.length - table.hidden.size }}/{{ table.allColumns.length }}</span></Btn>
    <Btn v-if="!noSave" size="sm" icon="bookmark" @click="table.saveView()">Save view</Btn>
    <Btn v-if="!noExport" size="sm" icon="download" @click="table.exportCSV(exportName)">Export</Btn>
    <Teleport to="body">
      <div v-if="open" ref="panel" :style="style" class="z-[80] overflow-hidden rounded-xl border border-line bg-surface shadow-lg">
        <div class="flex items-center border-b border-line py-1.5 pl-3 pr-1.5 text-[11px] font-semibold uppercase tracking-[0.06em] text-ink-4">Show columns<span class="flex-1" /><Btn size="sm" variant="ghost" icon="x" title="Close (Esc)" @click="hide()" /></div>
        <div class="max-h-72 overflow-y-auto p-1.5">
          <label v-for="c in table.allColumns" :key="c.key" class="flex cursor-pointer items-center gap-2.5 rounded-lg px-2.5 py-2 text-[13.5px] text-ink-2 hover:bg-surface-3">
            <Checkbox :checked="!table.hidden.has(c.key)" @click="table.toggleColumn(c.key)" /><span class="flex-1">{{ c.label }}</span>
          </label>
        </div>
        <div class="flex items-center gap-3 border-t border-line bg-surface-2 px-3 py-2">
          <button type="button" class="text-[12.5px] font-medium text-ink-3 hover:text-ink disabled:opacity-40" :disabled="!table.hidden.size" @click="table.hidden.clear()">Show all</button>
          <span class="flex-1" />
          <Btn size="sm" variant="primary" @click="hide()">Done</Btn>
        </div>
      </div>
    </Teleport>
  </div>
</template>
