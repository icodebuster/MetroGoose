import { ref } from 'vue'
import { api } from '@/lib/api'

/** How many things wait in the review queue, for the sidebar badge. A failed call leaves the last count in place. */
const count = ref(0)
let pending = null

export function refreshReviewCount() {
  if (pending) return pending
  pending = api.get('/review/count')
    .then((r) => { count.value = Number(r?.count) || 0 })
    .catch(() => { /* the badge is a hint: stay quiet */ })
    .finally(() => { pending = null })
  return pending
}

/** const { count, refresh } = useReviewCount(). Call refresh() after anything that changes the queue (an import, a confirm). */
export const useReviewCount = () => ({ count, refresh: refreshReviewCount })
