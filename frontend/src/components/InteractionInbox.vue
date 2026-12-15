<script setup lang="ts">
import { ref, onMounted, onUnmounted } from 'vue'
import { wardrobeRequest } from '../wardrobeApi'
import { fromCommunityPost, type CommunityPost } from '../communityApi'
import type { Outfit } from '../outfitTypes'

const labels = { like: '赞了你的穿搭', favorite: '收藏了你的穿搭', comment: '评论了你的穿搭', reply: '回复了你的评论', follow: '关注了你' }
type Notice = {
  id: number; kind: keyof typeof labels; actorId?: number; author: string; seen: boolean
  postId?: number; title?: string; body?: string; createdAt: string
}
const props = defineProps<{ userId: number }>()
const emit = defineEmits<{ author: [id: number]; post: [outfit: Outfit] }>()
const modal = ref<HTMLDialogElement>()
const rows = ref<Notice[]>([])
const unread = ref(0)
const busy = ref(false)
const more = ref(false)
const error = ref('')
const request = <T,>(suffix: string, method = 'GET') => wardrobeRequest<T>(props.userId, 'community/inbox' + suffix, method)
async function poll() {
  if (document.hidden || busy.value || modal.value?.open) return
  try {
    const data = await request<{ unread: number }>('?countOnly=true')
    if (!modal.value?.open && !busy.value) unread.value = data.unread
  } catch { /* Opening the inbox retries and surfaces connection errors. */ }
}
let timer: number
onMounted(() => {
  void poll()
  timer = window.setInterval(poll, 30000)
  window.addEventListener('focus', poll)
})
onUnmounted(() => {
  clearInterval(timer)
  window.removeEventListener('focus', poll)
})
async function run(action: () => Promise<void>) {
  if (busy.value) return
  busy.value = true
  error.value = ''
  try { await action() }
  catch (e) { error.value = e instanceof Error ? e.message : '请稍后重试' }
  finally { busy.value = false }
}
function load(append = false) {
  if (!modal.value?.open) modal.value?.showModal()
  void run(async () => {
    const data = await request<{ items: Notice[]; hasMore: boolean; unread: number }>(
      append ? '?before=' + rows.value.at(-1)?.id : '',
    )
    rows.value = append ? rows.value.concat(data.items) : data.items
    more.value = data.hasMore
    unread.value = data.unread
  })
}
function read(entry?: Notice) {
  void run(async () => {
    if (!entry) {
      await request('/read', 'PUT')
      rows.value.forEach(row => { row.seen = true })
      unread.value = 0
      return
    }
    if (!entry.seen) {
      await request('/read?notice=' + entry.id, 'PUT')
      entry.seen = true
      unread.value = Math.max(0, unread.value - 1)
    }
    if (entry.postId) {
      const post = await wardrobeRequest<CommunityPost>(props.userId, 'community/outfits/' + entry.postId)
      if (modal.value?.open) emit('post', fromCommunityPost(post))
    } else if (entry.actorId && modal.value?.open) emit('author', entry.actorId)
    modal.value?.close()
  })
}
</script>
<template>
  <button class="mail" type="button" @click="load()">消息 <b v-if="unread">{{ unread }}</b></button>
  <dialog ref="modal" aria-label="互动消息" @click.self="modal?.close()">
    <section>
      <header><strong>互动消息</strong><button @click="load()">刷新</button>
        <button :disabled="busy || !unread" @click="read()">全部已读</button>
        <button aria-label="关闭消息" @click="modal?.close()">✕</button>
      </header>
      <p v-if="error" role="alert">{{ error }}</p>
      <p v-else-if="!rows.length">{{ busy ? '加载中…' : '还没有新的互动。' }}</p>
      <button v-for="row in rows" :key="row.id" class="notice" :class="{ fresh: !row.seen }" :disabled="busy" @click="read(row)">
        <strong>{{ row.author }}</strong> {{ labels[row.kind] }}<span v-if="row.title">《{{ row.title }}》</span>
        <p v-if="row.body">{{ row.body }}</p>
        <small>{{ new Date(row.createdAt).toLocaleString() }}</small>
      </button>
      <button v-if="more" :disabled="busy" @click="load(true)">加载更多</button>
    </section>
  </dialog>
</template>
<style scoped>
.mail { font-weight: bold; font-size: 12px; white-space: nowrap; }
b { background: var(--accent); color: white; padding: 2px 5px; }
dialog { width: min(510px,95vw); max-height: 80dvh; background: var(--panel); border: 2px solid; padding: 0; }
dialog::backdrop { background: #1118; }
section { padding: 0 16px 16px; font-size: 13px; }
header { display: flex; gap: 12px; align-items: center; position: sticky; top: 0; padding: 16px 0; background: var(--panel); border-bottom: 2px solid; }
header strong { margin-right: auto; font-size: 16px; }
.notice { display: block; width: 100%; border-bottom: 1px solid #1112; padding: 16px 8px; text-align: left; overflow-wrap: anywhere; }
.notice:hover { background: var(--soft); }
small { display: block; color: var(--muted); margin-top: 6px; }
.fresh::before { content: '● '; color: var(--accent); }
</style>
