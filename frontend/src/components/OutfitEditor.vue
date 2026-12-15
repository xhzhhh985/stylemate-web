<script setup lang="ts">
import { computed, nextTick, ref } from 'vue'
import ClosetBrowser from './ClosetBrowser.vue'
import type { Garment, Outfit, LookDraft } from '../outfitTypes'
import GarmentArt from './GarmentArt.vue'

const props = defineProps<{
  seed?: Outfit
  original?: Outfit
  items: Garment[]
  nickname?: string
  publish: boolean
  allowCompare: boolean
  postIsPublic: boolean
  pending: boolean
  error: string
}>()
const emit = defineEmits<{ close: []; compare: [draft: LookDraft]; submit: [draft: LookDraft, sync: boolean] }>()
const look = props.original
const isPost = !!look?.ownerId
const draft = ref<LookDraft>({
  title: look?.title ?? '', scene: look?.scene ?? '', season: look?.season ?? '春',
  color: look ? look.color ?? '' : '绿', style: look ? look.style ?? '' : '休闲',
  description: look?.description ?? '', imageUrl: look?.imageUrl ?? '',
  gallery: [...(look?.gallery ?? [])], tags: [...(look?.tags ?? [])],
  garments: [...(look?.garments ?? [])], published: props.publish,
  ...(props.seed ? {
    title: props.seed.title, garments: [...props.seed.garments], scene: props.seed.scene,
    season: ['春','夏','秋','冬','四季'].includes(props.seed.season) ? props.seed.season : '四季',
    color: props.seed.color ?? '', style: props.seed.style ?? '',
  } : {}),
})

const replaceAt = ref<number>()
const searchInput = ref<InstanceType<typeof ClosetBrowser>>()
const reading = ref(false)
const confirming = ref(false)
const canSync = computed(() => !!look?.serverId && !isPost && props.postIsPublic)
const cancelButton = ref<HTMLButtonElement>()
function finish(sync: boolean) {
  confirming.value = false
  emit('submit', draft.value, sync)
}
function dismiss() {
  if (confirming.value) confirming.value = false
  else emit('close')
}
const message = ref('')
const selected = computed(() => draft.value.garments)
const target = computed(() => replaceAt.value === undefined ? null : selected.value[replaceAt.value])
function replace(index?: number) {
  replaceAt.value = index
  message.value = ''
  if (index !== undefined) void nextTick(() => searchInput.value?.focus())
}
function remove(index: number) {
  selected.value.splice(index, 1)
  replace()
}
function choose(item: Garment) {
  const index = selected.value.findIndex(g => g.id === item.id)
  if (replaceAt.value !== undefined) {
    if (index >= 0) return
    selected.value.splice(replaceAt.value, 1, item)
    replace()
  } else if (index >= 0) {
    remove(index)
  } else if (selected.value.length >= 12) {
    message.value = '每套最多 12 件，请先移除或更换一件。'
  } else {
    selected.value.push(look?.garments.find(g => g.id === item.id) ?? item)
    message.value = ''
  }
}
const topicText = ref(draft.value.tags?.join(' ') ?? '')
const photos = computed(() => [draft.value.imageUrl, ...(draft.value.gallery ?? [])].filter(Boolean))
function setPhotos(urls: string[]) {
  draft.value.imageUrl = urls[0] ?? ''
  draft.value.gallery = urls.slice(1)
}
async function choosePhoto(event: Event) {
  const input = event.target as HTMLInputElement
  const files = Array.from(input.files ?? [])
  input.value = ''
  if (!files.length) return
  if (files.length + photos.value.length > 9) {
    message.value = '每套最多 9 张照片。'
    return
  }
  if (files.some(file => !['image/png', 'image/jpeg', 'image/webp', 'image/gif'].includes(file.type) || file.size > 1024 * 1024)) {
    message.value = '请选择每张 1 MB 以内的 PNG、JPEG、WebP 或 GIF 图片。'
    return
  }
  reading.value = true
  message.value = ''
  try {
    const added = await Promise.all(files.map(file => new Promise<string>((resolve, reject) => {
      const reader = new FileReader()
      reader.onload = () => resolve(String(reader.result))
      reader.onerror = reject
      reader.readAsDataURL(file)
    })))
    setPhotos([...photos.value, ...added])
  } catch {
    message.value = '图片读取失败，请重新选择。'
  } finally { reading.value = false }
}
function submit() {
  if (reading.value || props.pending) return
  const tags = [...new Set(topicText.value.split(/[\s#，,、]+/).filter(Boolean))]
  draft.value.tags = tags
  if (tags.length > 5 || tags.some(t => [...t].length > 20)) message.value = '最多 5 个话题，每个不超过 20 字。'
  else if (!draft.value.title.trim()) message.value = '请填写穿搭名称。'
  else if (target.value) message.value = '请选择替换单品，或取消更换。'
  else if (!draft.value.imageUrl && selected.value.length < 2) message.value = '请上传整套照片，或至少选择两件单品。'
  else {
    message.value = ''
    if (!canSync.value) return finish(false)
    confirming.value = true
    void nextTick(() => cancelButton.value?.focus())
  }
}
</script>

<template>
  <div class="modal-backdrop" :inert="pending" @click.self="dismiss" @keydown.esc.stop="dismiss">
    <section v-if="confirming" class="modal sync-choice" role="alertdialog" aria-modal="true" aria-labelledby="sync-title" aria-describedby="sync-detail">
      <span class="eyebrow">STYLEMATE · 我的发布</span>
      <h2 id="sync-title">是否同步更新社区穿搭？</h2>
      <p id="sync-detail">同步会用本次的单品、照片和文字覆盖原帖，保留点赞和收藏。其他人会看到更新后的内容。</p>
      <div>
        <button ref="cancelButton" type="button" class="text-button" @click="dismiss">取消</button>
        <button type="button" class="outline-button" @click="finish(false)">仅保存私人穿搭</button>
        <button type="button" class="primary-button" @click="finish(true)">同时更新社区</button>
      </div>
    </section>
    <form v-show="!confirming" class="modal outfit-modal" role="dialog" aria-modal="true" aria-labelledby="outfit-add-title" @submit.prevent="submit">
      <div class="modal-head">
        <div><span class="eyebrow">{{ look ? 'EDIT LOOK' : 'CREATE A LOOK' }}</span>
          <h2 id="outfit-add-title">{{ isPost ? '编辑社区发布' : look ? '编辑穿搭' : '录入整套穿搭' }}</h2>
        </div>
        <button type="button" class="close-button" aria-label="关闭" @click="emit('close')">×</button>
      </div>
      <p class="modal-note" v-if="isPost">{{ look?.withdrawn ? '保存后仍为撤回状态。' : '保存后，社区将看到更新后的照片和单品。' }}私人穿搭保持不变。</p>
      <p class="modal-note" v-else-if="look">修改将保存在原穿搭中。{{ canSync ? '保存时可选择是否同步到社区。' : '' }}</p>
      <p class="modal-note" v-else>上传整套照片，或从衣橱选择至少两件单品。</p>
      <div class="form-grid">
        <label class="full">穿搭名称<input v-model="draft.title" maxlength="50" required placeholder="例如：秋日通勤" /></label>
        <label>场景<input v-model="draft.scene" maxlength="30" placeholder="日常" /></label>
        <label>季节<select v-model="draft.season"><option v-for="s in ['春','夏','秋','冬','四季']" :key="s">{{ s }}</option></select></label>
        <label>主色调<input v-model="draft.color" list="look-colors" maxlength="20" placeholder="选择或输入颜色" /></label>
        <datalist id="look-colors"><option v-for="c in ['白','黑','绿','蓝','棕','灰','红']" :key="c">{{ c }}</option></datalist>
        <label>风格<input v-model="draft.style" list="look-styles" maxlength="30" placeholder="选择或输入风格" /></label>
        <datalist id="look-styles"><option v-for="style in ['休闲','通勤','运动','简约','复古','甜美','正式']" :key="style">{{ style }}</option></datalist>
        <label class="full">搭配说明<textarea v-model="draft.description" maxlength="300" placeholder="介绍这套搭配的思路"></textarea></label>
        <label class="full">话题（最多 5 个）<input v-model="topicText" maxlength="110" placeholder="#通勤穿搭 #周末散步，空格分开" /></label>
        <label class="full">整套照片 · {{ photos.length }}/9（每张最多 1 MB）<input type="file" multiple accept="image/png,image/jpeg,image/webp,image/gif" :disabled="reading || photos.length >= 9" @change="choosePhoto" /></label>
        <div v-if="photos.length" class="full gallery">
          <div v-for="(url, i) in photos" :key="i">
            <img :src="url" :alt="'穿搭照片 ' + (i+1)" />
            <button type="button" :disabled="!i || reading" @click="setPhotos([url,...photos.filter((_, n) => n !== i)])">{{ i ? '设为封面' : '✓ 封面' }}</button>
            <button type="button" :disabled="reading" @click="setPhotos(photos.filter((_, n) => n !== i))">移除</button>
          </div>
        </div>
      </div>
      <h3 class="outfit-picker-label">当前单品 · {{ selected.length }} 件</h3>
      <div v-for="(g, i) in selected" :key="g.id" class="look-slot" :class="{ replacing: replaceAt === i }">
        <span class="picker-thumb" :style="{ background: g.surface }">
          <img v-if="g.imageUrl" class="garment-photo" :src="g.imageUrl" :alt="g.name" />
          <GarmentArt v-else :category="g.category" :color="g.tone" compact />
        </span>
        <div><strong>{{ g.name }}</strong><small>{{ g.category }} · {{ g.color }} · {{ g.season }} · {{ g.style }}</small></div>
        <button type="button" :disabled="!items.length" @click="replace(replaceAt === i ? undefined : i)">{{ replaceAt === i ? '取消' : '更换' }}</button>
        <button type="button" @click="remove(i)">移除</button>
      </div>
      <template v-if="items.length">
        <div class="picker-heading"><strong>{{ target ? '正在更换「' + target.name + '」' : '从衣橱添加单品' }}</strong>
          <button v-if="target" class="text-button" type="button" @click="replace()">取消更换</button>
        </div>
        <ClosetBrowser ref="searchInput" :items="items" :selected="selected.map(g => g.id)"
          :preferred="target?.category" :replacing="!!target" @choose="choose" />
      </template>
      <p v-else class="modal-note">衣橱为空，先录入单品才能更换。已有的单品仍会保留。</p>
      <label v-if="!look?.serverId" class="publish-choice">
        <input v-model="draft.published" type="checkbox" :disabled="!nickname" /> 同时发布到社区（{{ nickname ?? '请先登录' }}）
      </label>
      <div class="look-footer">
        <p v-if="message || error" role="alert" class="auth-error">{{ message || error }}</p>
        <div><button class="outline-button" type="button" @click="emit('close')">取消</button>
          <button v-if="allowCompare && look && !isPost" class="outline-button preview-look" type="button" :disabled="reading" @click="emit('compare', draft)">穿搭对比</button>
          <button class="primary-button modal-submit" type="submit" :disabled="pending || reading">
            {{ pending ? '保存中…' : isPost ? '更新社区发布' : look ? '保存修改' : '保存整套穿搭' }} →
          </button>
        </div>
      </div>
    </form>
  </div>
</template>

<style scoped>
.gallery { display: grid; gap: 8px; grid-template-columns: repeat(auto-fill, minmax(112px,1fr)); }
.gallery img { width: 100%; aspect-ratio: 1; object-fit: contain; background: var(--soft); }
.gallery button { padding: 6px; font-size: 12px; }
.gallery button:first-of-type { color: var(--danger); }
.modal-backdrop { grid-template-columns: minmax(0, 1fr); }
.outfit-modal { width: min(620px, 100%); min-width: 0; scroll-padding-bottom: 88px; }
.form-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
.form-grid label, .form-grid input, .form-grid select, .form-grid textarea { min-width: 0; }
@media (max-width: 480px) {
  .modal-backdrop { padding: 10px; }
  .outfit-modal { padding-inline: 12px; }
}
.look-slot, .cover-row, .picker-heading, .look-footer > div { display: flex; align-items: center; gap: 10px; }
.look-slot { padding: 6px; border: 1px solid var(--line); margin-top: 6px; font-size: 12px; }
.look-slot.replacing { box-shadow: inset 0 0 0 2px var(--ink); background: var(--soft); }
.look-slot > div { flex: 1; min-width: 0; overflow-wrap: anywhere; }
.look-slot small { display: block; color: var(--muted); margin-top: 3px; }
.look-slot button { padding: 8px 4px; font-weight: 600; }
.look-slot button:first-of-type { text-decoration: underline; text-underline-offset: 3px; }
.picker-heading { margin: 16px 0 8px; font-size: 13px; justify-content: space-between; }
.look-footer { position: sticky; bottom: -20px; background: var(--panel); border-top: 2px solid var(--ink); padding: 12px 0; margin-top: 14px; z-index: 2; }
.look-footer .modal-submit { margin: 0; flex: 1; justify-content: center; }
.sync-choice h2 { margin: 10px 0; font-size: 21px; }
.sync-choice p { font-size: 14px; line-height: 1.7; color: var(--muted); }
.sync-choice > div { display: flex; flex-wrap: wrap; justify-content: flex-end; gap: 12px; margin-top: 22px; }
.sync-choice .text-button { margin-right: auto; }
.look-footer > div { flex-wrap: wrap; }
@media (max-width: 480px) {
  .sync-choice > div { display: grid; grid-template-columns: 1fr; }
  .sync-choice button { justify-content: center; }
  .look-footer .modal-submit { flex-basis: 100%; }
}
</style>
