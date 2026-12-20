<script setup lang="ts">
defineProps<{ name: string }>()
const paths: Record<string, string> = {
  home: 'M3 10L12 3L21 10V21H15V14H9V21H3Z',
  hanger: 'M9 6a3 3 0 1 1 4.5 2.6L12 10v2L2 18v2h20v-2l-10-6',
  magic: 'M10 3Q10 12 2 13Q10 14 10 22Q11 14 19 13Q11 12 10 3ZM19 2v6M16 5h6',
  people: 'M3 3h7v10H3zM14 3h7v6h-7zM3 17h7v4H3zM14 13h7v8h-7z',
  me: 'M5 21v-2a7 6 0 0 1 14 0v2M12 3a4 4 0 1 1 0 8a4 4 0 1 1 0-8',
  image: 'M3 4H21V20H3ZM3 17L9 11l4 4 3-3 5 5M16 8a1 1 0 1 1-2 0a1 1 0 1 1 2 0',
  arrow: 'M3 12h17m-7-7 7 7-7 7',
  up: 'M12 21V3m-8 8 8-8 8 8',
  close: 'M5 5l14 14M5 19 19 5',
  save: 'M5 3H19V21L12 16L5 21Z',
  plus: 'M12 4v16M4 12h16',
  check: 'M4 12l5 5L20 6',
  back: 'M21 12H3M10 5l-7 7 7 7',
  swap: 'M3 8h17l-5-5M21 16H4l5 5',
  reload: 'M20 10a8 8 0 1 0 0 5M20 4v6h-6',
}
</script>
<template>
  <svg v-if="name === 'star'" viewBox="0 0 100 100" class="star" aria-hidden="true">
    <rect
      v-for="n in 6"
      :key="n"
      fill="currentColor"
      x="44"
      y="2"
      width="12"
      height="96"
      :transform="'rotate(' + n * 30 + ' 50 50)'"
    />
  </svg>
  <svg
    v-else
    class="ic"
    aria-hidden="true"
    viewBox="0 0 24 24"
    stroke="currentColor"
    fill="none"
    stroke-width="1.9"
    stroke-linecap="round"
    stroke-linejoin="round"
  >
    <path :d="paths[name]" />
  </svg>
</template>
<style scoped>
.star {
  width: 1em;
  color: var(--accent);
  flex: none;
}
.ic {
  width: 20px;
  height: 20px;
  flex: none;
}
</style>
