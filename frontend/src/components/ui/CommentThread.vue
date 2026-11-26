<script setup>
/**
 * A discussion on a record: comments with one level of replies, @mentions, attachments, edit, delete and resolve.
 * <CommentThread :comments="comments" me="Alex Taylor" :mentions="team" @add="add" @edit="edit" @remove="remove" @resolve="resolve" />
 * comments: [{ id, author, at, text, parentId?, edited?, resolved?, attachments?: [{ name, meta, href? }] }]. at: Date, ms or a date string.
 * The parent owns the list. The thread never changes it, it only emits:
 *   add { text, parentId, mentions }   parentId is null for a new comment and the top comment's id for a reply
 *   edit { id, text }      remove id      resolve { id, resolved }
 * me: the current user's name. Their own comments get Edit and Delete (Delete asks first). Everyone gets Reply, and Resolve / Reopen on a top comment.
 * mentions: names offered after typing @. Those names, `me` and every author are highlighted where a comment says @Name.
 * sort: oldest (default) | newest, for top comments. The box for a new comment sits where the comment will land: last for oldest, first for newest.
 * Replies always read oldest first. A reply to a reply joins the same thread and starts with @Author.
 * A reply whose parent is missing shows as a top comment, so when `remove` arrives for a comment, drop its replies too.
 * readonly: no boxes and no actions. composer: false hides only the new-comment box, for a page that puts its own <CommentComposer> in a footer.
 * empty-text: shown when there are no comments. placeholder: the new-comment box.
 */
import { computed, nextTick, ref } from 'vue'
import Avatar from './Avatar.vue'
import Badge from './Badge.vue'
import CommentComposer from './CommentComposer.vue'
import EmptyState from './EmptyState.vue'
import FileChip from './FileChip.vue'
import { confirm } from '@/lib/ui'
import { splitMentions } from './mentions'
import { fullWhen, stamp, timeAgo } from './timeAgo'
const props = defineProps({
  comments: { type: Array, default: () => [] },
  me: String,
  mentions: { type: Array, default: () => [] },
  sort: { type: String, default: 'oldest' },
  readonly: Boolean,
  composer: { type: Boolean, default: true },
  emptyText: { type: String, default: 'No comments yet' },
  placeholder: { type: String, default: 'Write a comment...' },
})
const emit = defineEmits(['add', 'edit', 'remove', 'resolve'])

// Threads: each top comment with everything under it, flattened to one level and read oldest first.
const threads = computed(() => {
  const byId = new Map(props.comments.map((c) => [c.id, c]))
  const rootOf = (c) => { let cur = c, hops = 0; while (cur.parentId != null && byId.has(cur.parentId) && hops++ < 50) cur = byId.get(cur.parentId); return cur }
  const out = new Map()
  for (const c of props.comments) {
    const top = rootOf(c)
    if (!out.has(top.id)) out.set(top.id, { top, replies: [] })
    if (c !== top) out.get(top.id).replies.push(c)
  }
  const dir = props.sort === 'newest' ? -1 : 1
  const list = [...out.values()].sort((a, b) => dir * (stamp(a.top.at) - stamp(b.top.at)))
  for (const t of list) { t.replies.sort((a, b) => stamp(a.at) - stamp(b.at)); t.all = [t.top, ...t.replies] }
  return list
})
// The new-comment box sits where the comment will land, and comes in that order for the keyboard too.
const blocks = computed(() => (props.sort === 'newest' ? ['box', 'list'] : ['list', 'box']))
const known = computed(() => [...props.mentions, props.me, ...props.comments.map((c) => c.author)].filter(Boolean))
const parts = (c) => splitMentions(c.text, known.value)
const mine = (c) => !!props.me && c.author === props.me

// One box open at a time: a reply under a thread, or an edit in place of a comment's text.
const draft = ref('')
const replyTo = ref(null)
const replyText = ref('')
const editing = ref(null)
const editText = ref('')
const boxKey = ref(0) // a new key remounts the reply box, so Reply on another comment of the same thread focuses it again
let opener = null // the Reply or Edit button, so focus can go back to it when the box closes
function closeBox() {
  replyTo.value = null
  editing.value = null
  const el = opener
  opener = null
  nextTick(() => { if (el?.isConnected) el.focus() })
}
function startReply(t, c, e) {
  editing.value = null
  opener = e?.currentTarget || null
  replyText.value = c !== t.top && !mine(c) ? `@${c.author} ` : ''
  replyTo.value = t.top.id
  boxKey.value++
}
function startEdit(c, e) {
  replyTo.value = null
  opener = e?.currentTarget || null
  editText.value = c.text || ''
  editing.value = c.id
}
function post({ text, mentions }) { emit('add', { text, parentId: null, mentions }); draft.value = '' }
function reply({ text, mentions }) { emit('add', { text, parentId: replyTo.value, mentions }); closeBox() }
function saveEdit(c, { text }) { if (text !== c.text) emit('edit', { id: c.id, text }); closeBox() }
async function remove(t, c) {
  const n = c === t.top ? t.replies.length : 0
  const ok = await confirm({ title: 'Delete this comment?', body: n ? `Its ${n} ${n === 1 ? 'reply' : 'replies'} will be deleted too. This cannot be undone.` : 'This cannot be undone.', confirmLabel: 'Delete', danger: true })
  if (ok) emit('remove', c.id)
}
const ACT = 'rounded text-[12.5px] font-semibold text-ink-3 hover:text-ink focus-visible:focus-ring'
</script>
<template>
  <section aria-label="Comments" class="flex min-w-0 flex-col gap-2.5">
    <template v-for="b in blocks" :key="b">
      <template v-if="b === 'box'">
        <div v-if="composer && !readonly" class="flex min-w-0 items-start gap-3">
          <Avatar v-if="me" :name="me" size="sm" class="mt-2" />
          <CommentComposer v-model="draft" class="flex-1" :mentions="mentions" :placeholder="placeholder" @submit="post" />
        </div>
      </template>
      <EmptyState v-else-if="!threads.length" icon="message" :title="emptyText" small />
      <template v-else>
        <article v-for="t in threads" :key="t.top.id" :class="['min-w-0 rounded-xl border border-line px-3.5 py-3', t.top.resolved ? 'bg-surface-2' : 'bg-surface shadow-xs']">
          <div v-for="(c, i) in t.all" :key="c.id" :data-comment="c.id" :class="['flex min-w-0 items-start', i ? 'ml-[11px] gap-2.5 border-l-2 border-line pl-3.5 pt-3' : 'gap-3']">
            <Avatar :name="c.author" :size="i ? 'xs' : 'sm'" :class="i ? 'mt-px' : ''" />
            <div class="min-w-0 flex-1">
              <div class="flex flex-wrap items-center gap-x-2 gap-y-0.5 text-[13px] leading-5">
                <b class="min-w-0 font-semibold text-ink [overflow-wrap:anywhere]">{{ c.author }}</b>
                <span class="text-ink-4" :title="fullWhen(c.at)">{{ timeAgo(c.at) }}</span>
                <span v-if="c.edited" class="text-ink-4" title="Changed after it was posted">· edited</span>
                <Badge v-if="!i && c.resolved" tone="green" square icon="check">Resolved</Badge>
              </div>
              <CommentComposer v-if="editing === c.id" v-model="editText" class="mt-1.5" compact autofocus :mentions="mentions" submit-label="Save" cancel-label="Cancel"
                aria-label="Edit comment" @submit="saveEdit(c, $event)" @cancel="closeBox" />
              <template v-else>
                <p :class="['mt-0.5 whitespace-pre-wrap text-[13.5px] leading-5 [overflow-wrap:anywhere]', t.top.resolved ? 'text-ink-3' : 'text-ink-2']"><template v-for="(s, k) in parts(c)" :key="k"><span
                  v-if="s.name" :class="['-mx-0.5 rounded box-decoration-clone px-0.5 font-semibold', s.name === me ? 'bg-brand-100 text-brand-800' : 'bg-brand-50 text-brand-700']">{{ s.text }}</span><template v-else>{{ s.text }}</template></template></p>
                <!-- contain: a long file name must not set the thread's minimum width (it would push a grid or flex column wider than the screen) -->
                <div v-if="c.attachments?.length" class="mt-2 flex min-w-0 flex-wrap gap-2 [contain:inline-size]">
                  <FileChip v-for="f in c.attachments" :key="f.name" :name="f.name" :meta="f.meta" :href="f.href" />
                </div>
              </template>
              <div v-if="!readonly" v-show="editing !== c.id" class="mt-1.5 flex flex-wrap items-center gap-x-3 gap-y-1">
                <button type="button" :class="ACT" @click="startReply(t, c, $event)">Reply</button>
                <button v-if="!i" type="button" :class="ACT" @click="emit('resolve', { id: c.id, resolved: !c.resolved })">{{ c.resolved ? 'Reopen' : 'Resolve' }}</button>
                <template v-if="mine(c)">
                  <button type="button" :class="ACT" @click="startEdit(c, $event)">Edit</button>
                  <button type="button" :class="[ACT, 'hover:!text-red-700 dark:hover:!text-red-300']" @click="remove(t, c)">Delete</button>
                </template>
              </div>
            </div>
          </div>
          <div v-if="replyTo === t.top.id && !readonly" class="ml-[11px] flex min-w-0 items-start gap-2.5 border-l-2 border-line pl-3.5 pt-3">
            <Avatar v-if="me" :name="me" size="xs" class="mt-2" />
            <CommentComposer :key="boxKey" v-model="replyText" class="flex-1" compact autofocus :mentions="mentions" :placeholder="`Reply to ${t.top.author}...`" submit-label="Reply" cancel-label="Cancel"
              @submit="reply" @cancel="closeBox" />
          </div>
        </article>
      </template>
    </template>
  </section>
</template>
