/**
 * Small form helper: a reactive working copy, required-field validation and a submit guard.
 *   const f = useForm(() => ({ title: '', companyId: null }), { title: 'Title', companyId: 'Company' })
 *   <TextInput v-model="f.model.title" :error="!!f.errors.title" />  <Field :err="f.errors.title">
 *   <FormActions @submit="f.submit(save)">   where save(values) does the store work.
 * The second argument lists required keys with their labels (used in the error message).
 */
import { reactive, computed } from 'vue'
import { toast } from '@/lib/ui'

export function useForm(initial, required = {}) {
  const model = reactive(typeof initial === 'function' ? initial() : { ...initial })
  const errors = reactive({})
  const snapshot = JSON.stringify(model)
  const dirty = computed(() => JSON.stringify(model) !== snapshot)
  function validate() {
    for (const k of Object.keys(errors)) delete errors[k]
    for (const [k, label] of Object.entries(required)) {
      const v = model[k]
      if (v == null || v === '' || (Array.isArray(v) && !v.length)) errors[k] = `${label} is required`
    }
    return Object.keys(errors).length === 0
  }
  async function submit(fn) {
    if (!validate()) { toast(`Fill in the required fields: ${Object.values(errors).map((e) => e.replace(' is required', '')).join(', ')}`, 'error'); return false }
    await fn({ ...model })
    return true
  }
  const reset = () => Object.assign(model, JSON.parse(snapshot))
  return { model, errors, dirty, validate, submit, reset }
}
