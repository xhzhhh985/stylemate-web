<script setup lang="ts">
import { onMounted, onUnmounted, ref } from 'vue'
import type { Outfit } from '../outfitTypes'
import LookSpread from './LookSpread.vue'
import LookCover from './LookCover.vue'
const props = defineProps<{ curated?: boolean; post: Outfit; personal: boolean; avatar?: string | null }>()
defineEmits<{ open: []; author: [] }>()
const card = ref<HTMLElement>()
const span = ref(80)
let observer: ResizeObserver
onMounted(() => {
  if (props.curated) return
  observer = new ResizeObserver(() => {
    const height = card.value?.offsetHeight
    if (height) span.value = Math.ceil((height + 18) / 4)
  })
  observer.observe(card.value!)
})
onUnmounted(() => observer?.disconnect())
</script>
<template>
  <article ref="card" class="look-card" :class="{curated}" :style="curated ? undefined : {gridRowEnd: 'span ' + span}">
    <button type="button" class="post-open" :aria-label="(personal ? '编辑穿搭：' : '查看穿搭：') + post.title" @click="$emit('open')">
      <div v-if="post.demo && !post.imageUrl" class="sample-cover" :style="{ background: post.garments[0]?.surface }">
        <LookSpread :look="post" />
      </div>
      <LookCover v-else :post="post" />
      <span v-if="post.gallery?.length" class="photo-count">▧ {{ post.gallery.length + 1 }}</span>
      <h2>{{ post.title }}</h2>
    </button>
    <div v-if="post.demo && !curated" class="sample-meta"><template v-if="post.cut">{{post.cut}} · </template>{{ post.season }}季 · {{ post.scene }}<template v-if="post.scene !== post.style"> · {{ post.style }}</template></div>
    <div v-else-if="!post.demo" class="byline">
      <button type="button" class="creator" :disabled="!post.ownerId" @click="$emit('author')">
        <span class="author-avatar"><img v-if="avatar" :src="avatar" loading="lazy" alt="" /><span v-else>{{ post.author[0] }}</span></span>
        <span>{{ post.author }}</span>
      </button>
      <small v-if="post.withdrawn">已撤回</small>
      <slot name="reactions" />
    </div>
    <slot />
  </article>
</template>
<style scoped>
.post-open { position: relative; width: 100%; }
.sample-cover { aspect-ratio: 1; padding: 5%; }
.look-card:nth-child(3n+2) .sample-cover { aspect-ratio: 4/5; }
.sample-meta { margin: 0 10px 10px; color: var(--muted); font-size: 12px; }
.photo-count { position: absolute; top: 8px; right: 8px; background: #111c; color: white; font-size: 12px; padding: 2px 6px; }
.look-card { align-self: start; min-width: 0; background: var(--panel); border: 1px solid #17151138; transition: border-color .15s, box-shadow .15s; }
.look-card:hover,.look-card:focus-within { border-color: var(--ink); box-shadow: 3px 3px var(--ink); }
.post-open:hover { box-shadow: none; }
h2 { font-size: 15px; line-height: 1.45; margin: 10px 12px 5px; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; overflow-wrap: anywhere; }
.byline,.creator { display: flex; align-items: center; min-width: 0; gap: 6px; font-size: 12px; }
.byline { padding: 0 12px 9px; color: var(--muted); }
.creator { flex: 1; }
.creator > span:last-child { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.creator:enabled:hover { text-decoration: underline; }
.creator:disabled { cursor: default; }
.author-avatar { flex: none; border: 1px solid var(--ink); width: 23px; height: 23px; }
@media(max-width:600px){
  h2 { margin: 8px 7px 3px; font-size: 13px; }
  .byline { padding: 0 7px 6px; gap: 3px; flex-wrap: wrap; }
  .creator { gap: 4px; font-size: 11px; }
  .author-avatar { width: 19px; height: 19px; }
}

.look-card.curated { border: none; background: transparent; box-shadow: none; }
.curated .post-open { display: block; text-align: left; }
.curated :deep(.look-photo) { aspect-ratio: 4/5; object-fit: contain; }
.look-card.curated .sample-cover { aspect-ratio: 4/5; }
.curated h2 { margin: 10px 0 4px; }
.curated .sample-meta { margin: 0; }
.curated:hover h2 { color: var(--accent); }
</style>
