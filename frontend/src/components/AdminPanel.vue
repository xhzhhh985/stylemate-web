<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { wardrobeRequest } from '../wardrobeApi'

const props = defineProps<{ userId: number }>()
const emit = defineEmits<{ changed: [] }>()
const tabs = { reports: '待处理', posts: '穿搭', comments: '评论', history: '处理记录' }
const actions = { report: '举报', hide: '下架', restore: '解除限制', dismiss: '驳回举报' }
type Row = {
  id: number; actor: string; title: string; postId?: number; commentId?: number; images: string[]
  tags: string[]; garments: string[]; hidden: boolean; text: string; action?: keyof typeof actions; reason?: string; time: string
}
type Decision = Exclude<keyof typeof actions, 'report'>
const section = ref<keyof typeof tabs>('reports')
const entries = ref<Row[]>([])
const pending = ref(0)
const query = ref('')
const applied = ref('')
const busy = ref(false)
const error = ref('')
const more = ref(false)
const reason = ref('')
const choice = ref<{ row: Row; action: Decision }>()
const message = ref('')
async function run(work: () => Promise<void>) {
  if (busy.value) return
  error.value = message.value = ''
  busy.value = true
  try { await work() }
  catch (e) { error.value = e instanceof Error ? e.message : '操作失败，请重试' }
  finally { busy.value = false }
}
async function load(append = false) {
  const params = new URLSearchParams({ section: section.value, q: applied.value })
  if (append) params.set('before', String(entries.value.at(-1)?.id))
  const result = await wardrobeRequest<{items: Row[]; pending: number; hasMore: boolean}>(
    props.userId, 'admin/content?' + params)
  pending.value = result.pending
  entries.value = append ? entries.value.concat(result.items) : result.items
  more.value = result.hasMore
}
function search(tab = section.value) {
  if (busy.value) return
  if (tab !== section.value) query.value = ''
  section.value = tab
  choice.value = undefined
  applied.value = query.value.trim()
  entries.value = []
  more.value = false
  void run(() => load())
}
function select(row: Row, action: Decision) {
  choice.value = { row, action }
  reason.value = ''
}
function decide() {
  if (!choice.value || !reason.value.trim()) return
  const { row, action } = choice.value
  void run(async () => {
    await wardrobeRequest(props.userId, 'admin/content/' + row.postId, 'POST',
      { action, reason: reason.value, commentId: row.commentId })
    message.value = action === 'restore' && !row.commentId ? '已解除限制，由作者决定是否重新发布。' : '处理完成，已记录原因。'
    choice.value = undefined
    emit('changed')
    await load()
  })
}
onMounted(() => search())
</script>
<template>
  <section class="moderation">
    <div class="eyebrow">STYLEMATE / COMMUNITY</div>
    <h1>内容管理</h1>
    <nav>
      <button v-for="(label, key) in tabs" :key="key" :disabled="busy" :aria-pressed="section === key" @click="search(key)">
        {{ label }} {{ key === 'reports' ? pending : '' }}
      </button>
    </nav>
    <form @submit.prevent="search()">
      <input v-model="query" type="search" maxlength="80" :placeholder="section === 'comments' ? '搜索评论正文' : section === 'posts' ? '搜索标题或说明' : '搜索标题或原因'" />
      <button :disabled="busy">查询 / 刷新</button>
    </form>
    <p v-if="error" role="alert">{{ error }}</p><p v-if="message" role="status">{{ message }}</p>
    <p v-if="busy">处理中…</p>
    <p v-else-if="!entries.length && !error">当前没有{{ tabs[section] }}内容。</p>
    <article v-for="row in entries" :key="row.id">
      <small>#{{ row.id }} · {{ row.actor }} · {{ row.action ? actions[row.action] : row.commentId ? '评论' : '穿搭' }} · {{ row.time.replace('T',' ').slice(0,16) }} UTC</small>
      <h3>{{ row.title }} <b v-if="row.hidden">已下架</b></h3>
      <small v-if="row.postId">穿搭 #{{ row.postId }}<template v-if="row.commentId"> · 评论 #{{ row.commentId }}</template></small>
      <p v-if="row.text">{{ row.text }}</p>
      <p v-if="row.tags.length">#{{ row.tags.join(' #') }}</p>
      <p v-if="row.garments.length">{{ row.garments.join(' · ') }}</p>
      <details v-if="row.images.length"><summary>查看图片 · {{ row.images.length }}</summary>
        <img v-for="(url,i) in row.images" :key="i" :src="url" alt="公开穿搭图片" loading="lazy" />
      </details>
      <p v-if="row.reason" class="reason">{{ row.reason }}</p>
      <template v-if="section !== 'history'">
        <form v-if="choice?.row.id === row.id" @submit.prevent="decide">
          <label>{{ actions[choice.action] }}{{ row.commentId ? '评论' : '穿搭' }}</label>
          <input v-model="reason" maxlength="200" required placeholder="填写处理原因" />
          <button type="button" :disabled="busy" @click="choice = undefined">取消</button>
          <button :disabled="!reason.trim() || busy">确认处理</button>
        </form>
        <div v-else class="ops">
          <button :disabled="busy" @click="select(row, row.hidden ? 'restore' : 'hide')">{{ row.hidden ? '解除限制' : '下架' }}{{ row.commentId ? '评论' : '穿搭' }}</button>
          <button v-if="section === 'reports'" :disabled="busy" @click="select(row, 'dismiss')">驳回举报</button>
        </div>
      </template>
    </article>
    <button v-if="more" :disabled="busy" @click="run(() => load(true))">加载更多</button>
  </section>
</template>
<style scoped>
.moderation { max-width: 900px; font-size: 14px; overflow-wrap: anywhere; }
h1 { font-size: 30px; margin: 8px 0 18px; }
nav,form,.ops { display: flex; align-items: center; flex-wrap: wrap; gap: 8px; margin: 12px 0; }
button,input { background: var(--panel); border: 1px solid; padding: 8px 10px; font-size: 13px; }
input { flex: 1 1 185px; min-width: 0; }
button[aria-pressed=true],form button:last-child { background: var(--ink); color: white; }
article { background: var(--panel); border: 1px solid; margin-bottom: 12px; padding: 16px; }
small { color: var(--muted); }
h3 { margin: 8px 0; }
.reason { background: var(--soft); padding: 10px; }
summary { cursor: pointer; }
img { width: min(260px, 100%); max-height: 400px; object-fit: contain; }
b,[role=alert],.ops button:first-child { color: var(--danger); }
</style>
