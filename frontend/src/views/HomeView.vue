<script setup lang="ts">
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import TrialShelf from '../components/TrialShelf.vue'
import IdentifyPhoto from '../components/IdentifyPhoto.vue'
import OutfitEditor from '../components/OutfitEditor.vue'
import { recreate } from '../recreate'
import AdminPanel from '../components/AdminPanel.vue'
import InteractionInbox from '../components/InteractionInbox.vue'
import CreatorProfile from '../components/CreatorProfile.vue'
import CommunityPanel from '../components/CommunityPanel.vue'
import type { Category, Garment, Outfit, BrowseTab, LookDraft } from '../outfitTypes'
import GarmentArt from '../components/GarmentArt.vue'
import ClosetBrowser from '../components/ClosetBrowser.vue'
import { categories as kinds } from '../closet'
import { localGoal, describeGoal, needsConfirmation, type Goal } from '../styleIntent'
import { parseTextTarget } from '../matchRules'
import { comparisonCandidates, filterComparisonCandidates, publishedOutfits } from '../outfitBrowse'
import { AuthApiError, getMe, login, logout, register, removeAvatar, updateNickname, uploadAvatar, type AuthUser } from '../authApi'
import { fetchFeed, fromCommunityPost, listCommunityPosts, type CommunityPost, type FeedPage } from '../communityApi'
import { recommendProduct, recommendFromWardrobe, recommendFromWardrobeSelection, wardrobeSelectionIssue } from '../wardrobeRecommendations'
import { demoItems, demoOutfits } from '../demoData'
import { wardrobeRequest } from '../wardrobeApi'
import { legacyData, outfitsKey, loadWardrobe, wardrobeKey } from '../wardrobeStorage'

type Page = 'home' | 'wardrobe' | 'match' | 'community' | 'profile' | 'compare' | 'admin'
type Mode = 'item' | 'text' | 'photo'

function initialItems(scope = 'guest'): Garment[] {
  try { return loadWardrobe(scope, localStorage) }
  catch { return scope === 'guest' ? demoItems : [] }
}

function initialOutfits(scope = 'guest'): Outfit[] {
  try {
    const saved = localStorage.getItem(outfitsKey(scope))
    return saved ? (JSON.parse(saved) as Outfit[]) : []
  } catch {
    return []
  }
}

function initialDisplayName(): string {
  try { return localStorage.getItem('stylemate-demo-display-name')?.trim() || '演示访客' }
  catch { return '演示访客' }
}

const page = ref<Page>('home')
const authUser = ref<AuthUser | null>(null)
const authLoading = ref(true)
const authOffline = ref(false)
const showAuth = ref(false)
const authMode = ref<'login' | 'register'>('login')
const authPending = ref(false)
const avatarPending = ref(false)
const authError = ref('')
const authForm = ref({ username: '', password: '', nickname: '', confirmPassword: '' })
const items = ref<Garment[]>([])
const savedOutfits = ref<Outfit[]>([])
const remoteOutfits = ref<Outfit[]>([])
const firstPage = ref<FeedPage>()
const communityScroll = ref(0)
function cachePosts(posts: Outfit[]) {
  const merged = new Map(remoteOutfits.value.map(post => [post.id, post]))
  for (const post of posts) merged.set(post.id, post)
  remoteOutfits.value = [...merged.values()]
}
function updateReaction(post: Outfit, kind: 'like' | 'favorite', enabled: boolean) {
  const ids = kind === 'like' ? liked : favorites
  const id = post.serverId!
  ids.value = enabled ? [...ids.value, id] : ids.value.filter(key => key !== id)
  if (kind === 'like') {
    const count = Math.max(0, (post.likes ?? 0) + (enabled ? 1 : -1))
    for (const row of [post, ...remoteOutfits.value, ...ownPosts.value, ...(firstPage.value?.items ?? [])]) {
      if (row.serverId === id) row.likes = count
    }
  }
}
const communityError = ref('')
const publishingId = ref<number | null>(null)
const displayName = ref(initialDisplayName())
const nameDraft = ref(displayName.value)
const browseTab = ref<BrowseTab>('community')
const authorId = ref<number>()
const inboxPost = ref<Outfit>()
function showLinkedPost(post: Outfit) {
  openCollection('community')
  cachePosts([post])
  inboxPost.value = post
}
const ownPosts = ref<Outfit[]>([])
const favorites = ref<number[]>([])
const communitySearch = ref('')
const compareBaseId = ref<number | null>(null)
const compareCandidateId = ref(0)
const compareMode = ref<'existing' | 'custom'>('existing')
const customItemIds = ref<number[]>([])
const customTitle = ref('即时组合')
const compareSource = ref<'all' | 'mine' | 'community' | 'generated'>('all')
const compareSources: { value: 'all' | 'mine' | 'community' | 'generated'; label: string }[] = [
  { value: 'all', label: '全部' }, { value: 'mine', label: '我的' },
  { value: 'community', label: '社区' }, { value: 'generated', label: '自动组合' },
]
const compareSeason = ref('全部')
const compareGarmentCategory = ref('全部')
const compareQuery = ref('')
const compareReturnPage = ref<Page>('community')
const showAdd = ref(false)
const showAddOutfit = ref(false)
const toast = ref('')
const mode = ref<Mode>('item')
const selectedMatchIds = ref<number[]>([])
const query = ref('')
const photoCategory = ref<Category>('上衣')
const photoColor = ref('绿')
const photoSeason = ref('春')
const photoName = ref('')
const photoImage = ref('')
const photoBlocked = ref(false)
const photoStyle = ref('休闲')
const photoUse = ref<'try'|'similar'>('try')
const product = computed<Garment>(()=>({
  id:0, name:photoName.value.trim(), category:photoCategory.value, style:photoStyle.value,
  season:photoSeason.value, color:photoColor.value, tone:colorTones[photoColor.value] || '#777777',
  surface:'#eee9df',imageUrl:photoImage.value,
}))
const trial = computed(()=>mode.value==='photo' && photoUse.value==='try')
let photoTicket = 0
let selectionKey = ''
const savedTrials = ref<string[]>([])
const trialKey = (outfit:Outfit) => outfit.garments.map(i=>i.id).sort().join(',')
watch([photoImage,photoCategory,photoColor,photoStyle,photoName,photoSeason],()=>{
  selectionKey = photoImage.value ? crypto.randomUUID() : ''
  savedTrials.value = []
})
function saveTrial(outfit:Outfit){
  const uid = authUser.value?.id
  if (!uid) return openAuth('login')
  const token = selectionKey
  void save(async()=>{
    await wardrobeRequest(uid,'try-on/drafts','POST',{
      token,product:product.value,title:outfit.title.replace('未购 · ','').slice(0,50),
      itemIds:outfit.garments.filter(g=>g.id!==0).map(g=>g.id)
    })
    if (uid===authUser.value?.id && token===selectionKey) {
      savedTrials.value.push(trialKey(outfit))
      notify('已保存到我的衣橱 · 私人试搭草稿')
    }
  })
}
function applyPhoto(fields: Partial<Garment>) {
  if (fields.name) photoName.value = fields.name
  if (fields.category) photoCategory.value = fields.category
  if (fields.color) photoColor.value = fields.color
  if (fields.season) photoSeason.value = fields.season
  if (fields.style) photoStyle.value = fields.style
  resultVisible.value = false
}

const resultVisible = ref(false)
const matchError = ref('')
const liked = ref<number[]>([])
const emptyItem = () => ({ name: '', category: '上衣' as Category, color: '绿', season: '春', style: '休闲', imageUrl: '' })
const form = ref(emptyItem())
const publishByDefault = ref(false)
const editingItem = ref<number>()
const editingLook = ref<Outfit>()
const seed = ref<Outfit>()
const inspiration = ref<ReturnType<typeof recreate>>()
const previewLook = ref<Outfit>()
const linkedPost = computed(() => ownPosts.value.find(p => p.serverId === editingLook.value?.serverId))
const pending = ref(false)
const loadingWardrobe = ref(false)
const syncError = ref('')
const saveError = ref('')
const legacy = ref<ReturnType<typeof legacyData>>(null)

function closeItem() {
  showAdd.value = false
  editingItem.value = undefined
  form.value = emptyItem()
  saveError.value = ''
}

function closeLook() {
  seed.value = undefined
  showAddOutfit.value = false
  editingLook.value = undefined
  previewLook.value = undefined
  publishByDefault.value = false
  saveError.value = ''
}

async function loadPrivate(userId: number) {
  loadingWardrobe.value = true
  syncError.value = ''
  try {
    const [garments, looks] = await Promise.all([
      wardrobeRequest<Garment[]>(userId, 'garments'),
      wardrobeRequest<Outfit[]>(userId, 'outfits'),
    ])
    if (authUser.value?.id !== userId) return
    items.value = garments
    savedOutfits.value = looks
  } catch (error) {
    if (authUser.value?.id === userId) syncError.value = '衣橱加载失败。' + String(error)
  } finally {
    if (authUser.value?.id === userId) loadingWardrobe.value = false
  }
}

async function useAccount(user: AuthUser | null) {
  closeItem()
  closeLook()
  items.value = user ? [] : initialItems()
  savedOutfits.value = user ? [] : initialOutfits()
  legacy.value = null
  syncError.value = ''
  loadingWardrobe.value = false
  selectedMatchIds.value = []
  authUser.value = user
  displayName.value = user?.nickname ?? initialDisplayName()
  nameDraft.value = displayName.value
  resultVisible.value = false
  compareBaseId.value = null
  compareCandidateId.value = 0
  customItemIds.value = []
  compareQuery.value = ''
  customTitle.value = '即时组合'
  matchError.value = ''
  inboxPost.value = undefined
  firstPage.value = undefined
  remoteOutfits.value = []
  ownPosts.value = []
  authorId.value = undefined
  browseTab.value = 'community'
  favorites.value = []
  liked.value = []
  photoTicket++
  photoBlocked.value = false
  photoUse.value = 'try'
  photoCategory.value = '上衣'
  photoColor.value = '绿'
  photoSeason.value = '春'
  photoStyle.value = '休闲'
  photoImage.value = ''
  communitySearch.value = query.value = photoName.value = ''
  if (page.value === 'compare' || page.value === 'admin') page.value = 'home'
  if (user) {
    try { legacy.value = legacyData(user.id, localStorage) }
    catch { notify('无法读取旧版衣橱，本地数据未改动') }
    await loadPrivate(user.id)
  }
}

async function save(action: () => Promise<void>) {
  if (pending.value || authLoading.value || loadingWardrobe.value || publishingId.value !== null) return notify('正在处理上一次操作，请稍后再试')
  pending.value = true
  saveError.value = ''
  try { await action() }
  catch (error) {
    saveError.value = '操作失败，' + (error instanceof Error ? error.message : '请稍后重试')
    notify(saveError.value)
  } finally { pending.value = false }
}

function importOld() {
  const data = legacy.value
  const user = authUser.value
  if (!data || !user || !window.confirm('将本浏览器中的旧衣物、穿搭及照片导入账号 @' + user.username + '？原始数据会保留，不会自动发布。')) return
  void save(async () => {
    const result = await wardrobeRequest<{ imported: number }>(user.id, 'wardrobe/import', 'POST', {
      garments: data.garments, outfits: data.outfits,
    })
    legacy.value = null
    try { localStorage.setItem(data.marker, '1') } catch { /* Server also deduplicates old IDs. */ }
    await loadPrivate(user.id)
    notify('已导入 ' + result.imported + ' 条新记录，原始数据已保留')
  })
}

onMounted(async () => {
  try { await useAccount(await getMe()) }
  catch (error) {
    authOffline.value = !(error instanceof AuthApiError && error.status === 401)
    await useAccount(null)
  }
  finally { authLoading.value = false }
  await refreshCommunity()
})

let refreshSequence = 0
async function refreshCommunity() {
  const sequence = ++refreshSequence
  const user = authUser.value
  try {
    const [posts, library] = await Promise.all([
      fetchFeed(),
      user ? wardrobeRequest<{ posts: CommunityPost[]; likes: number[]; favorites: number[] }>(user.id, 'community/me') : null,
    ])
    if (sequence !== refreshSequence || authUser.value?.id !== user?.id) return
    firstPage.value = posts
    remoteOutfits.value = posts.items
    ownPosts.value = library?.posts.map(fromCommunityPost) ?? []
    liked.value = library?.likes ?? []
    favorites.value = library?.favorites ?? []
    communityError.value = ''
  } catch {
    if (sequence === refreshSequence) communityError.value = '社区内容暂时无法加载，请检查后端服务'
  }
}

function openCollection(tab: BrowseTab, author?: number) {
  browseTab.value = tab
  authorId.value = author
  communitySearch.value = ''
  navigate('community')
}

async function refreshLibrary() {
  if (authUser.value) await loadPrivate(authUser.value.id)
  await refreshCommunity()
}

function openAuth(mode: 'login' | 'register' = 'login') {
  authMode.value = mode
  authError.value = ''
  authForm.value.password = ''
  authForm.value.confirmPassword = ''
  showAuth.value = true
}

async function submitAuth() {
  if (authPending.value) return
  if (authMode.value === 'register' && authForm.value.password !== authForm.value.confirmPassword) {
    authError.value = '两次输入的密码不一致'
    return
  }
  authPending.value = true
  authError.value = ''
  try {
    const user = authMode.value === 'register'
      ? await register(authForm.value.username.trim(), authForm.value.password, authForm.value.nickname.trim())
      : await login(authForm.value.username.trim(), authForm.value.password)
    await useAccount(user)
    await refreshCommunity()
    authOffline.value = false
    showAuth.value = false
    authForm.value.password = ''
    authForm.value.confirmPassword = ''
    notify(`已登录：${user.nickname}`)
  } catch (error) {
    authError.value = error instanceof AuthApiError ? error.message : '无法连接后端，请先启动 FastAPI 服务'
  } finally { authPending.value = false }
}

async function signOut() {
  try {
    await logout()
    await useAccount(null)
    await refreshCommunity()
    notify('已退出登录，当前显示游客的本地演示数据')
  } catch { notify('退出失败，请检查后端是否正在运行') }
}

const navigation: { id: Page; label: string; icon: string }[] = [
  { id: 'home', label: '总览', icon: '⌂' },
  { id: 'wardrobe', label: '我的衣橱', icon: '▦' },
  { id: 'match', label: '智能搭配', icon: '✧' },
  { id: 'community', label: '穿搭社区', icon: '◎' },
  { id: 'profile', label: '我的资料', icon: '◉' },
]
const categories = ['全部', ...kinds]
const colorTones: Record<string, string> = { 白: '#e8dfcb', 黑: '#414849', 绿: '#7ba993', 蓝: '#54758b', 棕: '#a87a59', 灰: '#9da6a3', 红: '#b8746f' }
const selectedMatchItems = computed(() => selectedMatchIds.value.map(id => items.value.find(item => item.id === id)).filter((item): item is Garment => Boolean(item)))
const selectedItem = computed(() => selectedMatchItems.value[0])
type Target = Goal
const recommendationTarget = computed<Target | null>(() => {
  if (confirmed.value) return confirmed.value
  if (mode.value === 'item') return selectedItem.value ?? null
  if (mode.value === 'photo') return photoImage.value && product.value.name ? {
    name:product.value.name,category:photoCategory.value,color:trial.value ? photoColor.value : '',season:photoSeason.value,
  } : null
  return parseTextTarget(query.value, categories.slice(1), items.value.flatMap(item=>[item.name,item.style]))
})

watch(mode, () => { matchError.value = ''; resultVisible.value = false })
watch(query, () => { resultVisible.value = false; matchError.value = '' })

const outfits = computed<Outfit[]>(() => {
  const presets: Outfit[] = (authUser.value ? [] : demoOutfits).flatMap(({ itemIds, ...outfit }) => {
    const garments = itemIds.map(id => demoItems.find(item => item.id === id)).filter((item): item is Garment => Boolean(item))
    return garments.length === itemIds.length ? [{ ...outfit, published: true, demo: true, garments }] : []
  })
  return [...savedOutfits.value, ...remoteOutfits.value, ...presets]
})
const generatedOutfits = computed<Outfit[]>(() => {
  const target = recommendationTarget.value
  if (!target || !confirmed.value) return []
  const anchorId = trial.value ? 0 : mode.value === 'item' ? selectedItem.value?.id : undefined
  const looks = mode.value === 'item'
    ? recommendFromWardrobeSelection(items.value, selectedMatchIds.value)
    : mode.value === 'photo'
      ? recommendProduct(items.value,product.value,trial.value)
      : recommendFromWardrobe(items.value, {...target,styleFilter:target.style})
  return looks.map((look, index) => {
    const anchor = look.garments.find(item => item.id === anchorId) ?? look.garments.find(item =>
      (!target.category || item.category === target.category) && (!target.color || item.color === target.color),
    ) ?? look.garments[0]!
    return {
      id: -10_000_000_000 - index,
      title: `${trial.value ? '未购 · ':''}${anchor.name}搭配 ${index + 1}`,
      scene: target.scene || '日常',
      season: target.season || (anchor.season === '四季' ? look.garments.find(item => item.season !== '四季')?.season ?? '四季' : anchor.season),
      color: anchor.color,
      style: anchor.style,
      description: look.garments.map(g=>g.color+'色'+g.category).join(' · ')+'，季节相容。',
      author: authUser.value?.nickname ?? '我的衣橱',
      garments: look.garments,
      published: false,
      generated: true,
    }
  })
})
const displayOutfits = computed(() => [...sorted.value, ...outfits.value])
const myOutfits = savedOutfits
const collectionLinks = computed(() => [
  { tab: 'mine', label: '我的穿搭', count: savedOutfits.value.length },
  { tab: 'posts', label: '我的发布', count: ownPosts.value.length },
  { tab: 'favorites', label: '我的收藏', count: favorites.value.length },
] as const)
const communityOutfits = computed(() => publishedOutfits([...remoteOutfits.value, ...outfits.value.filter(outfit => outfit.demo)]))
const compareBase = computed(() => previewLook.value ?? displayOutfits.value.find(outfit => outfit.id === compareBaseId.value)
  ?? ownPosts.value.find(outfit => outfit.id === compareBaseId.value) ?? null)
const compareCandidate = computed(() => displayOutfits.value.find(outfit => outfit.id === compareCandidateId.value) ?? null)
const customItems = computed(() => customItemIds.value.map(id => items.value.find(item => item.id === id)).filter((item): item is Garment => Boolean(item)))
const customOutfit = computed<Outfit | null>(() => {
  if (!customItems.value.length) return null
  const seasons = [...new Set(customItems.value.map(item => item.season).filter(season => season !== '四季'))]
  return {
    id: -20_000_000_000, title: customTitle.value.trim() || '即时组合', scene: '即时组合',
    season: seasons.length === 1 ? seasons[0]! : seasons.length ? '混合' : '四季',
    color: customItems.value[0]?.color, style: customItems.value[0]?.style,
    description: '从当前衣橱临时选择的衣物，只用于这次对比，不会自动保存或发布。',
    author: authUser.value?.nickname ?? displayName.value, garments: customItems.value,
    published: false, generated: true,
  }
})
const compareChoices = computed(() => {
  const base = compareBase.value
  if (!base) return []
  const choices = compareSource.value === 'community' ? communityOutfits.value : displayOutfits.value
  return comparisonCandidates([base, ...choices], base.id)
})
const filteredCompareChoices = computed(() => filterComparisonCandidates(compareChoices.value, myOutfits.value.map(outfit => outfit.id), {
  source: compareSource.value, season: compareSeason.value, garmentCategory: compareGarmentCategory.value, query: compareQuery.value,
}))
// Comparison can reach posts beyond the pages already opened in discovery.
const compareMore = ref(false)
const compareLoading = ref(false)
const compareError = ref(false)
let compareCursor: Outfit | undefined
let compareRequest: AbortController | undefined
async function loadComparisonPage() {
  const controller = new AbortController()
  compareRequest = controller
  compareLoading.value = true
  compareError.value = false
  try {
    const batch = await fetchFeed(undefined, compareQuery.value.trim(), undefined, false, compareCursor, controller.signal)
    if (controller.signal.aborted) return
    cachePosts(batch.items)
    compareCursor = batch.items.at(-1)
    compareMore.value = batch.hasMore
  } catch {
    if (!controller.signal.aborted) compareError.value = true
  } finally {
    if (!controller.signal.aborted) compareLoading.value = false
  }
}
watch([page, compareMode, compareSource, compareQuery], (_, __, cleanup) => {
  compareRequest?.abort()
  compareLoading.value = compareError.value = compareMore.value = false
  if (page.value !== 'compare' || compareMode.value !== 'existing'
    || !['community', 'all'].includes(compareSource.value) || !firstPage.value?.hasMore) return
  compareCursor = compareQuery.value.trim() ? undefined : firstPage.value.items.at(-1)
  compareLoading.value = true
  const timer = window.setTimeout(loadComparisonPage, 220)
  cleanup(() => {
    window.clearTimeout(timer)
    compareRequest?.abort()
  })
})
const comparisonSlots = computed(() => [compareBase.value, compareMode.value === 'custom' ? customOutfit.value : compareCandidate.value])
function seasonLabel(season: string) { return season === '四季' || season === '混合' ? season : `${season}季` }
function toggleCustomItem(id: number) {
  if (customItemIds.value.length >= 12 && !customItemIds.value.includes(id)) return notify('每套最多 12 件，请先移除一件')
  customItemIds.value = customItemIds.value.includes(id) ? customItemIds.value.filter(itemId => itemId !== id) : [...customItemIds.value, id]
}
function startRemake(post: Outfit) {
  if (post.withdrawn) return
  openComparison(post)
  compareMode.value = 'custom'
  const result = recreate(post, items.value)
  inspiration.value = result
  customItemIds.value = result.slots.flatMap(s => s.match ? [s.match.id] : [])
  customTitle.value = ('同款 · ' + post.title).slice(0, 40)
}
function saveCustom() {
  if (!customOutfit.value || !compareBase.value) return
  seed.value = {
    ...customOutfit.value, scene: compareBase.value.scene,
    style: compareBase.value.style ?? customOutfit.value.style,
    season: customOutfit.value.season === '四季' ? compareBase.value.season : customOutfit.value.season,
  }
  showAddOutfit.value = true
}
function openComparison(outfit: Outfit) {
  inspiration.value = undefined
  if (page.value === 'community') communityScroll.value = window.scrollY
  compareReturnPage.value = page.value === 'compare' ? compareReturnPage.value : page.value
  compareBaseId.value = outfit.id
  compareCandidateId.value = 0
  compareMode.value = 'existing'
  customItemIds.value = []
  customTitle.value = '即时组合'
  compareSource.value = 'all'
  compareSeason.value = '全部'
  compareGarmentCategory.value = '全部'
  compareQuery.value = ''
  page.value = 'compare'
  window.scrollTo({ top: 0, behavior: 'smooth' })
}
function compareDraft(draft: LookDraft) {
  const original = editingLook.value
  if (!original) return
  previewLook.value = { ...original, ...draft, title: draft.title.trim() || original.title }
  openComparison(previewLook.value)
}
function returnFromComparison() {
  previewLook.value = undefined
  page.value = compareReturnPage.value
  const scroll = page.value === 'community' ? communityScroll.value : 0
  void nextTick(() => window.scrollTo({ top: scroll, behavior: 'instant' }))
}
async function saveDisplayName() {
  const value = nameDraft.value.trim()
  if (!value) return notify('请填写昵称')
  if (authUser.value) {
    try { authUser.value = await updateNickname(value) }
    catch { return notify('保存昵称失败，请检查后端服务') }
  } else {
    try { localStorage.setItem('stylemate-demo-display-name', value) }
    catch { return notify('浏览器存储空间不足，昵称刷新后可能丢失') }
  }
  displayName.value = value
  if (authUser.value) await refreshCommunity()
  try { updateLooks(savedOutfits.value.map(outfit => ({ ...outfit, author: value }))) }
  catch { return notify("游客穿搭昵称保存失败，请检查浏览器存储空间") }
  notify(authUser.value ? '账号昵称已保存' : '游客昵称已保存在当前浏览器')
}
const confirmed = ref<Goal>()
const proposal = ref<Goal>()
const matching = ref(false)
const rankLabel = ref('本地规则')
const sorted = ref<Outfit[]>([])
const recommendedOutfits = computed(() => sorted.value)
let generation = 0
watch([query, mode, photoUse, photoImage, photoName, photoColor, photoSeason, photoCategory, photoStyle, selectedMatchIds, items, () => authUser.value?.id], () => {
  generation++
  matching.value = resultVisible.value = false
  confirmed.value = proposal.value = undefined
  sorted.value = []
  matchError.value = ''
})

function explainGap(target: Goal) {
  if (!items.value.length) return '衣橱还是空的，请先录入衣物。'
  const available = items.value.filter(g => (!target.season || g.season === '四季' || g.season === target.season))
  if (mode.value === 'text' && target.color) {
    const alternative = available.find(g => (!target.category || g.category === target.category) && g.color !== target.color &&
      recommendFromWardrobe(available,{...target,color:g.color,styleFilter:target.style},g.id,1).length)
    if (alternative) {
      proposal.value = {...target, color:alternative.color}
      return '无法按原条件搭出整套。是否只将'+target.color+'色换为'+alternative.color+'色？'
    }
  }
  if (mode.value==='photo' && !trial.value && !available.some(g=>g.category===target.category)) return '衣橱没有合适的同类单品，可以切换到购买前试搭。'
  if (!available.length) return '没有符合指定季节的衣物，请调整季节或录入衣物。'
  if (target.style && !available.some(i=>i.style===target.style)) return '缺少符合条件的'+target.style+'风格单品，请调整风格或补充衣物。'
  if (mode.value === 'text' && target.category && !available.some(i=>i.category===target.category && (!target.color||i.color===target.color))) return '缺少符合条件的'+target.color+target.category+'，请修改需求或补充衣物。'
  const missing = ['上衣','下装'].filter(c=>!available.some(g=>g.category===c))
  return missing.length ? '无法搭出整套，请补充合适的'+missing.join('、')+'或连衣裙。' : '没有可用的完整组合，请修改条件或补充衣物。'
}

async function runMatch(accepted?: Goal) {
  if (matching.value) return
  const ticket = ++generation
  const uid = authUser.value?.id
  matching.value = true
  resultVisible.value = false
  confirmed.value = proposal.value = undefined
  matchError.value = ''
  rankLabel.value = '本地规则'
  try {
    if (mode.value === 'item') {
      const issue = wardrobeSelectionIssue(items.value, selectedMatchIds.value)
      if (issue) { matchError.value = issue; return }
    }
    if (mode.value==='photo' && photoBlocked.value) {matchError.value = '请换图或选择手动填写标签。';return}
    let goal = recommendationTarget.value
    if (mode.value === 'text') {
      const text = query.value.trim()
      goal = accepted ?? localGoal(text, goal)
      if (!accepted && text && (!goal || needsConfirmation(text,goal))) {
        if (uid) {
          const data = await wardrobeRequest<{source:string;intent?:Partial<Goal>&{valid:boolean}}>(uid,'ai/intent','POST',{text}).catch(()=>undefined)
          if (ticket !== generation) return
          const parsed = data?.intent
          if (data?.source === 'zhipu' && parsed?.valid) {
            goal = {name:text, color:goal?.color || parsed.color || '', category:goal?.category || parsed.category || '',
              season:goal?.season || parsed.season || '', style:goal?.style || parsed.style,scene:goal?.scene || parsed.scene}
          } else if (parsed?.valid === false) goal = null
        }
        if (goal && describeGoal(goal)) {
          proposal.value = goal
          matchError.value = '请核对识别出的条件。未列出的要求不会参与筛选。'
          return
        }
        goal = null
      }
    }
    if (!goal) { matchError.value = mode.value==='photo'?'请先选择商品图片并填写名称。':'请输入有效需求，例如“秋季绿色外套”。'; return }
    confirmed.value = goal
    const candidates = generatedOutfits.value
    if (!candidates.length) { matchError.value = explainGap(goal); return }
    sorted.value = candidates.slice(0,3)
    if (uid) {
      const data = await wardrobeRequest<{source:string;picks:{index:number;reason:string}[]}>(uid,'ai/rank','POST',{
        product:trial.value ? {category:photoCategory.value,color:photoColor.value,season:photoSeason.value,style:photoStyle.value} : undefined,
        looks:candidates.map(o=>o.garments.map(g=>g.id)), required:mode.value==='item'?selectedMatchIds.value:[],
        target:{valid:true,category:goal.category||undefined,color:goal.color||undefined,season:goal.season||undefined,
          style:mode.value==='text'?goal.style:undefined,scene:goal.scene},
      }).catch(()=>undefined)
      if (ticket !== generation) return
      if (data?.picks.length) {
        rankLabel.value = data.source==='mock'?'模拟排序 · 非真实 AI':'AI 排序'
        sorted.value = data.picks.map(p=>({...candidates[p.index]!,description:p.reason}))
      } else if (data?.source !== 'local') rankLabel.value = 'AI 暂不可用 · 本地规则'
    }
    resultVisible.value = true
  } finally { if (generation === ticket) matching.value = false }
}
function keepGoal(){
  proposal.value = undefined
  matchError.value = '已保留原条件，可修改需求后再次尝试。'
}
function saveRecommended(outfit:Outfit){
  seed.value = {...outfit,title:outfit.title.slice(0,50)}
  showAddOutfit.value = true
}

function notify(message: string) {
  toast.value = message
  window.setTimeout(() => { toast.value = '' }, 3500)
}
function navigate(destination: Page) {
  if (previewLook.value) {
    if (!window.confirm('离开对比并放弃本次编辑？点击取消可继续对比。')) return
    closeLook()
  }
  page.value = destination
  if (destination === 'community' || destination === 'profile') void refreshCommunity()
  if (destination === 'match') {
    const account = authUser.value?.id
    void listCommunityPosts().then(posts => {
      if (page.value === 'match' && authUser.value?.id === account) remoteOutfits.value = posts.map(fromCommunityPost)
    }).catch(() => notify('暂时只能使用已加载的穿搭'))
  }
  resultVisible.value = false
  window.scrollTo({ top: 0, behavior: 'smooth' })
}
function editItem(item: Garment) {
  editingItem.value = item.id
  form.value = { ...item, imageUrl: item.imageUrl ?? '' }
  showAdd.value = true
}

function canEditLook(outfit: Outfit) {
  return !previewLook.value && !outfit.demo && !outfit.generated && (outfit.ownerId
    ? outfit.ownerId === authUser.value?.id
    : savedOutfits.value.some(saved => saved.id === outfit.id))
}

function editLook(outfit: Outfit) {
  if (!canEditLook(outfit)) return
  saveError.value = ''
  editingLook.value = outfit
  showAddOutfit.value = true
}

function replaceRecord<T extends { id: number }>(rows: T[], record: T) {
  const index = rows.findIndex(row => row.id === record.id)
  if (index < 0) return [record, ...rows]
  return rows.map(row => row.id === record.id ? record : row)
}

function updateItems(rows: Garment[]) {
  if (!authUser.value) localStorage.setItem(wardrobeKey('guest'), JSON.stringify(rows))
  items.value = rows
}

function updateLooks(rows: Outfit[]) {
  if (!authUser.value) localStorage.setItem(outfitsKey('guest'), JSON.stringify(rows))
  savedOutfits.value = rows
}

function addItem() {
  const name = form.value.name.trim()
  if (!name) return notify('请先填写衣物名称')
  void save(async () => {
    const id = editingItem.value
    const body = { ...form.value, name, tone: colorTones[form.value.color] ?? '#7ba993', surface: '#e6ebe4' }
    const record = authUser.value
      ? await wardrobeRequest<Garment>(authUser.value.id, id ? 'garments/' + id : 'garments', id ? 'PUT' : 'POST', body)
      : { ...body, id: id ?? Date.now() }
    updateItems(replaceRecord(items.value, record))
    closeItem()
    notify(id ? '衣物已更新' : '衣物已加入我的衣橱')
  })
}

function removeItem(item: Garment) {
  if (!window.confirm('从衣橱删除“' + item.name + '”？已保存的穿搭会保留原样。')) return
  void save(async () => {
    if (authUser.value) await wardrobeRequest(authUser.value.id, 'garments/' + item.id, 'DELETE')
    updateItems(items.value.filter(entry => entry.id !== item.id))
    selectedMatchIds.value = selectedMatchIds.value.filter(id => id !== item.id)
    customItemIds.value = customItemIds.value.filter(id => id !== item.id)
    notify('已从衣橱删除')
  })
}

function removeLook(outfit: Outfit) {
  if (!window.confirm('删除私人穿搭“' + outfit.title + '”？已发布的社区副本会保留。')) return
  void save(async () => {
    if (authUser.value) await wardrobeRequest(authUser.value.id, 'outfits/' + outfit.id, 'DELETE')
    updateLooks(savedOutfits.value.filter(entry => entry.id !== outfit.id))
    notify('私人穿搭已删除')
  })
}

function saveLook(draft: LookDraft, sync: boolean) {
  const original = editingLook.value
  const { garments, published, ...fields } = draft
  const itemIds = garments.map(g => g.id)
  const unchanged = original && original.garments.length === itemIds.length &&
    original.garments.every((g, i) => g.id === itemIds[i])
  const body = {
    ...fields, title: fields.title.trim(), scene: fields.scene.trim() || '日常',
    itemIds: unchanged ? undefined : itemIds,
    syncPostId: sync ? original?.serverId : undefined,
  }
  void save(async () => {
    const user = authUser.value
    if (original?.ownerId) {
      if (!user || original.ownerId !== user.id) throw new Error('请重新登录')
      const post = await wardrobeRequest<CommunityPost>(user.id, 'community/outfits/' + original.serverId, 'PATCH', body)
      const updated = fromCommunityPost(post)
      ownPosts.value = replaceRecord(ownPosts.value, updated)
      if (!post.withdrawn) remoteOutfits.value = replaceRecord(remoteOutfits.value, updated)
      closeLook()
      notify(post.withdrawn ? '已保存修改，穿搭仍为撤回状态' : '社区发布已更新')
      await refreshCommunity()
      return
    }
    const record = user
      ? await wardrobeRequest<Outfit>(user.id, original ? 'outfits/' + original.id : 'outfits', original ? 'PUT' : 'POST', body)
      : { ...fields, title: body.title, scene: body.scene, id: original?.id ?? Date.now(), author: displayName.value, garments, published: false }
    updateLooks(replaceRecord(savedOutfits.value, record))
    closeLook()
    if (sync) {
      await refreshCommunity()
      notify('私人穿搭和社区发布已同步更新')
    } else if (published) await publishOutfit(record)
    else notify(original ? '原穿搭已更新' : user ? '私人穿搭已保存到账号' : '整套穿搭已保存到当前浏览器')
  })
}

async function publishOutfit(outfit: Outfit) {
  if (!authUser.value) return openAuth('login')
  const saved = savedOutfits.value.find(entry => entry.id === outfit.id)
  if (!saved || saved.serverId || publishingId.value !== null) return
  publishingId.value = saved.id
  try {
    const post = await wardrobeRequest<CommunityPost>(authUser.value.id, 'outfits/' + saved.id + '/publish', 'POST')
    saved.serverId = post.id
    saved.author = post.author
    saved.published = true
    await refreshCommunity()
    notify('已发布到社区，其他账号现在可以看到')
  } catch (error) {
    notify(error instanceof Error ? `私人穿搭已保存，发布失败：${error.message}` : '发布失败，请检查后端服务')
  } finally { publishingId.value = null }
}
function startPublish() {
  if (!authUser.value) return openAuth('login')
  publishByDefault.value = true
  showAddOutfit.value = true
}
function useForMatch(item: Garment) {
  selectedMatchIds.value = [item.id]
  mode.value = 'item'
  navigate('match')
}
function toggleMatchItem(id: number) {
  selectedMatchIds.value = selectedMatchIds.value.includes(id)
    ? selectedMatchIds.value.filter(itemId => itemId !== id)
    : [...selectedMatchIds.value, id]
  resultVisible.value = false
  matchError.value = ''
}
function choosePhoto(event: Event) {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  input.value = ''
  if (!file) return
  photoBlocked.value = false
  const ticket = ++photoTicket
  resultVisible.value = false
  photoName.value = photoImage.value = ''
  if (file.size > 1048576 || !['image/png','image/jpeg','image/webp','image/gif'].includes(file.type)) return notify('请选择 1 MB 以内的 PNG、JPEG、WebP 或 GIF')
  const reader = new FileReader()
  reader.onload = () => {
    if (ticket !== photoTicket) return
    photoImage.value = String(reader.result)
    photoName.value = file.name.slice(0,50)
  }
  reader.onerror = () => notify('图片读取失败')
  reader.readAsDataURL(file)
}
async function chooseAvatar(event: Event) {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  input.value = ''
  if (!file || avatarPending.value) return
  if (!authUser.value) return openAuth('login')
  if (!['image/png', 'image/jpeg', 'image/webp', 'image/gif'].includes(file.type)) return notify('请选择 PNG、JPEG、WebP 或 GIF 图片')
  if (file.size > 1024 * 1024) return notify('头像图片请控制在 1 MB 以内')
  avatarPending.value = true
  try {
    const imageUrl = await new Promise<string>((resolve, reject) => {
      const reader = new FileReader()
      reader.onload = () => typeof reader.result === 'string' ? resolve(reader.result) : reject(new Error('图片读取失败'))
      reader.onerror = () => reject(new Error('图片读取失败'))
      reader.readAsDataURL(file)
    })
    authUser.value = await uploadAvatar(imageUrl)
    await refreshCommunity()
    notify('头像已保存到账号')
  } catch (error) {
    notify(error instanceof Error ? error.message : '头像上传失败，请检查后端服务')
  } finally { avatarPending.value = false }
}
async function clearAvatar() {
  if (!authUser.value || avatarPending.value) return
  avatarPending.value = true
  try {
    authUser.value = await removeAvatar()
    await refreshCommunity()
    notify('头像已移除')
  } catch (error) {
    notify(error instanceof Error ? error.message : '移除头像失败，请检查后端服务')
  } finally { avatarPending.value = false }
}
function chooseWardrobePhoto(event: Event) {
  const file = (event.target as HTMLInputElement).files?.[0]
  if (!file) return
  if (!['image/png', 'image/jpeg', 'image/webp', 'image/gif'].includes(file.type)) return notify('请选择 PNG、JPEG、WebP 或 GIF 图片')
  if (file.size > 1024 * 1024) return notify('图片请控制在 1 MB 以内')
  const reader = new FileReader()
  reader.onerror = () => notify("图片读取失败，请重新选择")
  const draft = form.value
  reader.onload = () => { if (typeof reader.result === 'string') draft.imageUrl = reader.result }
  reader.readAsDataURL(file)
}
</script>

<template>
  <div class="app-shell">
    <aside class="sidebar">
      <button class="brand" type="button" @click="navigate('home')"><span class="brand-mark">S<span>✦</span></span><span>StyleMate<small>衣搭智选</small></span></button>
      <div class="sidebar-caption">你的穿搭空间</div>
      <nav aria-label="主导航" class="side-nav">
        <button v-for="link in navigation" :key="link.id" type="button" :class="['nav-link', { active: page === link.id }]" @click="navigate(link.id)"><span class="nav-icon">{{ link.icon }}</span>{{ link.label }}<span v-if="link.id === 'wardrobe'" class="nav-count">{{ items.length }}</span></button>
      </nav>
      <div class="sidebar-bottom"><div class="sidebar-illustration">✦</div><strong>搭配，从了解衣橱开始。</strong><p>把每件喜欢的衣服，穿出更多可能。</p><button type="button" @click="navigate('match')">探索搭配 <span>↗</span></button></div>
      <div class="sidebar-foot">StyleMate · Web Demo</div>
    </aside>

    <div class="main-column">
      <header class="topbar"><div class="shell-inner"><div class="mobile-brand">StyleMate <span>衣搭智选</span></div><div class="breadcrumb">我的空间 <span>/</span> {{ page === 'compare' ? '穿搭对比' : page === 'admin' ? '内容管理' : navigation.find(link => link.id === page)?.label }}</div><div class="top-actions"><InteractionInbox v-if="authUser && !previewLook" :key="authUser.id" :user-id="authUser.id" @post="showLinkedPost" @author="openCollection('community', $event)" /><span class="demo-pill"><span></span> {{ authOffline ? '后端未连接' : '演示版本' }}</span><button v-if="!authUser" :disabled="authLoading || pending" class="auth-top-button" type="button" @click="openAuth('login')">{{ authLoading ? '检查账号…' : '登录 / 注册' }}</button><span v-else class="auth-top-name">{{ authUser.username }}</span><button class="avatar" type="button" aria-label="查看我的资料" @click="navigate('profile')"><img v-if="authUser?.avatarUrl" :src="authUser.avatarUrl" alt="" /><span v-else>{{ displayName[0] }}</span></button></div></div></header>

      <main class="content">
        <div v-if="authLoading || loadingWardrobe" class="home-note" role="status">正在读取衣橱…</div>
        <div v-else-if="syncError && authUser" class="home-note" role="alert">
          <p>{{ syncError }}</p><button class="outline-button" type="button" @click="loadPrivate(authUser.id)">重新加载</button>
        </div>
        <div v-else-if="legacy && authUser" class="home-note">
          <div><strong>发现本浏览器的旧衣橱</strong><p>{{ legacy.garments.length }} 件衣物 · {{ legacy.outfits.length }} 套穿搭。导入后保留原始数据，仅本人可见。</p></div>
          <button class="outline-button" type="button" :disabled="pending" @click="importOld">导入到我的账号</button>
        </div>
        <template v-if="!authLoading && !loadingWardrobe && (!syncError || page === 'admin' || page === 'profile' || page === 'community')">
        <div v-if="page === 'community' || (page === 'compare' && compareReturnPage === 'community')" v-show="page === 'community'">
          <CommunityPanel @recreate="startRemake" :linked="inboxPost" @consumed="inboxPost = undefined" :key="authUser?.id ?? 0"
            v-model:tab="browseTab" v-model:search="communitySearch" v-model:author-id="authorId"
            :user="authUser" :mine="savedOutfits" :posts="ownPosts" :community="communityOutfits" :first="firstPage"
            :paused="page === 'compare'" @cache="cachePosts" @reaction="updateReaction"
            :favorites="favorites" :likes="liked" :error="communityError"
            @login="openAuth()" @create="startPublish" @edit="editLook" @open="openComparison" @message="notify"
            @refresh="refreshCommunity" @reload="refreshLibrary"
          />
        </div>

        <template v-if="page === 'home'">
          <div class="page-heading"><div><h1>总览</h1><p>衣橱、搭配与社区内容的入口。</p></div><button class="outline-button" type="button" @click="navigate('wardrobe')">查看衣橱 →</button></div>
          <section class="hero"><div class="hero-copy"><h2>今天穿什么，从衣橱里挑。</h2><p>整理衣物，保存整套搭配；也可以先看看别人的组合，再决定自己的。</p><button class="primary-button" type="button" @click="navigate('match')">开始搭配 →</button></div></section>
          <div class="stats-row"><div class="stat-card"><span>衣橱单品</span><strong>{{ items.length }}</strong><small>当前衣橱中的件数</small></div><div class="stat-card"><span>整套穿搭</span><strong>{{ savedOutfits.length + (firstPage?.total ?? 0) + (authUser ? 0 : demoOutfits.length) }}</strong><small>含已保存与已发布</small></div><div class="stat-card"><span>搭配入口</span><strong>3</strong><small>衣物 · 文字 · 商品图</small></div></div>
          <div class="section-heading"><div><span class="eyebrow">YOUR WARDROBE</span><h2>衣橱里的新灵感</h2></div><button class="text-button" type="button" @click="navigate('wardrobe')">查看全部 <span>→</span></button></div>
          <div v-if="items.length" class="preview-grid"><button v-for="item in items.slice(0, 4)" :key="item.id" class="preview-card" type="button" @click="useForMatch(item)"><div class="art-surface" :style="{ background: item.surface }"><img v-if="item.imageUrl" class="garment-photo" :src="item.imageUrl" :alt="item.name" /><GarmentArt v-else :category="item.category" :color="item.tone" /><span class="image-label">{{ item.category }}</span></div><div class="preview-info"><strong>{{ item.name }}</strong><span>{{ item.style }} · {{ item.season }}</span></div></button></div>
          <div v-else class="empty-state"><span>▦</span><h3>衣橱还是空的</h3><p>从录入第一件衣物开始，慢慢建立自己的衣橱。</p><button class="primary-button" type="button" @click="showAdd = true">录入第一件衣物</button></div>
          <div class="home-note"><span>✦</span><div><strong>关于这版 Demo</strong><p>登录后，衣物和私人穿搭会保存到账号。换设备登录同一服务即可查看。游客数据只保存在本浏览器。</p></div></div>
        </template>

        <template v-else-if="page === 'wardrobe'">
          <div class="eyebrow">MY WARDROBE · 你的私人收藏</div><div class="page-heading"><div><h1>我的衣橱<span class="heading-spark">✳</span></h1><p>单件衣物和整套穿搭，都可以保存在这里。</p></div><div class="heading-actions"><button class="outline-button" type="button" @click="showAddOutfit = true">＋ 录入整套穿搭</button><button class="primary-button" type="button" @click="showAdd = true">＋ 录入衣物</button></div></div>
          <TrialShelf v-if="authUser" :key="authUser.id" :uid="authUser.id" :items="items" @changed="loadPrivate(authUser.id)" />
          <ClosetBrowser :key="authUser?.id ?? 0" :items="items" @choose="editItem" @remove="removeItem"
            @match="useForMatch" @add="showAdd = true" />
          <div class="section-heading"><div><span class="eyebrow">SAVED LOOKS</span><h2>我的整套穿搭</h2></div><button class="text-button" type="button" @click="showAddOutfit = true">新建穿搭 →</button></div>
          <div v-if="savedOutfits.length" class="outfit-grid"><article v-for="outfit in savedOutfits" :key="outfit.id" class="outfit-card"><button class="outfit-open" type="button" :aria-label="'编辑穿搭：' + outfit.title" @click="editLook(outfit)"><div class="outfit-images"><img v-if="outfit.imageUrl" class="outfit-cover-photo" :src="outfit.imageUrl" :alt="outfit.title" /><template v-else><div v-for="item in outfit.garments.slice(0, 3)" :key="item.id" :style="{ background: item.surface }"><img v-if="item.imageUrl" class="garment-photo" :src="item.imageUrl" :alt="item.name" /><GarmentArt v-else :category="item.category" :color="item.tone" compact /></div></template></div><div class="outfit-body"><span>{{ outfit.scene }} · {{ seasonLabel(outfit.season) }}</span><h3>{{ outfit.title }}</h3><p>{{ outfit.garments.length ? `${outfit.garments.length} 件衣物` : '整套照片' }} · {{ outfit.serverId ? (ownPosts.some(p => p.serverId === outfit.serverId && p.withdrawn) ? '已撤回' : '已发布到社区') : outfit.published ? '旧版本机发布，需重新发布' : '仅自己可见' }}</p></div></button>
            <div class="private-actions">
              <button v-if="authUser && !outfit.serverId" type="button" class="text-button" :disabled="publishingId !== null || pending" @click="publishOutfit(outfit)">发布到社区</button>
              <button type="button" class="text-button" :disabled="publishingId !== null || pending" @click="removeLook(outfit)">删除</button>
            </div></article></div>
          <div v-else class="empty-state"><span>✦</span><h3>还没有自己保存的穿搭</h3><p>上传一张整套照片，或从衣橱选择至少两件衣物。</p><button class="primary-button" type="button" @click="showAddOutfit = true">录入整套穿搭</button></div>
        </template>

        <template v-else-if="page === 'match'">
          <div class="eyebrow">FIND YOUR LOOK · 穿搭从这里开始</div><div class="page-heading"><div><h1>智能搭配<span class="heading-spark">✳</span></h1><p>选择一个起点，看看衣橱里有哪些整套搭配与你呼应。</p></div></div>
          <div class="match-layout"><section class="match-panel"><div class="panel-heading"><span class="step-number">01</span><div><h2>从哪里开始？</h2><p>任选一种方式描述你想搭配的衣物</p></div></div><div class="mode-grid"><button type="button" :class="['mode-card', { selected: mode === 'item' }]" @click="mode = 'item'; resultVisible = false"><span>▦</span><strong>我的衣物</strong><small>筛选并勾选单品</small></button><button type="button" :class="['mode-card', { selected: mode === 'text' }]" @click="mode = 'text'; resultVisible = false"><span>⌕</span><strong>文字搜索</strong><small>描述颜色与品类</small></button><button type="button" :class="['mode-card', { selected: mode === 'photo' }]" @click="mode = 'photo'; resultVisible = false"><span>▧</span><strong>商品图片</strong><small>上传临时参考图</small></button></div>
            <div class="match-input" v-if="mode === 'item'"><span class="field-label">从衣橱中选择一件或多件衣物</span><template v-if="items.length"><p class="match-selection-summary">已选择 {{ selectedMatchItems.length }} 件：{{ selectedMatchItems.map(item => item.name).join('、') || '请点击下方衣物图片' }} <button v-if="selectedMatchIds.length" type="button" @click="selectedMatchIds = []; resultVisible = false; matchError = ''">清空</button></p>
              <ClosetBrowser :key="authUser?.id ?? 0" :items="items" :selected="selectedMatchIds" @choose="toggleMatchItem($event.id)" />
            </template><p v-else>衣橱还是空的，请先去“我的衣橱”录入衣物。</p><p>推荐结果会包含全部选中衣物，并补齐可搭配的单品。</p></div>
            <div class="match-input" v-else-if="mode === 'text'"><label for="match-query">描述你想搭配的衣服</label><input id="match-query" maxlength="180" v-model="query" :aria-invalid="Boolean(matchError)" aria-describedby="match-query-help" placeholder="例如：春季绿色上衣" /><p id="match-query-help">支持颜色、季节和场合。云端开启时会向智谱发送需求文字和候选标签，不发送衣橱照片。</p><p v-if="matchError" class="match-error" role="alert">{{ matchError }}</p></div>
            <div class="match-input" v-else><label class="upload-zone"><span>↑</span><strong>{{ photoName || '选择一张商品图片' }}</strong><small>单张限 1 MB，登录后可识别或手动选择标签</small><input type="file" accept="image/*" @change="choosePhoto" /></label>
              <img v-if="photoImage" :src="photoImage" alt="商品预览" style="width:100%;height:180px;object-fit:contain" />
              <IdentifyPhoto v-if="authUser" :uid="authUser.id" :image="photoImage" purpose="product" @apply="applyPhoto" @blocked="photoBlocked=$event;resultVisible=false" />
              <button v-if="photoBlocked" type="button" class="outline-button" @click="photoBlocked=false">改用手动标签</button>
              <div v-if="photoImage" class="mode-grid" style="grid-template-columns:1fr 1fr;margin:1rem 0">
                <button type="button" class="mode-card" :class="{selected:trial}" @click="photoUse='try'"><strong>购买前试搭</strong><small>用商品搭配我的衣物</small></button>
                <button type="button" class="mode-card" :class="{selected:!trial}" @click="photoUse='similar'"><strong>寻找相似款</strong><small>同类同季，优先同色同风格</small></button>
              </div>
              <label v-if="photoImage">商品名称<input v-model="photoName" maxlength="50" /></label>
              <label v-if="photoImage">风格<select v-model="photoStyle"><option v-for="s in ['休闲','通勤','运动','简约','复古','甜美','正式']" :key="s">{{s}}</option></select></label><div class="tag-fields"><label>品类<select v-model="photoCategory"><option v-for="category in categories.slice(1)" :key="category">{{ category }}</option></select></label><label>颜色<select v-model="photoColor"><option v-for="color in Object.keys(colorTones)" :key="color">{{ color }}</option></select></label><label>季节<select v-model="photoSeason"><option v-for="season in ['春', '夏', '秋', '冬', '四季']" :key="season">{{ season }}</option></select></label></div></div>
            <p v-if="mode !== 'text' && matchError" class="match-error" role="alert">{{ matchError }}</p><div v-if="proposal" class="inline-notice"><strong>{{describeGoal(proposal)}}</strong>
              <button type="button" class="primary-button" @click="runMatch(proposal)">接受以上条件</button>
              <button type="button" class="outline-button" @click="keepGoal">保持原条件</button></div>
            <button class="primary-button match-submit" type="button" :disabled="matching" @click="runMatch()">{{matching?'正在匹配…':'看看推荐搭配'}} <span>→</span></button></section>
            <aside class="match-aside"><span class="aside-star">✦</span><span class="eyebrow">HOW IT WORKS</span><h3>推荐有依据，<br />搭配更安心。</h3><p>先按你的条件筛选，再为可穿的组合排序。启用云端后，仅发送需求文字、单品标签和临时编号。缺少合适单品时，由你决定是否调整。</p><div class="rule-list"><span>01 <strong>选择目标衣物</strong></span><span>02 <strong>核对衣物标签</strong></span><span>03 <strong>查看完整搭配</strong></span></div></aside></div>
          <section v-if="resultVisible" class="results"><div class="section-heading"><div><span class="eyebrow">MATCH RESULTS</span><h2>为你找到 {{ recommendedOutfits.length }} 套搭配</h2></div><span class="result-note">{{rankLabel}}</span></div><p v-if="mode === 'text' && recommendationTarget && (!recommendationTarget.category || !recommendationTarget.color || !recommendationTarget.season)" class="inline-notice">已按识别出的关键词模糊筛选；还可加入品类或季节缩小范围。</p><div v-if="recommendedOutfits.length" class="outfit-grid"><article v-for="outfit in recommendedOutfits" :key="outfit.id" class="outfit-card"><button class="outfit-open" type="button" @click="openComparison(outfit)"><div class="outfit-images"><img v-if="outfit.imageUrl" class="outfit-cover-photo" :src="outfit.imageUrl" :alt="outfit.title" /><template v-else><div v-for="item in outfit.garments.slice(0, 3)" :key="item.id" :style="{ background: item.surface }"><img v-if="item.imageUrl" class="garment-photo" :src="item.imageUrl" :alt="item.name" /><GarmentArt v-else :category="item.category" :color="item.tone" compact /></div></template></div><div class="outfit-body"><span>{{ outfit.scene }} · {{ seasonLabel(outfit.season) }}</span><h3>{{ outfit.title }}</h3><p>{{ outfit.description }}</p></div></button><button v-if="!trial" type="button" class="outline-button" @click="saveRecommended(outfit)">保存穿搭</button>
              <button v-else type="button" class="outline-button" :disabled="pending || savedTrials.includes(trialKey(outfit))" @click="saveTrial(outfit)">{{savedTrials.includes(trialKey(outfit))?'已保存草稿':authUser?'保存为私人草稿':'登录后可保存草稿'}}</button></article></div><div v-else class="empty-state"><span>✧</span><h3>还没有符合标签的搭配</h3><p>可以在“我的衣橱”录入更多衣物，或录入一整套穿搭。</p></div></section>
        </template>

        <template v-else-if="page === 'compare'">
          <button class="compare-back" type="button" @click="returnFromComparison">← 返回{{ previewLook ? '编辑' : compareReturnPage === 'community' ? '穿搭广场' : compareReturnPage === 'wardrobe' ? '我的衣橱' : '上一页' }}</button>
          <div class="eyebrow">LOOK COMPARISON · 穿搭对比</div>
          <div class="page-heading"><div><h1>两套穿搭，一眼看清<span class="heading-spark">✳</span></h1><p>右侧可选择已有整套或即时组合，不会改变左侧穿搭。</p></div></div>
          <div v-if="compareBase">
            <div class="comparison-controls">
              <div class="comparison-fixed"><span>{{ previewLook ? '编辑预览 · 尚未保存' : '左侧固定穿搭' }}</span><strong>{{ compareBase.title }}</strong>
                <button v-if="canEditLook(compareBase)" class="primary-button edit-current" type="button" @click="editLook(compareBase)">
                  {{ compareBase.ownerId ? '编辑社区发布' : '编辑穿搭' }}
                </button>
              </div>
              <div class="comparison-picker">
                <div class="comparison-mode" role="group" aria-label="对比方式"><button type="button" :class="{ active: compareMode === 'existing' }" :aria-pressed="compareMode === 'existing'" @click="compareMode = 'existing'">选已有整套</button><button type="button" :class="{ active: compareMode === 'custom' }" :aria-pressed="compareMode === 'custom'" @click="compareMode = 'custom'">即时自定义</button></div>
                <template v-if="compareMode === 'existing'">
                <label class="comparison-search">搜索右侧穿搭<input v-model="compareQuery" maxlength="100" placeholder="输入名称、颜色、场景或作者" /></label>
                <div class="comparison-filter" role="group" aria-label="穿搭来源"><span>来源</span><button v-for="source in compareSources" :key="source.value" type="button" :class="{ active: compareSource === source.value }" :aria-pressed="compareSource === source.value" @click="compareSource = source.value">{{ source.label }}</button></div>
                <div class="comparison-filter" role="group" aria-label="季节筛选"><span>季节</span><button v-for="season in ['全部', '春', '夏', '秋', '冬']" :key="season" type="button" :class="{ active: compareSeason === season }" :aria-pressed="compareSeason === season" @click="compareSeason = season">{{ season }}</button></div>
                <div class="comparison-filter" role="group" aria-label="衣物品类筛选"><span>品类</span><button v-for="category in categories" :key="category" type="button" :class="{ active: compareGarmentCategory === category }" :aria-pressed="compareGarmentCategory === category" @click="compareGarmentCategory = category">{{ category }}</button></div>
                <p class="comparison-count">找到 {{ filteredCompareChoices.length }} 套 · 点击卡片放到右侧</p>
                <div v-if="filteredCompareChoices.length" class="comparison-options"><button v-for="choice in filteredCompareChoices" :key="choice.id" type="button" :class="['comparison-option', { selected: compareCandidateId === choice.id }]" :aria-pressed="compareCandidateId === choice.id" @click="compareCandidateId = choice.id"><span class="comparison-option-thumb"><img v-if="choice.imageUrl" loading="lazy" :src="choice.imageUrl" :alt="choice.title" /><GarmentArt v-else-if="choice.garments[0]" :category="choice.garments[0].category" :color="choice.garments[0].tone" compact /><span v-else>✦</span></span><span class="comparison-option-info"><strong>{{ choice.title }}</strong><small>{{ seasonLabel(choice.season) }} · {{ choice.scene }} · {{ choice.author }}</small></span><span class="comparison-option-check">{{ compareCandidateId === choice.id ? '✓' : '→' }}</span></button></div>
                <p v-else-if="!compareLoading && !compareMore && !compareError" class="comparison-empty">没有符合条件的穿搭，试试清除关键词或切换分类。</p>
                <p v-if="compareLoading" role="status">正在查找社区穿搭…</p>
                <button v-else-if="compareError || compareMore" type="button" class="text-button" @click="loadComparisonPage">{{ compareError ? '加载失败，点击重试' : '加载更多社区穿搭' }}</button>
                </template>
                <template v-else>
                  <section v-if="inspiration" class="remake-info">
                    <strong>{{ authUser ? '我的衣橱' : '演示衣橱' }} · 同款建议</strong>
                    <p v-if="!inspiration.slots.length">原帖没有标注单品，请参考左侧照片手动选衣。</p>
                    <template v-else>
                      <p>按{{ inspiration.season }}季及四季衣物匹配，优先同色、同风格。可在下方自由增减。</p>
                      <div v-for="slot in inspiration.slots" :key="slot.source.id">
                        {{ slot.source.name }} →
                        <span v-if="slot.match">{{ slot.match.name }} · {{ slot.match.color === slot.source.color ? '同色' : '异色替代' }}{{ customItemIds.includes(slot.match.id) ? '' : '（未选）' }}</span>
                        <b v-else>缺少合适的{{ slot.source.category }}</b>
                      </div>
                    </template>
                    <button v-if="!items.length" type="button" class="text-button" @click="navigate('wardrobe')">去衣橱录入单品 →</button>
                  </section>
                  <p v-else class="comparison-count">从我的衣橱选衣物，右侧会立即更新；这套组合不会自动保存。</p>
                  <button v-if="!previewLook" type="button" class="outline-button" :disabled="customItems.length < 2 || customItems.length > 12" @click="saveCustom">保存为我的穿搭 · 2–12 件</button>
                  <label class="comparison-search">给临时穿搭起个名字<input v-model="customTitle" maxlength="40" placeholder="即时组合" /></label>
                  <p class="comparison-count">已选 {{ customItems.length }} 件：{{ customItems.map(item => item.name).join('、') || '点击下方衣物图片' }} <button v-if="customItemIds.length" class="text-button" type="button" @click="customItemIds = []">清空</button></p>
                  <ClosetBrowser :items="items" :selected="customItemIds" @choose="toggleCustomItem($event.id)" />
                </template>
              </div>
            </div>
            <div class="comparison-page-grid">
            <section v-for="(outfit, index) in comparisonSlots" :key="index" class="comparison-column">
              <div class="comparison-column-head"><span class="step-number">0{{ index + 1 }}</span><div><span class="eyebrow">{{ index === 0 ? 'CURRENT LOOK' : 'COMPARE WITH' }}</span><h2>{{ index === 0 ? '当前穿搭' : '对比穿搭' }}</h2></div></div>
              <template v-if="outfit">
                <img v-if="outfit.imageUrl" class="comparison-photo" :src="outfit.imageUrl" :alt="outfit.title" />
                <div v-else class="comparison-photo comparison-art"><div v-for="item in outfit.garments.slice(0, 3)" :key="item.id" :style="{ background: item.surface }"><img v-if="item.imageUrl" class="garment-photo" :src="item.imageUrl" :alt="item.name" /><GarmentArt v-else :category="item.category" :color="item.tone" compact /></div></div>
                <div class="comparison-body"><h3>{{ outfit.title }}</h3><p class="comparison-author">{{ index === 1 && compareMode === 'custom' ? '搭配人' : '发布者' }}：{{ outfit.author }}</p><p class="comparison-description">{{ outfit.description || '这套穿搭暂无文字说明。' }}</p><dl class="comparison-facts"><div><dt>季节</dt><dd>{{ seasonLabel(outfit.season) }}</dd></div><div><dt>场景</dt><dd>{{ outfit.scene }}</dd></div><div><dt>风格</dt><dd>{{ outfit.style || '未标注' }}</dd></div><div><dt>主色调</dt><dd>{{ outfit.color ? `${outfit.color}色` : '未标注' }}</dd></div></dl><h4>衣物详情 · {{ outfit.garments.length }} 件</h4><div v-if="outfit.garments.length" class="comparison-garments"><article v-for="item in outfit.garments" :key="item.id" class="detail-garment"><div class="detail-garment-art" :style="{ background: item.surface }"><img v-if="item.imageUrl" class="garment-photo" :src="item.imageUrl" :alt="item.name" /><GarmentArt v-else :category="item.category" :color="item.tone" compact /></div><div><strong>{{ item.name }}</strong><p>{{ item.category }} · {{ item.color }}色 · {{ seasonLabel(item.season) }} · {{ item.style }}</p></div></article></div><p v-else class="browse-help">发布者尚未标注单件衣物。</p><button v-if="canEditLook(outfit)" class="outline-button comparison-publish" type="button" @click="editLook(outfit)">{{ outfit.ownerId ? '编辑社区发布' : '编辑穿搭' }}</button>
                <button v-if="!previewLook && index === 0 && !outfit.serverId && !outfit.demo && !outfit.generated" class="outline-button comparison-publish" type="button" :disabled="publishingId === outfit.id" @click="publishOutfit(outfit)">{{ publishingId === outfit.id ? '发布中…' : '发布到社区 →' }}</button></div>
              </template>
              <div v-else class="comparison-placeholder"><span>✦</span><h3>{{ compareMode === 'custom' ? '从衣橱挑选单品' : '选择一套穿搭来对比' }}</h3><p>{{ compareMode === 'custom' ? '勾选衣物后，这里会立即显示临时穿搭。' : '右侧可以从我的穿搭与社区穿搭中选择；当前穿搭不会重复出现。' }}</p></div>
            </section>
            </div>
          </div>
          <div v-else class="empty-state"><h3>这套穿搭已不存在</h3><button class="primary-button" type="button" @click="returnFromComparison">返回列表</button></div>
        </template>

        <template v-else-if="page === 'admin' && authUser?.isAdmin">
          <button class="compare-back" @click="navigate('profile')">← 返回我的资料</button>
          <AdminPanel :user-id="authUser.id" @changed="refreshCommunity" />
        </template>
        <template v-else-if="page === 'profile'">
          <button v-if="authUser?.isAdmin" class="outline-button" type="button" @click="navigate('admin')">进入管理后台 →</button>
          <div class="eyebrow">MY PROFILE · 只属于你的空间</div><div class="page-heading"><div><h1>我的资料<span class="heading-spark">✳</span></h1><p>了解你的喜好，为日常穿搭留下更多灵感。</p></div></div>
          <div class="profile-layout">
            <section class="profile-card">
              <div class="profile-cover"><span>个人空间</span></div>
              <div class="profile-identity"><div class="profile-avatar"><img v-if="authUser?.avatarUrl" :src="authUser.avatarUrl" :alt="`${displayName}的头像`" /><span v-else>{{ displayName[0] }}</span></div><div><h2>{{ displayName }}</h2><p>{{ authUser ? `账号 @${authUser.username}` : '游客演示' }}</p></div><span class="private-badge">私人空间</span></div>
              <div v-if="authUser" class="profile-avatar-actions"><label class="outline-button avatar-upload" :class="{ disabled: avatarPending }"><input type="file" accept="image/png,image/jpeg,image/webp,image/gif" :disabled="avatarPending" @change="chooseAvatar" />{{ avatarPending ? '处理中…' : authUser.avatarUrl ? '更换头像' : '上传头像' }}</label><button v-if="authUser.avatarUrl" class="outline-button" type="button" :disabled="avatarPending" @click="clearAvatar">移除头像</button><small>PNG、JPEG、WebP 或 GIF，1 MB 以内。头像会显示在社区作者旁。</small></div>
              <p v-else class="profile-avatar-hint">登录后可以上传自己的头像。</p>
              <CreatorProfile v-if="authUser" :key="authUser.id" mode="account" :author-id="authUser.id"
                :viewer="authUser.id" @visit="openCollection('community', $event)" />
              <div class="profile-details"><div v-if="authUser"><span>用户名</span><strong>{{ authUser.username }}</strong></div><div><span>昵称</span><strong>{{ displayName }}</strong></div><div><span>偏好风格</span><strong>休闲 · 通勤 · 简约</strong></div><div><span>身高 / 体重</span><strong>仅本人可见</strong></div></div>
              <div v-if="authUser" class="collection-links">
                <button v-for="link in collectionLinks" :key="link.tab" type="button" @click="openCollection(link.tab)">
                  {{ link.label }} <strong>{{ link.count }}</strong>
                </button>
              </div>
              <form class="profile-name-form" @submit.prevent="saveDisplayName"><label for="display-name">设置社区显示昵称</label><div><input id="display-name" v-model="nameDraft" maxlength="30" placeholder="输入昵称" /><button class="outline-button" type="submit">保存昵称</button></div><small>{{ authUser ? '账号昵称保存在后端数据库' : '游客昵称只保存在当前浏览器' }}</small></form>
              <button v-if="authUser" class="outline-button profile-logout" type="button" :disabled="pending || publishingId !== null || loadingWardrobe" @click="signOut">退出登录</button><button v-else class="outline-button profile-logout" type="button" @click="openAuth('login')">登录 / 注册</button>
            </section>
            <aside class="privacy-card"><span>关于隐私</span><h3>你的资料，<br />由你决定分享多少。</h3><p>登录后衣橱随账号保存。公开主页显示昵称、头像、公开穿搭和互动数量。关注和粉丝名单仅在自己的资料页显示。</p><div class="privacy-line"><span>✓</span> 社区显示昵称</div><div class="privacy-line"><span>✓</span> 私人穿搭不会出现在社区标签</div></aside>
          </div>
        </template>
        </template>
      </main>
      <footer class="site-footer"><div class="shell-inner"><span>© StyleMate 衣搭智选 · 页面体验 Demo</span><span>用你的衣橱，搭出自己的故事</span></div></footer>
    </div>

    <nav class="mobile-nav" aria-label="移动端导航"><button v-for="link in navigation" :key="link.id" type="button" :class="{ active: page === link.id }" @click="navigate(link.id)"><span>{{ link.icon }}</span>{{ link.label.replace('我的', '') }}</button></nav>

    <div v-if="showAdd" class="modal-backdrop" :inert="pending" @click.self="closeItem()"><section class="modal" role="dialog" aria-modal="true" aria-labelledby="add-title"><div class="modal-head"><div><span class="eyebrow">ADD TO WARDROBE</span><h2 id="add-title">{{ editingItem ? "编辑衣物" : "录入一件衣物" }}</h2></div><button class="close-button" type="button" aria-label="关闭" @click="closeItem()">×</button></div><p class="modal-note">登录后图片随账号保存，游客图片仅保存在本机。单张限 1 MB。</p><div class="form-grid"><label class="full">衣物名称<input v-model="form.name" placeholder="例如：浅绿色针织衫" maxlength="50" /></label><label class="full">衣物图片（可选）<input type="file" accept="image/png,image/jpeg,image/webp,image/gif" @change="chooseWardrobePhoto" /></label><div v-if="form.imageUrl" class="form-photo-preview"><img :src="form.imageUrl" alt="即将录入的衣物预览" /></div><IdentifyPhoto v-if="authUser" :uid="authUser.id" :image="form.imageUrl" purpose="garment" @apply="Object.assign(form, $event)" /><label>品类<select v-model="form.category"><option v-for="category in categories.slice(1)" :key="category">{{ category }}</option></select></label><label>颜色<select v-model="form.color"><option v-for="color in Object.keys(colorTones)" :key="color">{{ color }}</option></select></label><label>季节<select v-model="form.season"><option v-for="season in ['春', '夏', '秋', '冬', '四季']" :key="season">{{ season }}</option></select></label><label>风格<select v-model="form.style"><option v-for="style in ['休闲', '通勤', '运动', '简约', '复古', '甜美', '正式']" :key="style">{{ style }}</option></select></label></div><p v-if="saveError" role="alert" class="auth-error">{{ saveError }}</p><button class="primary-button modal-submit" type="button" :disabled="pending" @click="addItem">保存到我的衣橱 <span>→</span></button></section></div>
    <OutfitEditor :seed="seed" v-if="showAddOutfit" v-show="!previewLook" :allow-compare="page !== 'compare'"
      :post-is-public="linkedPost?.withdrawn === false" @compare="compareDraft" :original="editingLook" :items="items" :nickname="authUser?.nickname"
      :publish="publishByDefault" :pending="pending" :error="saveError" @close="closeLook" @submit="saveLook" />
    <div v-if="showAuth" class="modal-backdrop" @click.self="showAuth = false"><section class="modal auth-modal" role="dialog" aria-modal="true" aria-labelledby="auth-title"><div class="modal-head"><div><span class="eyebrow">STYLEMATE ACCOUNT</span><h2 id="auth-title">{{ authMode === 'login' ? '登录账号' : '创建账号' }}</h2></div><button class="close-button" type="button" aria-label="关闭" @click="showAuth = false">×</button></div><div class="auth-tabs"><button type="button" :class="{ active: authMode === 'login' }" @click="authMode = 'login'; authError = ''">登录</button><button type="button" :class="{ active: authMode === 'register' }" @click="authMode = 'register'; authError = ''">注册</button></div><form class="auth-form" @submit.prevent="submitAuth"><label>用户名<input v-model="authForm.username" autocomplete="username" minlength="3" maxlength="30" pattern="[A-Za-z0-9_]+" placeholder="3–30 位字母、数字或下划线" required /></label><label v-if="authMode === 'register'">昵称<input v-model="authForm.nickname" autocomplete="nickname" maxlength="50" placeholder="社区显示的名字" required /></label><label>密码<input v-model="authForm.password" type="password" :autocomplete="authMode === 'login' ? 'current-password' : 'new-password'" :minlength="authMode === 'register' ? 8 : 1" maxlength="128" placeholder="注册时至少 8 位" required /></label><label v-if="authMode === 'register'">确认密码<input v-model="authForm.confirmPassword" type="password" autocomplete="new-password" minlength="8" maxlength="128" required /></label><p v-if="authError" class="auth-error" role="alert">{{ authError }}</p><p class="auth-hint">登录后衣橱随账号保存，游客演示数据不会自动导入。</p><button class="primary-button modal-submit" type="submit" :disabled="authPending">{{ authPending ? '请稍候…' : authMode === 'login' ? '登录' : '注册并登录' }} →</button></form></section></div>
    <div v-if="toast" class="toast" role="status">{{ toast }}</div>
  </div>
</template>

<style scoped>
.results .outfit-card > .outline-button { margin:0 12px 12px;max-width:calc(100% - 24px);font-size:.85rem }
.match-panel .inline-notice {display:flex;flex-wrap:wrap;align-items:center;gap:10px}
.match-panel .inline-notice strong{width:100%}
.match-panel .inline-notice button{font-size:.82rem;padding:8px 12px}
.remake-info { background: var(--panel); border-left: 3px solid var(--accent); padding: 12px; font-size: 13px; overflow-wrap: anywhere; }
.remake-info p { color: var(--muted); margin: 6px 0; }
.remake-info b { color: var(--danger); }
</style>
