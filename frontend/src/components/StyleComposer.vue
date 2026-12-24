<script setup lang="ts">
import { moreScenes } from '../scenes'
import SeasonPicker from './SeasonPicker.vue'
import { ref, computed } from 'vue'
import StyleIcon from './StyleIcon.vue'
import ClosetBrowser from './ClosetBrowser.vue'
import IdentifyPhoto from './IdentifyPhoto.vue'
import GarmentArt from './GarmentArt.vue'
import type { Garment } from '../outfitTypes'
import { categories } from '../closet'
import { styles } from '../styleIntent'
import { wardrobeSelectionIssue } from '../wardrobeRecommendations'
const props = defineProps<{
  scenes: string[]
  items: Garment[]
  uid?: number
  busy: boolean
  photo?: Garment
  similar: boolean
  colors: Record<string, string>
}>()
const text = defineModel<string>('text', { required: true })
const ids = defineModel<number[]>('ids', { required: true })
const emit = defineEmits<{
  run: []
  product: [g: Garment, similar: boolean]
  clearPhoto: []
  add: [g?: Garment]
}>()
const expandedScenes = ref(false)
const allScenes = computed(()=>[...new Set([...props.scenes,...moreScenes])])
const chosen = computed(() => props.items.filter((g) => ids.value.includes(g.id)))
const dialog = ref<HTMLDialogElement>()
const pane = ref<'closet' | 'photo'>('closet')
const staged = ref<number[]>([])
const draft = ref<Garment>()
const error = ref('')
const blocked = ref(false)
const reading = ref(false)
let request = 0
function clearStaged() {
  staged.value = []
  error.value = ''
}
function open(kind: 'closet' | 'photo') {
  pane.value = kind
  staged.value = [...ids.value]
  draft.value = props.photo ? { ...props.photo } : undefined
  error.value = ''
  blocked.value = reading.value = false
  dialog.value?.showModal()
}
function toggle(id: number) {
  error.value = ''
  staged.value = staged.value.includes(id)
    ? staged.value.filter((i) => i !== id)
    : [...staged.value, id]
}
function accept() {
  const problem = staged.value.length ? wardrobeSelectionIssue(props.items, staged.value) : null
  if (problem) {
    error.value = problem
    return
  }
  ids.value = staged.value
  dialog.value?.close()
}
function add(g?: Garment) {
  dialog.value?.close()
  emit('add', g)
}
function shortcut(s: string) {
  expandedScenes.value=false
  text.value = s
  emit('run')
}
function enter(e: KeyboardEvent) {
  if (e.isComposing || e.shiftKey) return
  e.preventDefault()
  emit('run')
}
function choose(e: Event) {
  const field = e.target as HTMLInputElement
  const file = field.files?.[0]
  field.value = ''
  if (!file) return
  if (
    !['image/png', 'image/jpeg', 'image/webp', 'image/gif'].includes(file.type) ||
    file.size > 1048576
  ) {
    error.value = '请选择 1 MB 以内的 PNG、JPEG、WebP 或 GIF'
    return
  }
  const id = ++request
  reading.value = true
  error.value = ''
  const r = new FileReader()
  r.onload = () => {
    if (id !== request) return
    reading.value = false
    blocked.value = false
    draft.value = {
      id: 0,
      name: file.name.replace(/\.[^.]+$/, '').slice(0, 50),
      category: '外套',
      season: '四季',
      style: '休闲',
      color: '绿',
      tone: props.colors['绿']!,
      surface: '#e6ebe4',
      imageUrl: String(r.result),
    }
  }
  r.onerror = () => {
    if (id === request) {
      reading.value = false
      error.value = '图片读取失败，请重新选择'
    }
  }
  r.readAsDataURL(file)
}
function applyFields(fields: Partial<Garment>) {
  if (draft.value) Object.assign(draft.value, fields)
}
function confirmPhoto(action: 'try' | 'similar' | 'add') {
  const item = draft.value
  if (!item?.name.trim()) {
    error.value = '请填写商品名称'
    return
  }
  const g = { ...item, name: item.name.trim(), tone: props.colors[item.color] ?? item.tone }
  if (action === 'add') {
    add(g)
    return
  }
  dialog.value?.close()
  emit('product', g, action === 'similar')
}
</script>
<template>
  <div class="style-box">
    <div class="composer">
      <div v-if="chosen.length || photo" class="slot">
        <button v-if="photo" type="button" @click="open('photo')">
          <img :src="photo.imageUrl" alt="" />{{ similar ? '找相似' : '试搭' }} · {{ photo.name }}
        </button>
        <button v-if="photo" type="button" aria-label="移除商品" @click="emit('clearPhoto')">
          <StyleIcon name="close" />
        </button>
        <button
          v-for="g in chosen"
          :key="g.id"
          type="button"
          :aria-label="'移除' + g.name"
          @click="ids = ids.filter((i) => i !== g.id)"
        >
          <img v-if="g.imageUrl" :src="g.imageUrl" alt="" /><GarmentArt
            v-else
            :category="g.category"
            :color="g.tone"
            compact
          />{{ g.name }}<StyleIcon name="close" />
        </button>
        <button v-if="chosen.length > 1" @click="ids = []">清空选衣</button>
      </div>
      <textarea
        id="match-query"
        v-model="text"
        aria-label="穿搭需求"
        maxlength="180"
        rows="2"
        placeholder="明天要去约会，想穿得轻松一点…"
        @keydown.enter="enter"
      ></textarea>
      <div class="actions">
        <button type="button" @click="open('photo')"><StyleIcon name="image" />商品图</button>
        <button type="button" @click="open('closet')"><StyleIcon name="hanger" />选衣物</button>
        <button type="button" class="red" :disabled="busy" @click="emit('run')">
          {{ busy ? '正在搭配…' : '帮我搭配' }}<StyleIcon name="arrow" />
        </button>
      </div>
    </div>
    <div class="shortcuts">
      <button
        v-for="s in expandedScenes ? allScenes : scenes.slice(0,4)"
        :key="s"
        class="chip"
        :class="{ on: text === s }"
        :disabled="busy"
        @click="shortcut(s)"
      >
        {{ s }}
      </button>
      <button v-if="!expandedScenes" type="button" class="chip school" :class="{ on: text === scenes[4] }"
        :disabled="busy" @click="shortcut(scenes[4]!)">{{scenes[4]}}</button>
      <button type="button" class="chip" :aria-expanded="expandedScenes" @click="expandedScenes=!expandedScenes">{{expandedScenes?'收起场景 −':'更多场景 +'}}</button>
    </div>
    <small v-if="!uid" class="privacy-hint">游客可用 AI 搭配。云端会收到需求和候选标签，只有点击「AI 识别」才会发送所选商品图。</small>
    <small v-else class="privacy-hint"
      >开启云端后，当前 AI 服务商会收到需求文字和候选标签。只有点击识别才会发送所选图片。</small
    >
    <dialog
      ref="dialog"
      aria-labelledby="sheetTitle"
      @close="request++"
      @click.self="dialog?.close()"
    >
      <section class="sheet">
        <div class="actions">
          <h2 id="sheetTitle">{{ pane === 'photo' ? '这件衣服怎么搭？' : '今天想穿哪一件？' }}</h2>
          <button type="button" aria-label="关闭" @click="dialog?.close()">
            <StyleIcon name="close" />
          </button>
        </div>
        <template v-if="pane === 'closet'">
          <ClosetBrowser
            v-if="items.length"
            :items="items"
            :selected="staged"
            @choose="toggle($event.id)"
          />
          <div v-else class="missing">
            <p>衣橱还是空的，先添一件喜欢的衣物。</p>
            <button class="primary-button" @click="add()">录入第一件衣物</button>
          </div>
          <div v-if="items.length" class="sheet-foot">
            <div>
              <p role="alert" v-if="error">{{ error }}</p>
              已选 {{ staged.length }} 件　<button v-if="staged.length" @click="clearStaged">
                清空
              </button>
            </div>
            <button class="primary-button" @click="accept">
              选好了 <StyleIcon name="check" />
            </button>
          </div>
        </template>
        <template v-else>
          <p v-if="error" role="alert">{{ error }}</p>
          <label class="file"
            ><StyleIcon name="image" />{{
              reading ? '正在读取…' : draft ? '更换商品图' : '从设备选择一张商品图'
            }}<input
              type="file"
              accept="image/png,image/jpeg,image/webp,image/gif"
              @change="choose"
          /></label>
          <p v-if="!draft">单张不超过 1 MB。试搭不会把商品加入衣橱。</p>
          <div v-if="draft" class="product-info">
            <div>
              <img :src="draft.imageUrl" alt="商品预览" />
              <IdentifyPhoto
                :uid="uid"
                :image="draft.imageUrl!"
                purpose="product"
                @apply="applyFields"
                @blocked="blocked = $event"
              />
            </div>
            <div>
              <label>商品名称<input v-model="draft.name" maxlength="50" /></label>
              <div class="tagset">
                <label
                  >品类<select v-model="draft.category">
                    <option v-for="c in categories" :key="c">{{ c }}</option>
                  </select></label
                >
                <label
                  >颜色<select v-model="draft.color">
                    <option v-for="c in Object.keys(colors)" :key="c">{{ c }}</option>
                  </select></label
                >
                <SeasonPicker v-model="draft.season" />
                <label
                  >风格<select v-model="draft.style">
                    <option v-for="c in styles" :key="c">{{ c }}</option>
                  </select></label
                >
              </div>
              <button v-if="blocked" class="outline-button" @click="blocked = false">
                改用手动标签
              </button>
              <template v-else>
                <button class="primary-button" :disabled="reading" @click="confirmPhoto('try')">
                  用我的衣橱搭配它 →
                </button>
                <button class="outline-button" :disabled="reading" @click="confirmPhoto('similar')">
                  寻找相似款
                </button>
                <button class="text-button" :disabled="reading" @click="confirmPhoto('add')">
                  ＋ 加入衣橱
                </button>
              </template>
            </div>
          </div></template
        >
      </section>
    </dialog>
  </div>
</template>
<style scoped>
.privacy-hint {
  display: block;
  margin-top: 12px;
  color: #69645e;
  line-height: 1.5;
}
.composer {
  background: var(--panel);
  border: 2px solid;
  padding: 15px 17px;
  box-shadow: 4px 4px var(--ink);
}
textarea {
  width: 100%;
  outline: 0;
  border: 0;
  background: none;
  resize: none;
  font-size: 17px;
  display: block;
  margin-bottom: 8px;
  min-height: 58px;
}
.composer:focus-within {
  border-color: var(--accent);
}
.actions,
.row,
.tabs {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}
.actions {
  justify-content: space-between;
  gap: 9px;
}
.actions button:not(.red) {
  font-size: 14px;
}
.actions .red {
  margin-left: auto;
}
.shortcuts {
  margin-top: 20px;
  gap: 9px;
}
.chip {
  border: 1px solid #b9b6ac;
  min-height: 35px;
  padding: 7px 14px;
  border-radius: 22px;
  font-weight: 500;
  font-size: 13px;
}
.slot {
  margin: 0 0 12px;
  display: flex;
  gap: 7px;
  flex-wrap: wrap;
}
.slot button {
  font-size: 13px;
  padding: 4px;
  background: #f0ede4;
}
.slot button svg:first-child,
.slot button img {
  width: 35px;
  height: 36px;
  object-fit: contain;
}
.slot .ic {
  width: 14px;
}
dialog {
  max-width: 720px;
  width: 93%;
  padding: 0;
  border: 2px solid var(--ink);
  color: inherit;
  background: #faf8f2;
  box-shadow: 6px 6px var(--ink);
  max-height: 90dvh;
}
dialog::backdrop {
  background: #18140c70;
  backdrop-filter: blur(3px);
}
.sheet {
  padding: 22px;
}
.sheet > .actions:first-child {
  margin-bottom: 18px;
}
.sheet h2 {
  font-size: 23px;
}
button,
.actions,
.slot,
.shortcuts,
.file,
.sheet-foot {
  display: flex;
  align-items: center;
  gap: 9px;
}
button {
  font-weight: 600;
  justify-content: center;
}
button:hover {
  color: var(--accent);
}
.shortcuts {
  flex-wrap: wrap;
}
.chip {
  font-size: 13px;
  font-weight: 500;
}
.chip.on,
.red {
  background: var(--ink);
  color: white;
}
.red {
  background: var(--accent);
  min-height: 43px;
  padding: 10px 16px;
}
.red:hover,
.chip.on:hover {
  color: white;
  background: #a52b1a;
}
.slot button {
  display: inline-flex;
  overflow-wrap: anywhere;
  min-height: 36px;
}
.slot button :deep(svg) {
  width: 30px;
  height: 32px;
}
.slot button :deep(.ic) {
  width: 15px;
  height: 15px;
}
dialog {
  margin: auto;
  padding: 0;
  max-height: 86dvh;
  overscroll-behavior: contain;
}
.sheet-foot {
  position: sticky;
  bottom: -22px;
  padding: 14px 0;
  justify-content: space-between;
  background: var(--panel);
  z-index: 2;
}
.sheet [role='alert'] {
  color: var(--danger);
}
.file {
  position: relative;
  justify-content: center;
  padding: 18px;
  border: 1px dashed;
  cursor: pointer;
  margin-bottom: 15px;
}
.file:focus-within {
  outline: 2px solid;
}
.file input {
  opacity: 0;
  position: absolute;
  inset: 0;
  cursor: pointer;
  width: 100%;
}
.product-info {
  display: grid;
  grid-template-columns: 1fr 1.25fr;
  gap: 20px;
}
.product-info > div {
  min-width: 0;
}
.product-info img {
  width: 100%;
  height: 210px;
  object-fit: contain;
  background: #eeeae0;
}
.tagset {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0 10px;
}
.product-info input,
.product-info select {
  display: block;
  width: 100%;
  padding: 9px;
  background: white;
  border: 1px solid;
  margin: 5px 0 12px;
}
.product-info button {
  margin: 6px 0;
  width: 100%;
}
.missing {
  display: grid;
  gap: 14px;
  justify-items: center;
  padding: 24px 0;
}
@media (max-width: 980px) {
  .actions {
    gap: 8px;
  }
  .actions .red {
    padding: 9px 11px;
  }
  .actions button:not(.red) {
    font-size: 13px;
  }
  .shortcuts {
    gap: 6px;
  }
  .chip {
    padding: 6px 10px;
  }
}
@media (max-width: 700px) {
  .composer {
    padding: 12px;
  }
  .actions :deep(.ic) {
    width: 17px;
  }
  .actions .red {
    padding: 8px 10px;
    font-size: 13px;
  }
  .product-info {
    display: block;
  }
  .product-info img {
    height: 145px;
  }
  .sheet {
    padding: 15px;
  }
  .sheet-foot {
    bottom: -15px;
  }
  .sheet h2 {
    font-size: 20px;
  }
  .chip {
    padding: 6px 9px;
  }
  textarea {
    font-size: 16px;
  }
}
@media (max-width: 380px) {
  .actions button {
    gap: 3px;
  }
  .actions .red {
    padding: 8px;
  }
  .composer {
    padding: 9px;
  }
  .chip {
    padding: 4px 6px;
    font-size: 12px;
  }
}
.school { display: none; }
@media (max-width: 700px) {
  .shortcuts { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 6px; }
  .chip { min-height: 40px; padding: 4px; font-size: 13px; }
  .school { display: flex; }
  .actions button, .sheet-foot button { min-height: 44px; }
  .sheet button[aria-label="关闭"] { min-width: 44px; }
  dialog { overscroll-behavior: contain; }
}
@media (max-width: 480px) {
  dialog { width: 100%; max-width: none; max-height: 94dvh; margin: auto 0 0; border-width: 2px 0 0; box-shadow: none; }
  .sheet-foot { padding-bottom: max(12px, env(safe-area-inset-bottom)); }
}
</style>
