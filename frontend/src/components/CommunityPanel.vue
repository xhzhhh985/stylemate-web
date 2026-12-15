<script setup lang="ts">
import { computed, ref } from 'vue'
import type { AuthUser } from '../authApi'
import type { BrowseTab, Outfit } from '../outfitTypes'
import { wardrobeRequest } from '../wardrobeApi'
import { searchOutfits } from '../outfitBrowse'
import GarmentArt from './GarmentArt.vue'

const props = defineProps<{
  user: AuthUser | null
  mine: Outfit[]
  posts: Outfit[]
  community: Outfit[]
  favorites: number[]
  likes: number[]
  error: string
}>()
const emit = defineEmits<{
  create: []; login: []; refresh: []; reload: []; open: [outfit: Outfit]; message: [message: string]
}>()
const tab = defineModel<BrowseTab>('tab', { required: true })
const search = defineModel<string>('search', { required: true })
const authorId = defineModel<number>('authorId')
const busy = ref(false)
const editing = ref<Outfit>()
const failure = ref('')
const tabs = computed(() => [
  { id: 'community', title: '社区穿搭', entries: props.community, empty: '还没有公开穿搭。' },
  { id: 'mine', title: '我的穿搭', entries: props.mine, empty: '在衣橱里保存一套搭配，或从我的发布中找回旧穿搭。' },
  { id: 'posts', title: '我的发布', entries: props.posts, empty: '主动发布后，穿搭就会显示在这里。' },
  { id: 'favorites', title: '我的收藏', entries: props.community.filter(p => p.serverId && props.favorites.includes(p.serverId)), empty: '在社区点击「收藏」，方便下次找到喜欢的穿搭。' },
] as const)
const current = computed(() => tabs.value.find(t => t.id === tab.value)!)
const authorPosts = computed(() => props.community.filter(p => p.ownerId === authorId.value))
const author = computed(() => authorId.value ? authorPosts.value[0] : undefined)
const visible = computed(() => searchOutfits(authorId.value ? authorPosts.value : current.value.entries, search.value))
const locked = computed(() => !props.user && (tab.value === 'posts' || tab.value === 'favorites'))
const saved = (post: Outfit) => props.mine.some(o => o.serverId === post.serverId)
const active = (post: Outfit, kind: 'like' | 'favorite') =>
  (kind === 'like' ? props.likes : props.favorites).includes(post.serverId!)

function switchTab(id: BrowseTab) {
  tab.value = id
  search.value = ''
  authorId.value = undefined
}
function visit(post: Outfit) {
  if (!post.ownerId) return
  authorId.value = post.ownerId
  search.value = ''
  window.scrollTo(0, 0)
}
async function change(post: Outfit, suffix: string, method: string, body?: unknown, message?: string) {
  if (!props.user) return emit('login')
  if (busy.value || !post.serverId) return
  busy.value = true
  failure.value = ''
  try {
    await wardrobeRequest(props.user.id, 'community/outfits/' + post.serverId + suffix, method, body)
    editing.value = undefined
    if (suffix === '/save' || !suffix && method === 'DELETE') emit('reload')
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
  if (window.confirm('永久删除发布《' + post.title + '》和相关点赞、收藏？' + note))
    void change(post, '', 'DELETE', undefined, '已删除社区发布')
}
function submitEdit() {
  const post = editing.value
  if (!post) return
  const { title, scene, color, style, description, season } = post
  void change(post, '', 'PATCH', { title, scene, color, style, description, season }, '发布内容已更新')
}
</script>

<template>
  <div class="eyebrow">STYLE COMMUNITY · 整套穿搭</div>
  <template v-if="authorId">
    <button class="compare-back" type="button" @click="authorId = undefined">← 返回{{ current.title }}</button>
    <div class="page-heading">
      <div class="author-heading">
        <span class="profile-avatar"><img v-if="author?.authorAvatarUrl" :src="author.authorAvatarUrl" alt="" /><span v-else>{{ author?.author[0] }}</span></span>
        <div><h1>{{ author?.author ?? '作者主页' }}</h1><p>创作者 #{{ authorId }} · {{ authorPosts.length }} 套公开穿搭</p></div>
      </div>
    </div>
  </template>
  <div v-else class="page-heading">
    <div><h1>穿搭广场<span class="heading-spark">✳</span></h1><p>点击头像浏览作者的公开穿搭，点击搭配图片查看详情和对比。</p></div>
    <button class="outline-button" type="button" @click="emit('create')">＋ 发布穿搭</button>
  </div>
  <div class="browse-toolbar">
    <div v-if="!authorId" class="browse-tabs" aria-label="穿搭分类">
      <button v-for="entry in tabs" :key="entry.id" type="button" :aria-pressed="tab === entry.id"
        :class="{ active: tab === entry.id }" @click="switchTab(entry.id)">
        {{ entry.title }} <span>{{ entry.entries.length }}</span>
      </button>
    </div>
    <label class="search-box browse-search"><span>⌕</span><input v-model="search" placeholder="搜索名称、作者、颜色或季节" aria-label="搜索穿搭关键词" /></label>
  </div>
  <p v-if="error" class="inline-notice" role="alert">{{ error }} <button type="button" @click="emit('refresh')">重试</button></p>
  <p v-if="tab === 'posts' && !authorId" class="browse-help">这里包含以前发布的穿搭。编辑只影响社区内容，撤回后可重新发布。</p>
  <div v-if="locked" class="empty-state"><h3>登录后查看{{ current.title }}</h3><button class="outline-button" @click="emit('login')">登录 / 注册</button></div>
  <div v-else-if="visible.length" class="community-grid">
    <article v-for="post in visible" :key="post.id" class="post-card">
      <button class="post-author" type="button" :disabled="!post.ownerId" @click="visit(post)">
        <span class="author-avatar">
          <img v-if="post.authorAvatarUrl || (!post.ownerId && user?.avatarUrl)" :src="post.authorAvatarUrl || user?.avatarUrl || undefined" alt="" />
          <span v-else>{{ post.author[0] }}</span>
        </span>
        <span><strong>{{ post.author }}</strong><small>{{ post.demo ? '示例用户' : post.withdrawn ? '已撤回 · 仅本人可见' : post.ownerId ? '创作者 #' + post.ownerId : '私人穿搭' }}</small></span>
      </button>
      <button class="post-open" type="button" @click="emit('open', post)">
        <div class="post-outfit-images">
          <img v-if="post.imageUrl" class="outfit-cover-photo" :src="post.imageUrl" :alt="post.title" />
          <template v-else>
            <div v-for="item in post.garments.slice(0, 3)" :key="item.id" :style="{ background: item.surface }">
              <img v-if="item.imageUrl" class="garment-photo" :src="item.imageUrl" :alt="item.name" />
              <GarmentArt v-else :category="item.category" :color="item.tone" compact />
            </div>
          </template>
        </div>
        <div class="post-body">
          <h2>{{ post.title }}</h2><p>{{ post.description || '打开查看整套穿搭与衣物标签。' }}</p>
          <div class="post-tags"><span># {{ post.scene }}</span><span># {{ post.season }}</span><span v-if="post.color"># {{ post.color }}</span></div>
          <span class="outfit-link">查看完整穿搭 →</span>
        </div>
      </button>
      <div v-if="tab === 'posts' && !authorId" class="post-actions">
        <button :disabled="busy || saved(post)" @click="change(post, '/save', 'POST', undefined, '已保存到我的穿搭')">{{ saved(post) ? '已保存' : '保存到我的穿搭' }}</button>
        <button :disabled="busy" @click="editing = { ...post }; failure = ''">编辑</button>
        <button :disabled="busy" @click="toggleVisibility(post)">{{ post.withdrawn ? '重新发布' : '撤回' }}</button>
        <button class="danger" :disabled="busy" @click="remove(post)">删除</button>
      </div>
      <div v-else-if="post.ownerId" class="post-actions">
        <button :disabled="busy" :aria-pressed="active(post, 'like')" @click="react(post, 'like')">
          {{ active(post, 'like') ? '♥ 已赞' : '♡ 点赞' }} {{ post.likes }}
        </button>
        <button :disabled="busy" :aria-pressed="active(post, 'favorite')" @click="react(post, 'favorite')">
          {{ active(post, 'favorite') ? '★ 已收藏' : '☆ 收藏' }}
        </button>
      </div>
    </article>
  </div>
  <div v-else class="empty-state"><h3>{{ search.trim() ? '没有找到相关穿搭' : authorId ? '暂无公开穿搭' : current.empty }}</h3></div>
  <div v-if="editing" class="modal-backdrop">
    <form class="modal" role="dialog" aria-label="编辑发布" @submit.prevent="submitEdit">
      <div class="modal-head"><h2>编辑发布</h2><button type="button" class="close-button" :disabled="busy" @click="editing = undefined">×</button></div>
      <p class="modal-note">仅更新这条发布的文字和标签，保留原图片、单品和私人穿搭。</p>
      <div class="form-grid">
        <label class="full">穿搭名称<input v-model="editing.title" maxlength="50" required /></label>
        <label>场景<input v-model="editing.scene" maxlength="30" required /></label>
        <label>季节<select v-model="editing.season"><option v-for="s in ['春','夏','秋','冬','四季']" :key="s">{{ s }}</option></select></label>
        <label>主色调<input v-model="editing.color" maxlength="20" /></label>
        <label>风格<input v-model="editing.style" maxlength="30" /></label>
        <label class="full">说明<textarea v-model="editing.description" maxlength="300"></textarea></label>
      </div>
      <p v-if="failure" class="auth-error" role="alert">{{ failure }}</p>
      <button class="primary-button modal-submit" :disabled="busy">保存修改</button>
    </form>
  </div>
</template>
