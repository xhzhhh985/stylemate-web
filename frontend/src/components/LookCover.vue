<script setup lang="ts">
import type { Outfit } from '../outfitTypes'
import GarmentArt from './GarmentArt.vue'
defineProps<{ post: Outfit; large?: boolean }>()
</script>
<template>
  <img v-if="post.imageUrl" class="look-photo" :src="post.imageUrl" :alt="post.title" :loading="large ? 'eager' : 'lazy'" />
  <div v-else class="collage" :class="'count-' + Math.min(4, post.garments.length)">
    <div v-for="item in post.garments.slice(0,4)" :key="item.id" :style="{background: item.surface}">
      <img v-if="item.imageUrl" :src="item.imageUrl" :alt="item.name" loading="lazy" />
      <GarmentArt v-else :category="item.category" :color="item.tone" compact />
    </div>
  </div>
</template>
<style scoped>
.look-photo { display: block; width: 100%; height: auto; object-fit: contain; }
.collage { display: grid; width: 100%; grid-template-columns: repeat(2,minmax(0,1fr)); grid-auto-rows: minmax(0,1fr); gap: 2px; aspect-ratio: 1; }
.collage > div { display: grid; place-items: center; min-height: 0; overflow: hidden; }
.collage img,.collage svg { width: 100%; height: 100%; min-height: 0; object-fit: contain; }
.count-2 { aspect-ratio: 1.32; }
.count-3 { aspect-ratio: 4/5; grid-template-rows: 3fr 2fr; }
.count-3 > :first-child { grid-column: span 2; }
</style>
