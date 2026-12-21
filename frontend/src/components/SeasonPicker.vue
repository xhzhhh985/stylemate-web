<script setup lang="ts">
import { seasons, packSeasons } from '../labels'
const value = defineModel<string>({ required: true })
function toggle(s: string) {
  if (s === '四季') {
    value.value = s
    return
  }
  const current = value.value === '四季' ? [] : value.value.split('')
  value.value =
    packSeasons(current.includes(s) ? current.filter((x) => x !== s) : [...current, s]) || s
}
</script>
<template>
  <div class="season-field">
    季节 <small>可多选</small>
    <div role="group" aria-label="适用季节">
      <button
        v-for="s in [...seasons, '四季']"
        :key="s"
        type="button"
        :aria-pressed="value.includes(s)"
        @click="toggle(s)"
      >
        {{ s }}
      </button>
    </div>
  </div>
</template>
<style scoped>
.season-field {
  font-size: 13px;
  font-weight: 600;
  grid-column: 1/-1;
}
small {
  font-weight: 400;
  color: var(--muted);
}
.season-field div {
  display: flex;
  gap: 6px;
  margin-top: 6px;
}
.season-field button {
  flex: 1;
  padding: 9px 2px;
  border: 1px solid var(--ink);
  font-size: 14px;
}
button[aria-pressed='true'] {
  background: var(--ink);
  color: white;
}
</style>
