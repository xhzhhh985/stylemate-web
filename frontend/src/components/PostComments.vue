<script setup lang="ts">
import { computed, nextTick, onMounted, ref } from 'vue'
import ReportContent from './ReportContent.vue'
import { wardrobeRequest } from '../wardrobeApi'

type Entry = {
  id: number
  authorId?: number
  author?: string
  avatar?: string
  createdAt: string
  body?: string
  replyTo?: string
  replyCount: number
}
type Page = { items: Entry[]; total: number; hasMore: boolean }
type Thread = { items: Entry[]; more: boolean }
const props = defineProps<{ postId: number; ownerId: number; userId?: number }>()
defineEmits<{ login: []; visit: [id: number] }>()
const path = 'community/outfits/' + props.postId + '/comments'
const roots = ref<Thread>({ items: [], more: false })
const replies = ref<Record<number, Thread>>({})
const total = ref<number>()
const busy = ref(false)
const error = ref('')
const input = ref<HTMLTextAreaElement>()
const body = ref('')
const target = ref<Entry>()
const pendingDelete = ref<number>()
const length = computed(() => Array.from(body.value.trim()).length)
const time = new Intl.DateTimeFormat('zh-CN', { month: 'numeric', day: 'numeric', hour: '2-digit', minute: '2-digit' })
const list = computed(() => roots.value.items.map(root => ({
  root, entries: [root, ...(replies.value[root.id]?.items.slice().reverse() ?? [])],
})))

async function run(action: () => Promise<void>) {
  if (busy.value) return
  busy.value = true
  error.value = ''
  try {
    await action()
  } catch (e) {
    error.value = e instanceof Error ? e.message : '评论操作失败，请稍后重试'
  } finally {
    busy.value = false
  }
}

async function load(root = 0, append = false) {
  const current = root ? replies.value[root] : roots.value
  const params = new URLSearchParams()
  const before = append && current?.items.at(-1)?.id
  if (before) params.set('before', String(before))
  if (root) params.set('root', String(root))
  const page = await wardrobeRequest<Page>(props.userId ?? 0, path + '?' + params)
  total.value = page.total
  const result = { items: append && current ? current.items.concat(page.items) : page.items, more: page.hasMore }
  if (root) replies.value[root] = result
  else {
    roots.value = result
    if (!append) replies.value = {}
  }
}

function reply(entry: Entry) {
  pendingDelete.value = undefined
  target.value = entry
  input.value?.focus({ preventScroll: true })
  input.value?.scrollIntoView({ block: 'center' })
}

async function submit() {
  if (!props.userId || !length.value || length.value > 300) return
  const result = await wardrobeRequest<{ id: number; rootId?: number }>(props.userId, path, 'POST', {
    body: body.value.trim(), parentId: target.value?.id,
  })
  body.value = ''
  target.value = undefined
  pendingDelete.value = undefined
  const root = roots.value.items.find(row => row.id === result.rootId)
  if (root) {
    root.replyCount++
    await load(root.id)
  } else await load()
  await nextTick()
  document.getElementById('comment-' + result.id)?.scrollIntoView({ block: 'nearest' })
}

async function remove(entry: Entry, root: Entry) {
  if (!props.userId) return
  await wardrobeRequest(props.userId, path + '/' + entry.id, 'DELETE')
  pendingDelete.value = undefined
  if (target.value?.id === entry.id) target.value = undefined
  if (total.value) total.value--
  if (entry === root) {
    root.body = root.author = root.avatar = undefined
    root.authorId = undefined
  } else {
    root.replyCount--
  }
  if (!root.body && !root.replyCount) {
    roots.value.items = roots.value.items.filter(row => row.id !== root.id)
    if (!roots.value.items.length && roots.value.more) await load()
  } else if (replies.value[root.id]) await load(root.id)
}
onMounted(() => run(() => load()))
</script>

<template>
  <section class="discussion" aria-label="穿搭评论">
    <header>
      <strong>评论 <span v-if="total !== undefined">{{ total }}</span></strong>
      <button type="button" :disabled="busy" @click="run(() => load())">刷新 ↻</button>
    </header>
    <form v-if="userId" @submit.prevent="run(submit)">
      <div v-if="target" class="target">
        回复 {{ target.author }}
        <button type="button" :disabled="busy" @click="target = undefined">取消回复</button>
      </div>
      <textarea ref="input" v-model="body" :readonly="busy" rows="2" aria-label="评论内容"
        :placeholder="target ? '写下你的回复…' : '聊聊这套穿搭…'" />
      <div class="send-row">
        <span :class="{ warning: length > 300 }">{{ length }} / 300</span>
        <button :disabled="busy || !length || length > 300" type="submit">{{ target ? '发送回复' : '发表评论' }}</button>
      </div>
    </form>
    <button v-else type="button" class="login" @click="$emit('login')">登录后参与讨论 →</button>
    <p v-if="error" role="alert" class="warning">{{ error }}</p>
    <p v-else-if="total === 0" class="quiet">还没有评论</p>
    <p v-else-if="total === undefined" role="status">正在加载评论…</p>
    <article v-for="{root, entries} in list" :key="root.id">
      <template v-for="entry in entries" :key="entry.id">
        <button v-if="entry === entries[1] && replies[root.id]?.more" class="earlier" type="button"
          :disabled="busy" @click="run(() => load(root.id, true))">↑ 查看更早的回复</button>
        <div :id="'comment-' + entry.id" class="comment" :class="{ nested: entry !== root }">
          <template v-if="entry.body">
            <button v-if="entry.authorId" type="button" class="avatar" :aria-label="'查看' + entry.author + '的主页'" @click="$emit('visit', entry.authorId)"><img v-if="entry.avatar" :src="entry.avatar" alt="" loading="lazy" /><template v-else>{{ entry.author?.[0] }}</template></button>
            <div class="message">
              <strong>{{ entry.author }}</strong><small v-if="entry.authorId === ownerId">作者</small>
              <p><span v-if="entry.replyTo">回复 {{ entry.replyTo }}　</span>{{ entry.body }}</p>
              <div class="links">
                <time :datetime="entry.createdAt">{{ time.format(new Date(entry.createdAt)) }}</time>
                <template v-if="pendingDelete === entry.id">
                  <button type="button" :disabled="busy" @click="pendingDelete = undefined">取消</button>
                  <button class="warning" type="button" :disabled="busy" @click="run(() => remove(entry, root))">确认删除</button>
                </template>
                <template v-else>
                  <button type="button" :disabled="busy" @click="userId ? reply(entry) : $emit('login')">回复</button>
                  <ReportContent v-if="userId && userId !== entry.authorId" :user-id="userId" :post-id="postId" :comment-id="entry.id" />
                  <button v-if="userId && userId === entry.authorId" type="button" :disabled="busy" @click="pendingDelete = entry.id">删除</button>
                </template>
              </div>
            </div>
          </template>
          <span v-else class="quiet">原评论已删除或下架</span>
        </div>
      </template>
      <div v-if="root.replyCount" class="thread">
        <button v-if="!replies[root.id]" type="button" :disabled="busy" @click="run(() => load(root.id))">展开 {{ root.replyCount }} 条回复 ↓</button>
        <button v-else type="button" :disabled="busy" @click="delete replies[root.id]">收起回复 ↑</button>
      </div>
    </article>
    <button v-if="roots.more" type="button" class="login" :disabled="busy" @click="run(() => load(0, true))">加载更多评论 ↓</button>
  </section>
</template>
<style scoped>
.discussion { margin-top: 22px; border-top: 1px solid; font-size: 13px; }
header,.target,.send-row,.links,.comment,.thread { display: flex; align-items: center; gap: 10px; }
header,.target { justify-content: space-between; }
header { padding: 14px 0; }
header strong { font-size: 16px; }
header span,.warning,.message p span,button:hover { color: var(--danger); }
button,time,.quiet,.send-row { font-size: 12px; color: var(--muted); }
button { padding: 5px 0; }
form,.login { border: 1px solid; padding: 10px; width: 100%; }
.login { font-weight: bold; color: var(--ink); }
textarea { width: 100%; display: block; border: 0; padding: 2px; background: transparent; resize: vertical; font-size: 14px; }
.send-row { justify-content: flex-end; margin-top: 6px; }
.send-row button { color: white; background: var(--accent); padding: 5px 12px; font-weight: bold; }
.send-row button:disabled { background: var(--soft); color: var(--muted); cursor: default; }
article { border-bottom: 1px solid #1112; padding: 6px 0; }
.comment { align-items: flex-start; padding-top: 10px; scroll-margin-block: 68px; }
.nested,.thread,.earlier { margin-left: 38px; }
.avatar { padding: 0; overflow: hidden; display: grid; place-items: center; width: 28px; height: 28px; flex: none; background: var(--soft); border: 1px solid; }
.avatar img { width: 100%; height: 100%; min-height: 0; object-fit: cover; }
.message { flex: 1; min-width: 0; }
.message p { margin: 4px 0; white-space: pre-wrap; font-size: 14px; }
small { margin-left: 6px; color: var(--danger); border: 1px solid; padding: 1px 3px; }
.links { flex-wrap: wrap; gap: 2px 10px; }
.thread button { font-weight: bold; }
</style>
