<script setup lang="ts">
import { computed, ref, watch, onBeforeUnmount, nextTick } from 'vue'
import type { AuthUser } from '../authApi'
import type { BrowseTab, Outfit } from '../outfitTypes'
import { wardrobeRequest } from '../wardrobeApi'
import { fetchFeed, type FeedPage } from '../communityApi'
import { defaults, filterLocal, searchInspiration } from '../discovery'
import { inChannel, rankLooks, type Context, type Taste } from '../lookRanking'
import InspirationTools from './InspirationTools.vue'
import DiscoveryFilters from './DiscoveryFilters.vue'
import CreatorProfile from './CreatorProfile.vue'
import ReportContent from './ReportContent.vue'
import PostComments from './PostComments.vue'
import LookCard from './LookCard.vue'
import LookDetail from './LookDetail.vue'
import PostReactions from './PostReactions.vue'

const props = defineProps<{
  ranking: Context
  linked?: Outfit
  paused: boolean
  first?: FeedPage
  user: AuthUser | null
  mine: Outfit[]
  posts: Outfit[]
  community: Outfit[]
  favorites: number[]
  likes: number[]
  error: string
}>()
const emit = defineEmits<{
  taste: [next: Taste]
  recreate: [post: Outfit]
  consumed: []
  cache: [posts: Outfit[]]
  reaction: [post: Outfit, kind: 'like' | 'favorite', enabled: boolean]
  edit: [post: Outfit]; create: []; login: []; refresh: []; reload: []; open: [outfit: Outfit]; message: [message: string]
}>()
const tab = defineModel<BrowseTab>('tab', { required: true })
const search = defineModel<string>('search', { required: true })
const authorId = defineModel<number>('authorId')
const busy = ref(false)
const failure = ref('')
const filters = ref(defaults())
const detail = ref<Outfit>()
watch(() => props.linked, post => {
  if (post) {
    filters.value = defaults()
    detail.value = post
    emit('consumed')
  }
}, { immediate: true })
const socialVersion = ref(0)
let previous: { filters: ReturnType<typeof defaults>; search: string } | undefined
const rows = ref<Outfit[]>([])
const total = ref(0)
const loading = ref(false)
const hasMore = ref(false)
const sentinel = ref<HTMLElement>()
const loadError = ref('')
const local = computed(() => !authorId.value && (tab.value === 'mine' || tab.value === 'posts'))
const following = computed(() => !authorId.value && tab.value === 'following')
const locked = computed(() => !props.user && !authorId.value && ['posts', 'favorites', 'following'].includes(tab.value))
const showInspiration = ref(true)
const discover = computed(() => tab.value === 'community' && !authorId.value)
const personal = ref(true)
const cut = ref('')
const channel = ref('')
// Keep a stable order during detail/compare and infinite scroll. Apply views on the next visit.
const sessionViews = ref(props.ranking.taste.views)
const context = computed(() => ({...props.ranking, season:filters.value.season || props.ranking.season,
  taste:{...props.ranking.taste,views:sessionViews.value}}))
function remember(post:Outfit) {
  if (!post.style || !discover.value) return
  const taste = props.ranking.taste
  emit('taste', {...taste,views:[post.style,...taste.views].slice(0,20)})
}
function updateTaste(taste:Taste) {
  sessionViews.value = taste.views
  personal.value = true
  filters.value.sort = 'latest'
  emit('taste',taste)
}

const examples = computed(() => {
  if (tab.value !== 'community' || authorId.value || loading.value || hasMore.value) return []
  const results = searchInspiration(props.community.filter(post => post.demo), search.value.replace(/^#/, ''), filters.value)
    .filter(p => (!cut.value || p.cut === cut.value) &&
      inChannel(p,channel.value))
  return personal.value ? rankLooks(results,context.value) : results
})
const tabs = computed(() => [
  { id: 'community', title: '社区穿搭', count: props.first?.total || undefined, empty: '还没有公开穿搭。' },
  { id: 'following', title: '关注动态', count: undefined, empty: '这里还没有动态，关注作者后就能看到他们的公开穿搭。' },
  { id: 'mine', title: '我的穿搭', count: props.mine.length, empty: '先在衣橱中保存一套穿搭。' },
  { id: 'posts', title: '我的发布', count: props.posts.length, empty: '发布后，穿搭就会显示在这里。' },
  { id: 'favorites', title: '我的收藏', count: props.favorites.length, empty: '收藏喜欢的穿搭后在这里查看。' },
] as const)
const current = computed(() => tabs.value.find(t => t.id === tab.value)!)

const visible = computed(() => {
  if (local.value) return filterLocal(tab.value === 'mine' ? props.mine : props.posts, search.value, filters.value)
  const feed = tab.value === 'favorites' && !authorId.value
    ? rows.value.filter(p => props.favorites.includes(p.serverId!)) : rows.value
  if (!personal.value || !discover.value) return feed
  const ranked:Outfit[]=[]
  for(let i=0;i<feed.length;i+=20) ranked.push(...rankLooks(feed.slice(i,i+20),context.value))
  return ranked
})
const saved = (post: Outfit) => props.mine.some(o => o.serverId === post.serverId)
const active = (post: Outfit, kind: 'like' | 'favorite') =>
  (kind === 'like' ? props.likes : props.favorites).includes(post.serverId!)
const hasFilters = computed(() => !!(search.value.trim() || filters.value.style || filters.value.season || filters.value.category || filters.value.color))
const unfiltered = computed(() => !authorId.value && tab.value === 'community' && !search.value.trim()
  && JSON.stringify(filters.value) === JSON.stringify(defaults()))
let request: AbortController | undefined
let cursor: Outfit | undefined
function accept(page: FeedPage) {
  const ids = new Set(rows.value.map(p => p.id))
  rows.value.push(...page.items.filter(p => !ids.has(p.id)))
  const last = page.items.at(-1)
  cursor = last ? { ...last } : undefined
  total.value = page.total
  hasMore.value = page.hasMore
  if (page !== props.first) emit('cache', page.items)
}
async function load() {
  if (local.value || locked.value) return
  const controller = new AbortController()
  request = controller
  loading.value = true
  loadError.value = ''
  try {
    const page = await fetchFeed(filters.value, search.value.trim(), authorId.value,
      tab.value === 'favorites' && !authorId.value, cursor, controller.signal, following.value)
    if (!controller.signal.aborted) accept(page)
  } catch {
    if (!controller.signal.aborted) loadError.value = '加载穿搭失败，请重试。'
  } finally {
    if (!controller.signal.aborted) loading.value = false
  }
}
watch([tab, authorId, search, () => following.value ? socialVersion.value : 0, () => JSON.stringify(filters.value), () => props.first], (_, __, cleanup) => {
  request?.abort()
  rows.value = []
  cursor = undefined
  hasMore.value = loading.value = false
  loadError.value = ''
  if (local.value || locked.value) return
  if (unfiltered.value && props.first) return accept(props.first)
  loading.value = true
  const timer = window.setTimeout(load, search.value ? 220 : 0)
  cleanup(() => window.clearTimeout(timer))
}, { deep: false, immediate: true })
watch([sentinel, () => props.paused, loading, hasMore, loadError], (_, __, cleanup) => {
  if (!sentinel.value || props.paused || !hasMore.value || loading.value || loadError.value) return
  const observer = new IntersectionObserver(entries => {
    if (entries[0]?.isIntersecting && !loading.value && hasMore.value) void load()
  }, { rootMargin: '160px' })
  observer.observe(sentinel.value)
  cleanup(() => observer.disconnect())
}, { flush: 'post' })
onBeforeUnmount(() => request?.abort())
function byTag(value: string) {
  detail.value = undefined
  switchTab('community')
  showInspiration.value = true
  search.value = value
  void nextTick(() => window.scrollTo(0, 0))
}
function open(post: Outfit) {
  remember(post)
  if (tab.value === 'mine' && !authorId.value) emit('edit', post)
  else detail.value = post
}
function leaveAuthor() {
  filters.value = previous?.filters ?? defaults()
  search.value = previous?.search ?? ''
  authorId.value = undefined
  previous = undefined
}
function switchTab(id: BrowseTab) {
  cut.value = channel.value = ''
  sessionViews.value = props.ranking.taste.views
  previous = undefined
  personal.value = true
  filters.value = defaults()
  tab.value = id
  search.value = ''
  authorId.value = undefined
}
function visit(id?: number) {
  if (!id) return
  detail.value = undefined
  if (!authorId.value) previous = { filters: { ...filters.value }, search: search.value }
  filters.value = defaults()
  authorId.value = id
  search.value = ''
  window.scrollTo(0, 0)
}
async function change(post: Outfit, suffix: string, method: string, body?: unknown, message?: string) {
  if (!props.user) { detail.value = undefined; return emit('login') }
  if (busy.value || !post.serverId) return
  busy.value = true
  failure.value = ''
  try {
    await wardrobeRequest(props.user.id, 'community/outfits/' + post.serverId + suffix, method, body)
    if (suffix.startsWith('/reactions/')) {
      if (authorId.value && suffix.endsWith('/like')) socialVersion.value++
      emit('reaction', post, suffix.endsWith('/like') ? 'like' : 'favorite', method === 'PUT')
    } else if (suffix === '/save' || !suffix && method === 'DELETE') emit('reload')
    else emit('refresh')
    if (message) emit('message', message)
  } catch (error) {
    failure.value = error instanceof Error ? error.message : '操作失败，请重试'
    emit('message', failure.value)
  } finally { busy.value = false }
}
function react(post: Outfit, kind: 'like' | 'favorite') {
  void change(post, '/reactions/' + kind, active(post, kind) ? 'DELETE' : 'PUT')
}
function toggleVisibility(post: Outfit) {
  const text = post.withdrawn ? '重新公开这套穿搭及图片？' : '撤回后仅你可在「我的发布」查看，稍后可重新发布。确认撤回？'
  if (window.confirm(text)) void change(post, '/visibility', 'PUT', { withdrawn: !post.withdrawn }, post.withdrawn ? '已重新发布' : '已撤回')
}
function remove(post: Outfit) {
  const note = saved(post) ? '私人穿搭会保留。' : '你没有关联的私人副本，建议先保存到我的穿搭。'
  if (window.confirm('永久删除发布《' + post.title + '》和相关评论、回复、点赞、收藏？' + note))
    void change(post, '', 'DELETE', undefined, '已删除社区发布')
}
</script>

<template>
  <div class="eyebrow">STYLE COMMUNITY · 整套穿搭</div>
  <template v-if="authorId">
    <button class="compare-back" type="button" @click="leaveAuthor">← 返回{{ current.title }}</button>
    <CreatorProfile :key="authorId + '-' + socialVersion" mode="page" :author-id="authorId"
      :viewer="user?.id" @login="emit('login')" />
    <span v-if="!loading && !loadError">{{ total }} 套匹配穿搭</span>
  </template>
  <div v-else class="page-heading plaza-heading">
    <div><h1>穿搭广场<span class="heading-spark">✳</span></h1></div>
    <button class="outline-button" type="button" @click="emit('create')">＋ 发布穿搭</button>
  </div>
  <div class="browse-toolbar" :class="{ refinable: !locked && !local }">
    <div v-if="!authorId" class="browse-tabs" aria-label="穿搭分类">
      <button v-for="entry in tabs" :key="entry.id" type="button" :aria-pressed="tab === entry.id"
        :class="{ active: tab === entry.id }" @click="switchTab(entry.id)">
        {{ entry.title }} <span v-if="entry.count !== undefined">{{ entry.count }}</span>
      </button>
    </div>
    <label class="search-box browse-search"><span>⌕</span><input v-model="search" maxlength="100" placeholder="搜早八、实习、夏季通勤…" aria-label="搜索穿搭关键词" /></label>
  </div>
  <DiscoveryFilters v-if="!locked && !local" v-model="filters" :recommended="discover" v-model:personalized="personal" />
  <p v-if="error" class="inline-notice" role="alert">{{ error }} <button type="button" @click="emit('refresh')">重试</button></p>
  <p v-if="tab === 'posts' && !authorId" class="browse-help">这里包含以前发布的穿搭。编辑只影响社区内容，撤回后可重新发布。</p>
  <div v-if="locked" class="empty-state"><h3>登录后查看{{ current.title }}</h3><button class="outline-button" @click="emit('login')">登录 / 注册</button></div>
  <div v-else-if="visible.length" class="waterfall">
    <LookCard v-for="post in visible" :key="post.id" :post="post" :personal="tab === 'mine' && !authorId"
      :avatar="post.authorAvatarUrl || (post.demo || post.ownerId ? null : user?.avatarUrl)" @open="open(post)" @author="visit(post.ownerId)">
      <template #reactions>
        <PostReactions v-if="post.ownerId && !post.withdrawn && (tab !== 'posts' || authorId)"
          :liked="active(post,'like')" :favorite="active(post,'favorite')" :count="post.likes ?? 0"
          :busy="busy" @react="react(post, $event)" />
      </template>
      <div v-if="tab === 'posts' && !authorId" class="post-actions">
        <button :disabled="busy || saved(post)" @click="change(post, '/save', 'POST', undefined, '已保存到我的穿搭')">{{ saved(post) ? '已保存' : '保存到我的穿搭' }}</button>
        <button :disabled="busy" @click="emit('edit', post)">编辑</button>
        <span v-if="post.moderation" role="status">已下架 · {{ post.moderation }}</span>
        <button v-else :disabled="busy" @click="toggleVisibility(post)">{{ post.withdrawn ? '重新发布' : '撤回' }}</button>
        <button class="danger" :disabled="busy" @click="remove(post)">删除</button>
      </div>
    </LookCard>
  </div>
  <div v-else-if="!loading && !loadError && !examples.length && !cut && !channel" class="empty-state">
    <h3>{{ hasFilters ? '没有找到匹配的穿搭' : authorId ? '这位作者还没有公开穿搭。' : current.empty }}</h3>
    <button v-if="following && !hasFilters"
      class="text-button" @click="switchTab('community')">发现穿搭 →</button>
    <button v-else-if="hasFilters" class="text-button" @click="filters = defaults(); search = ''">重置筛选</button>
  </div>
  <div v-if="!local && !locked" ref="sentinel" class="feed-end" role="status">
    <span v-if="loading">加载中…</span>
    <button v-else-if="loadError || hasMore" class="text-button" @click="load">{{ loadError || '加载更多' }}</button>
  </div>
  <section v-if="discover && !loading && !hasMore && (examples.length || cut || channel)" class="inspiration">
    <button type="button" class="inspiration-head" :aria-expanded="showInspiration"
      @click="showInspiration = !showInspiration">
      <strong>穿搭灵感</strong><span>{{ examples.length }} 套示例</span>
      <span>{{ showInspiration ? '收起 −' : '展开 +' }}</span>
    </button>
    <InspirationTools v-if="showInspiration" v-model:cut="cut" v-model:channel="channel"
      :samples="community" :photos="community.some(p => p.demo && p.imageUrl)" :taste="ranking.taste" @save="updateTaste" />
    <p v-if="showInspiration && !examples.length" class="browse-help">暂无符合条件的灵感。
      <button class="text-button" @click="cut = channel = search = ''; filters = defaults()">重置筛选</button>
    </p>
    <div v-if="showInspiration && examples.length" class="waterfall curated">
      <LookCard v-for="post in examples" curated :key="post.id" :post="post" :personal="false" @open="open(post)" />
    </div>
  </section>
  <LookDetail v-if="detail && !paused" :post="detail" @close="detail = undefined" @author="visit(detail.ownerId)"
    @tag="byTag" @compare="emit('cache', [detail]); emit('open', detail)">
    <template #follow>
      <CreatorProfile v-if="detail.ownerId && detail.ownerId !== user?.id" :author-id="detail.ownerId"
        :viewer="user?.id" mode="detail" @changed="socialVersion++" @login="detail = undefined; emit('login')" />
    </template>
    <template #recreate>
      <button v-if="!detail.withdrawn" type="button" class="outline-button remake"
        @click="emit('cache', [detail]); emit('recreate', detail)">{{ detail.garments.length ? (user?'用我的衣橱搭同款':'用演示衣橱试搭') : '仅有照片 · 手动搭同款' }} →</button>
    </template>
    <template #comments>
      <ReportContent v-if="user && detail.serverId && detail.ownerId && detail.ownerId !== user.id && !detail.withdrawn"
        :user-id="user.id" :post-id="detail.serverId" />
      <PostComments v-if="detail.serverId && detail.ownerId && !detail.withdrawn" :key="detail.serverId"
        @visit="visit" :post-id="detail.serverId" :owner-id="detail.ownerId" :user-id="user?.id"
        @login="detail = undefined; emit('login')" />
    </template>
    <PostReactions v-if="detail.ownerId && !detail.withdrawn" full :liked="active(detail,'like')"
      :favorite="active(detail,'favorite')" :count="detail.likes ?? 0" :busy="busy" @react="react(detail, $event)" />
    <span v-if="failure" role="alert">{{ failure }}</span>
  </LookDetail>
</template>

<style scoped>
.inspiration { margin-top: 14px; }
.inspiration-head { display: flex; gap: 10px; width: 100%; align-items: center; min-height: 44px; text-align: left; }
.inspiration-head strong { border-left: 4px solid var(--accent); padding-left: 10px; font-size: 19px; line-height: 1.1; }
.inspiration-head span { font-size: 13px; color: var(--muted); }
.inspiration-head span:last-child { margin-left: auto; color: var(--ink); }
.inspiration .waterfall { margin-top: 8px; }
.remake { width: 100%; margin-top: 16px; }
.waterfall {
  display: grid;
  grid-template-columns: repeat(4,minmax(0,1fr));
  grid-auto-rows: 4px;
  column-gap: 18px;
  margin-top: 18px;
}
.waterfall.curated { grid-auto-rows: auto; row-gap: 24px; }
@media(min-width:1281px) { .curated { grid-template-columns: repeat(3,minmax(0,1fr)); } }
.feed-end { text-align: center; font-size: 12px; }
@media(max-width:1280px) { .waterfall { grid-template-columns: repeat(3,minmax(0,1fr)); } }
@media(max-width:1024px) { .waterfall { grid-template-columns: repeat(2,minmax(0,1fr)); gap: 0 12px; } }
@media(max-width:620px) {
  .browse-toolbar { margin-top: 0; gap: 6px; }
  .browse-toolbar.refinable .browse-search { flex: none; width: calc(100% - 75px); min-width: 0; }
  .inspiration { margin-top: 6px; }
  .inspiration-head { min-height: 36px; }
  .inspiration-head strong { font-size:16px; }
  .browse-tabs { display:flex; flex-wrap:nowrap; overflow-x:auto; gap:14px; scrollbar-width:none; }
  .browse-tabs button { flex:none; border:0; border-bottom:2px solid transparent; background:transparent; }
  .browse-tabs button.active { background:transparent; color:var(--ink); font-weight:bold; border-color:var(--accent); }
  .browse-tabs button { padding: 7px 2px; }

  .browse-tabs span { display: none; }
}
@media(max-width:520px) {
  .waterfall { column-gap: 9px; }
  .post-actions { padding: 6px; gap: 4px 8px; }
  .post-actions button { font-size: 11px; min-height: 28px; }
}
</style>
