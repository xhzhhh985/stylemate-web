<script setup lang="ts">
defineProps<{ liked: boolean; favorite: boolean; count: number; busy: boolean; full?: boolean }>()
defineEmits<{ react: [kind: 'like' | 'favorite'] }>()
</script>
<template>
  <div class="reactions">
    <button :disabled="busy" :aria-pressed="liked" :aria-label="liked ? '取消点赞' : '点赞'" @click="$emit('react','like')">
      <span>{{ liked ? '♥' : '♡' }}</span>{{ full ? '点赞 ' : '' }}{{ count }}
    </button>
    <button :disabled="busy" :aria-pressed="favorite" :aria-label="favorite ? '取消收藏' : '收藏'" @click="$emit('react','favorite')">
      <span>{{ favorite ? '★' : '☆' }}</span>{{ full ? (favorite ? '已收藏' : '收藏') : '' }}
    </button>
  </div>
</template>
<style scoped>
.reactions,button { display: inline-flex; align-items: center; gap: 4px; font-size: 12px; white-space: nowrap; }
button { padding: 4px 2px; }
span { font: 19px/1.25 sans-serif; }
button:hover,button[aria-pressed=true] { color: #ae2a16; }
@media(max-width:480px) { .reactions,button { font-size: 11px; gap: 2px; } span { font-size: 17px; } }
</style>
