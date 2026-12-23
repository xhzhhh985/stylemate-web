<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import type { Garment, Outfit } from '../outfitTypes'
import { photoLinks } from '../photoCatalog'
import LookCover from './LookCover.vue'
import GarmentArt from './GarmentArt.vue'

const props = defineProps<{ post: Outfit }>()
const selectedTag = ref(0)
const links = computed(() => photoLinks(props.post, selectedTag.value))
const pieces = computed(() => links.value?.alternatives ?? props.post.garments)
const emit = defineEmits<{ close: []; author: []; tag: [value: string]; compare: [] }>()
const dialog = ref<HTMLDialogElement>()
const item = ref<Garment>()
let touchX = 0
function swipe(event: TouchEvent) {
  const end = event.changedTouches[0]
  if (end && Math.abs(end.clientX - touchX) > 60) step(end.clientX < touchX ? 1 : -1)
}
const index = ref(0)
const photos = computed(() => [props.post.imageUrl, ...(props.post.gallery ?? [])].filter((url): url is string => !!url))
function step(delta: number) {
  if (photos.value.length > 1) index.value = (index.value + delta + photos.value.length) % photos.value.length
}
const tags = computed(() => [...new Set([...(links.value ? [] : props.post.tags ?? []), props.post.scene, props.post.season, props.post.style, props.post.color]
  .filter((value): value is string => !!value))])
const overflow = document.documentElement.style.overflow
onMounted(() => {
  dialog.value?.showModal()
  document.documentElement.style.overflow = 'hidden'
})
onBeforeUnmount(() => {
  dialog.value?.close()
  document.documentElement.style.overflow = overflow
})
function inspect(g: Garment) {
  item.value = item.value?.id === g.id ? undefined : g
  if (window.innerWidth <= 720) dialog.value?.scrollTo({ top: 0, behavior: 'smooth' })
}
</script>

<template>
  <dialog ref="dialog" class="look-detail" aria-labelledby="detail-title" @cancel.prevent="emit('close')" @click.self="emit('close')">
    <div class="spread">
      <button class="exit" type="button" aria-label="关闭详情" @click="emit('close')">×</button>
      <div class="feature" :style="{ background: item?.surface }">
        <template v-if="item">
          <img v-if="item.imageUrl" :src="item.imageUrl" :alt="item.name" />
          <GarmentArt v-else :category="item.category" :color="item.tone" />
          <button class="outline-button reset" @click="item = undefined">← 查看整套</button>
        </template>
        <template v-else-if="photos.length > 1">
          <img @touchstart="touchX = $event.touches[0]?.clientX ?? 0" @touchend="swipe" :src="photos[index]" :alt="post.title + ' · ' + (index+1)" />
          <div class="slides"><button aria-label="上一张" @click="step(-1)">←</button>
            <span aria-live="polite">{{ index + 1 }} / {{ photos.length }}</span>
            <button aria-label="下一张" @click="step(1)">→</button></div>
        </template>
        <LookCover v-else :post="post" large />
      </div>
      <div class="story">
        <div class="copy">
          <div class="by-author">
          <button class="author-line" type="button" :disabled="!post.ownerId" @click="emit('author')">
            <span class="author-avatar"><img v-if="post.authorAvatarUrl" :src="post.authorAvatarUrl" alt=""/><span v-else>{{ post.author[0] }}</span></span>
            <strong>{{ post.author }}</strong><small v-if="post.ownerId">#{{ post.ownerId }}</small>
          </button>
          <slot name="follow" />
          </div>
          <h2 id="detail-title">{{ post.title }}</h2>
          <p v-if="post.description">{{ post.description }}</p>
          <div class="tags">
            <button v-for="tag in tags" :key="tag" @click="emit('tag', tag)">#{{ tag }}</button>
          </div>
          <div v-if="links" class="find-look">
            <a :href="links.credits" target="_blank" rel="noopener noreferrer">摄影与许可 ↗</a>
            <p>选择单品，去平台找相似款</p>
            <div class="search-pieces">
              <button v-for="(tag, i) in post.tags" :key="tag" type="button" :aria-pressed="i === selectedTag" @click="selectedTag = i">{{ tag }}</button>
            </div>
            <a :href="links.notes" target="_blank" rel="noopener noreferrer">小红书穿搭 ↗</a>
            <a :href="links.taobao" target="_blank" rel="noopener noreferrer">淘宝 ↗</a>
            <a :href="links.jd" target="_blank" rel="noopener noreferrer">京东 ↗</a>
          </div>
          <h3 v-if="pieces.length">{{ links && !post.description.startsWith('单品拼搭') ? '替代单品（非原款）' : '穿搭单品' }} · {{ pieces.length }}</h3>
          <button v-for="g in pieces" :key="g.id" class="piece" type="button" :aria-pressed="item?.id === g.id" @click="inspect(g)">
            <span class="picker-thumb" :style="{background: g.surface}">
              <img v-if="g.imageUrl" class="garment-photo" :src="g.imageUrl" :alt="g.name" loading="lazy" />
              <GarmentArt v-else :category="g.category" :color="g.tone" compact />
            </span>
            <span><strong>{{ g.name }}</strong><small>{{ g.category }} · {{ g.color }} · {{ g.season }} · {{ g.style }}</small></span>
          </button>
          <slot name="recreate" />
          <slot name="comments" />
        </div>
        <footer><slot /><button class="primary-button go-compare" @click="emit('compare')">穿搭对比 →</button></footer>
      </div>
    </div>
  </dialog>
</template>
<style scoped>
.search-pieces { display:flex; flex-wrap:wrap; gap:5px; }
.search-pieces button { padding:6px 8px; border:1px solid var(--ink); }
.search-pieces button[aria-pressed=true] { color:var(--panel); background:var(--ink); }
.find-look { margin: 14px 0; font-size: 13px; }
.find-look a { display:inline-block; padding: 7px 0; margin-right:14px; color:var(--ink); text-underline-offset:4px; }
.find-look a:hover { color:var(--accent); }
.find-look p { margin:6px 0 0; }
.slides { display: flex; align-items: center; background: var(--panel); border: 1px solid; gap: 8px; font-size: 12px; position: absolute; bottom: 12px; }
.slides button { font-size: 18px; padding: 6px 12px; }
dialog { width: min(1000px,94vw); max-width: none; max-height: none; border: 0; padding: 0; background: var(--panel); color: var(--ink); overscroll-behavior: contain; }
dialog::backdrop { background: #171410ad; }
.spread { display: grid; grid-template-columns: 55% 45%; height: min(740px,88dvh); border: 2px solid var(--ink); }
.exit { position: absolute; z-index: 3; top: 12px; right: 12px; font-size: 24px; line-height: 32px; background: var(--panel); border: 1px solid; width: 34px; }
.feature { min-height: 0; display: grid; place-items: center; position: relative; background: var(--soft); overflow: hidden; grid-template: minmax(0,1fr) / minmax(0,1fr); }
.feature > img,.feature :deep(.collage) { max-height: 100%; width: 100%; object-fit: contain; }
.reset { position: absolute; bottom: 12px; left: 12px; background: var(--panel); }
.story { display: flex; flex-direction: column; min-height: 0; }
.copy { padding: 24px; overflow: auto; flex: 1; overflow-wrap: anywhere; }
.author-line,.piece,footer,.tags { display: flex; align-items: center; gap: 10px; }
.by-author { display: flex; gap: 8px; align-items: center; justify-content: space-between; padding-right: 32px; }
.author-line { text-align: left; min-width: 0; overflow-wrap: anywhere; }
.author-line .author-avatar { flex: none; }
h2 { margin: 24px 0 10px; font-size: 24px; line-height: 1.3; }
h3 { font-size: 14px; border-top: 1px solid; padding-top: 16px; margin: 22px 0 8px; }
p { white-space: pre-wrap; font-size: 14px; line-height: 1.85; color: var(--muted); }
.tags { flex-wrap: wrap; font-size: 13px; color: #ad311b; }
.tags button:hover { text-decoration: underline; }
.piece { width: 100%; padding: 6px; text-align: left; font-size: 13px; border-bottom: 1px solid #1112; }
.piece:hover,.piece[aria-pressed=true] { background: var(--soft); }
small { display: block; color: var(--muted); }
footer { padding: 14px 20px; border-top: 1px solid; background: var(--panel); }
.go-compare { margin-left: auto; }
@media(max-width:720px) {
  dialog { width: 100vw; height: 100dvh; }
  .spread { display: block; height: auto; border: 0; }
  .exit { position: fixed; }
  .feature { height: min(108vw,58dvh); }
  .story { min-height: 42dvh; }
  .copy { overflow: visible; padding: 18px; }
  footer { position: sticky; bottom: 0; padding: 12px; z-index: 2; }
}
</style>
