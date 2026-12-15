<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { wardrobeRequest } from '../wardrobeApi'

type Identity = { id: number; nickname: string; avatarUrl?: string }
type Profile = Identity & {
  published: number; likes: number; followers: number; following: number
  isFollowing: boolean; followsYou: boolean
}
type Direction = 'followers' | 'following'
const props = defineProps<{ authorId: number; viewer?: number; mode: 'detail' | 'page' | 'account' }>()
const emit = defineEmits<{ login: []; visit: [id: number]; changed: [] }>()
const path = 'community/authors/' + props.authorId
const profile = ref<Profile>()
const busy = ref(false)
const error = ref('')
const direction = ref<Direction>()
const people = ref<Identity[]>([])
const more = ref(false)

async function run(action: () => Promise<void>) {
  if (busy.value) return
  busy.value = true
  error.value = ''
  try {
    await action()
  } catch (e) {
    error.value = e instanceof Error ? e.message : '操作失败，请稍后重试'
  } finally {
    busy.value = false
  }
}
async function refresh() {
  profile.value = await wardrobeRequest<Profile>(props.viewer ?? 0, path)
}
function toggle() {
  if (!props.viewer) return emit('login')
  const viewer = props.viewer
  void run(async () => {
    const current = profile.value
    if (!current) return
    await wardrobeRequest(viewer, path + '/follow', current.isFollowing ? 'DELETE' : 'PUT')
    current.isFollowing = !current.isFollowing
    current.followers = Math.max(0, current.followers + (current.isFollowing ? 1 : -1))
    emit('changed')
  })
}
function connections(kind: Direction, append = false) {
  if (!props.viewer || props.viewer !== props.authorId) return
  const viewer = props.viewer
  if (!append && direction.value === kind) {
    direction.value = undefined
    error.value = ''
    return
  }
  void run(async () => {
    if (!append) {
      direction.value = kind
      people.value = []
      more.value = false
    }
    const cursor = people.value.at(-1)?.id
    const data = await wardrobeRequest<{ items: Identity[]; hasMore: boolean }>(
      viewer, 'community/me/connections/' + kind + (cursor ? '?before=' + cursor : ''),
    )
    people.value.push(...data.items)
    more.value = data.hasMore
  })
}
onMounted(() => run(refresh))
</script>

<template>
  <section :class="['social', mode]" aria-label="社区资料">
    <template v-if="profile">
      <div v-if="mode === 'page'" class="author-heading">
        <span class="profile-avatar"><img v-if="profile.avatarUrl" :src="profile.avatarUrl" alt="" /><span v-else>{{ profile.nickname[0] }}</span></span>
        <div><small>创作者 #{{ authorId }}</small><h1>{{ profile.nickname }}</h1></div>
      </div>
      <button v-if="authorId !== viewer" type="button" class="follow" :disabled="busy"
        :aria-pressed="profile.isFollowing" @click="toggle">
        {{ profile.isFollowing ? (profile.followsYou ? '互相关注' : '已关注') : (profile.followsYou ? '回关' : '＋ 关注') }}
      </button>
      <button v-else-if="mode === 'account'" class="visit" type="button" @click="emit('visit', authorId)">查看公开主页 →</button>
      <div v-if="mode !== 'detail'" class="metrics">
        <span><strong>{{ profile.published }}</strong>公开穿搭</span>
        <span><strong>{{ profile.likes }}</strong>获赞</span>
        <template v-for="kind in (['following','followers'] as const)" :key="kind">
          <button v-if="mode === 'account'" type="button" :disabled="busy" :aria-expanded="direction === kind"
            @click="connections(kind)"><strong>{{ profile[kind] }}</strong>{{ kind === 'following' ? '关注' : '粉丝' }} {{ direction === kind ? '−' : '＋' }}</button>
          <span v-else><strong>{{ profile[kind] }}</strong>{{ kind === 'following' ? '关注' : '粉丝' }}</span>
        </template>
      </div>
      <div v-if="direction" class="people">
        <button v-for="person in people" :key="person.id" type="button" class="person" @click="emit('visit', person.id)">
          <span class="author-avatar"><img v-if="person.avatarUrl" :src="person.avatarUrl" alt="" /><span v-else>{{ person.nickname[0] }}</span></span>
          <strong>{{ person.nickname }}</strong><small>#{{ person.id }} ↗</small>
        </button>
        <p v-if="!people.length && !busy && !error">{{ direction === 'following' ? '还没有关注作者。' : '还没有粉丝。' }}</p>
        <button v-if="more || error" type="button" :disabled="busy" @click="connections(direction, true)">{{ error ? '重试' : '加载更多' }}</button>
      </div>
    </template>
    <small v-if="error" role="alert">{{ error }} <button v-if="!profile" type="button" @click="run(refresh)">重试</button></small>
    <small v-else-if="!profile">加载中…</small>
  </section>
</template>

<style scoped>
.social { font-size: 13px; min-width: 0; }
.page { display: grid; grid-template-columns: minmax(0,1fr) auto; align-items: center; gap: 18px; padding: 20px; background: var(--panel); border: 2px solid; margin: 12px 0; }
.page h1 { font-size: 24px; line-height: 1.25; margin: 4px 0 0; }
small { color: var(--muted); }
.follow { white-space: nowrap; background: var(--accent); color: white; font-weight: bold; padding: 7px 14px; border: 1px solid var(--accent); }
.follow[aria-pressed=true] { background: var(--panel); color: var(--ink); border-color: currentColor; }
.follow:hover,.visit:hover,.person:hover { text-decoration: underline; }
.account { margin: 0 18px; }
.visit { display: block; margin: 10px 0 10px auto; color: var(--danger); font-weight: bold; }
.metrics { grid-column: 1/-1; display: grid; grid-template-columns: repeat(4,1fr); border-top: 1px solid; padding-top: 12px; text-align: center; font-size: 12px; }
.metrics > * { padding: 4px 0; }
.metrics strong { display: block; font-size: 20px; }
.metrics button:hover,.metrics button[aria-expanded=true] { background: var(--ink); color: white; }
.people { max-height: 270px; overflow-y: auto; }
.person { display: flex; align-items: center; gap: 10px; width: 100%; padding: 10px 4px; border-bottom: 1px solid #1113; overflow-wrap: anywhere; text-align: left; }
.person small { margin-left: auto; white-space: nowrap; }
[role=alert] { color: var(--danger); }
@media(max-width: 560px) {
  .page { padding: 12px; gap: 10px; }
  .page h1 { font-size: 18px; }
  .author-heading { gap: 8px; }
  .profile-avatar { width: 44px; height: 44px; flex-basis: 44px; }
  .follow { font-size: 12px; padding: 6px 9px; }
}
</style>
