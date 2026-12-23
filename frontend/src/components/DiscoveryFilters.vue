<script setup lang="ts">
import { colors } from '../labels'
import { computed, ref } from 'vue'
import type { Filters } from '../discovery'
const filters = defineModel<Filters>({ required: true })
defineProps<{ recommended: boolean }>()
const personalized = defineModel<boolean>('personalized', {default:false})
const more = ref(false)
const options = [
  { key: 'season', label: '季节', values: ['春','夏','秋','冬','四季'] },
  { key: 'color', label: '颜色', values: colors },
  { key: 'category', label: '品类', values: ['上衣','下装','连衣裙','外套','鞋子','配饰'] },
] as const
const active = computed(() => options.map(o => filters.value[o.key]).filter(Boolean))
function setOrder(value:string) {
  personalized.value = value === 'personal'
  filters.value.sort = value === 'likes' ? 'likes' : 'latest'
}
</script>
<template>
  <div class="discover">
    <div class="channel-row" :class="{ expanded: more }">
      <button v-for="name in ['','通勤','休闲','运动','简约','复古']" :key="name" type="button"
        :aria-pressed="filters.style === name" @click="filters.style = name">{{ name || '全部' }}</button>
      <button type="button" class="more" :aria-expanded="more" @click="more = !more">{{ !more && filters.sort === 'likes' ? '最热' : !more && filters.style ? filters.style : '筛选' }}{{ more ? ' −' : ' +' }}</button>
      <select :value="recommended && personalized ? 'personal' : filters.sort" aria-label="排序"
        @change="setOrder(($event.target as HTMLSelectElement).value)">
        <option v-if="recommended" value="personal">为你推荐</option><option value="latest">最新发布</option><option value="likes">最多点赞</option></select>
    </div>
    <div v-if="more || active.length" class="refine">
      <template v-if="more">
        <label v-for="o in options" :key="o.key">{{ o.label }}
          <select v-model="filters[o.key]"><option value="">全部</option><option v-for="v in o.values" :key="v">{{ v }}</option></select>
        </label>
      </template>
      <span v-else>{{ active.join(' / ') }}</span>
      <button type="button" class="text-button" @click="filters.style = filters.season = filters.color = filters.category = ''">清除筛选</button>
    </div>
  </div>
</template>
<style scoped>
.discover { margin: 18px 0; border-block: 1px solid var(--ink); }
.channel-row, .refine { display: flex; flex-wrap: wrap; align-items: center; gap: 6px clamp(10px,2vw,26px); padding: 9px 0; font-size: 13px; }
.channel-row button { padding: 4px 0; font-weight: 600; }
.channel-row button[aria-pressed=true] { color: #b52c15; box-shadow: 0 2px currentColor; }
select { background: var(--panel); border: 1px solid var(--ink); padding: 5px; font-size: 12px; }
.channel-row select { margin-left: auto; }
.refine { border-top: 1px dashed var(--faint); }
.refine select { margin-left: 5px; }
@media(max-width:560px) { .channel-row, .refine { font-size: 12px; gap: 7px 12px; } }
@media (max-width: 560px) {
  .discover { position:relative; margin:0; border:0; }
  .channel-row:not(.expanded) { padding:0; }
  .channel-row:not(.expanded) button:not(.more) { display:none; }
  .channel-row .more { position:absolute; right:0; top:-44px; width:68px; height:44px; border:1px solid var(--ink); background:var(--panel); }
  .channel-row.expanded { padding:6px 0; }
  .refine { border:0; }
  .channel-row { padding: 2px 0; gap: 4px; justify-content: space-between; }
  .channel-row button { flex: 1 0 auto; min-height: 42px; font-size: 13px; }
  .channel-row:not(.expanded) select { display: none; }
  .channel-row select { width: 100%; margin: 4px 0; }
  select { min-height: 42px; font-size: 16px; }
  .refine { display: grid; grid-template-columns: 1fr 1fr; }
  .refine label { display: grid; grid-template-columns: auto 1fr; align-items: center; }
  .refine span { grid-column: 1 / -1; }
}
</style>
