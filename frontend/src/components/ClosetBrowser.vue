<script setup lang="ts">
import { computed, onMounted, onUnmounted, reactive, ref, watch } from 'vue'
import { batchSize, categories, initialFilters, previews, selectGarments } from '../closet'
import type { Garment } from '../outfitTypes'
import GarmentArt from './GarmentArt.vue'

const props = defineProps<{
  items: Garment[]
  selected?: number[]
  replacing?: boolean
  preferred?: string
}>()
defineEmits<{ choose: [item: Garment]; remove: [item: Garment]; match: [item: Garment]; add: [] }>()
const picker = computed(() => !!props.selected)
const root = ref<HTMLElement>()
const list = ref<HTMLElement>()
const columns = ref(6)
const filters = reactive(initialFilters())
const showFilters = ref(false)
const applied = computed(() => [
  filters.season && (filters.season === '四季' ? '四季' : filters.season + '季'),
  filters.color, filters.style, filters.oldest && '最早添加',
].filter(Boolean))
const limit = ref(batchSize)
const expanded = ref(false)
const filtered = computed(() => !!(filters.query.trim() || filters.season || filters.color || filters.style))
const overview = computed(() => !picker.value && !expanded.value && !filters.category && !filtered.value && !filters.oldest)
const results = computed(() => selectGarments(props.items, filters))
const groups = computed(() => overview.value ? previews(props.items, columns.value) : [{
  category: filters.category, label: filters.category || (filtered.value ? '筛选结果' : '全部衣物'),
  total: results.value.length, items: results.value.slice(0, limit.value),
}])
const fields = [
  { key: 'season', label: '季节' }, { key: 'color', label: '颜色' }, { key: 'style', label: '风格' },
] as const
const options = computed(() => fields.map(field => ({
  ...field, values: field.key==='season'?['春','夏','秋','冬','四季']: [...new Set([...props.items.map(g => g[field.key]), filters[field.key]].filter(Boolean))],
})))
watch(filters, () => {
  limit.value = batchSize
  if (list.value) list.value.scrollTop = 0
})
function reset() {
  expanded.value = false
  limit.value = batchSize
  Object.assign(filters, initialFilters())
}
function browse(category: string, fromSection = false) {
  filters.category = category
  expanded.value = !category && fromSection
  limit.value = batchSize
  if (fromSection) root.value?.scrollIntoView({ block: 'start' })
}
watch(() => props.preferred, category => {
  if (category) {
    reset()
    filters.category = category
  }
}, { immediate: true })
const observer = new ResizeObserver(([entry]) => {
  if (!entry || !entry.contentRect.width) return
  const width = entry.contentRect.width
  columns.value = Math.min(6, Math.max(2, Math.floor((width + 12) / (picker.value ? 134 : 172))))
})
onMounted(() => observer.observe(root.value!))
onUnmounted(() => observer.disconnect())
defineExpose({ focus: () => {
  root.value?.scrollIntoView({ block: 'center' })
  root.value?.querySelector('input')?.focus({ preventScroll: true })
} })
</script>

<template>
  <div ref="root" class="closet" :class="{ picker }" :style="{ '--cols': columns }">
    <div v-if="!items.length" class="empty-state">
      <h3>衣橱还是空的</h3>
      <button v-if="!picker" class="primary-button" type="button" @click="$emit('add')">录入第一件衣物</button>
      <p v-else>请先在我的衣橱录入衣物。</p>
    </div>
    <template v-else>
      <div class="closet-tools">
        <div class="kinds" role="group" aria-label="衣物分类">
          <button v-for="kind in ['', ...categories]" :key="kind" type="button"
            :aria-pressed="filters.category === kind" @click="browse(kind)">{{ kind || '全部' }}</button>
        </div>
        <div class="facets" :class="{ expanded: showFilters }">
          <input v-model="filters.query" type="search" placeholder="搜索衣物，如秋季黑色外套" aria-label="搜索衣物" @keydown.enter.prevent />
          <button class="toggle" type="button" :aria-expanded="showFilters" @click="showFilters = !showFilters">
            {{ showFilters ? '收起 −' : '筛选 +' }}
          </button>
          <select v-for="o in options" :key="o.key" v-model="filters[o.key]" :aria-label="o.label">
            <option value="">{{ o.label }}</option>
            <option v-for="v in o.values" :key="v" :value="v">{{ v }}</option>
          </select>
          <select v-model="filters.oldest" aria-label="衣物排序">
            <option :value="false">最近添加</option><option :value="true">最早添加</option>
          </select>
          <span v-if="applied.length" class="summary">{{ applied.join(' · ') }}</span>
          <button v-if="filtered || filters.oldest" type="button" class="clear" @click="reset">重置</button>
        </div>
      </div>
      <div v-if="!results.length" class="none">
        没有找到符合条件的衣物
        <button type="button" class="clear" @click="reset">查看全部衣物 →</button>
      </div>
      <div v-else ref="list" class="shelves">
        <section v-for="group in groups" :key="group.label" class="shelf">
          <div class="shelf-heading">
            <strong>{{ group.label }}</strong><span>{{ overview && !group.category ? '衣橱共 ' : '' }}{{ group.total }} 件</span>
            <button v-if="overview && group.total > columns" type="button" @click="browse(group.category, true)">查看全部 →</button>
            <button v-else-if="!picker && !overview" type="button" @click="reset">← 返回概览</button>
          </div>
          <div class="pieces">
            <article v-for="g in group.items" :key="g.id" class="piece-card">
              <button type="button" class="tile" :aria-pressed="picker ? selected?.includes(g.id) : undefined"
                :aria-label="(picker ? '选择' : '编辑') + g.name" :disabled="replacing && selected?.includes(g.id)" @click="$emit('choose', g)">
                <span class="photo" :style="{ background: g.surface }">
                  <img v-if="g.imageUrl" :src="g.imageUrl" :alt="g.name" loading="lazy" />
                  <GarmentArt v-else :category="g.category" :color="g.tone" compact />
                  <b v-if="selected?.includes(g.id)">✓</b>
                </span>
                <strong>{{ g.name }}</strong>
                <small>{{ [g.color, g.season, g.style].filter(Boolean).join(' · ') }}</small>
              </button>
              <div v-if="!picker" class="actions">
                <button type="button" @click="$emit('match', g)">找搭配 ↗</button>
                <button type="button" :aria-label="'删除' + g.name" @click="$emit('remove', g)">删除</button>
              </div>
            </article>
          </div>
        </section>
        <button v-if="!overview && results.length > limit" class="more" type="button" @click="limit += batchSize">
          加载更多 · {{ limit }} / {{ results.length }}
        </button>
      </div>
    </template>
  </div>
</template>
<style scoped>
.photo:has(:is(img[src^="/inspiration/"],img[src^="/src/localGoods/"])) { background: #f2f0eb !important; }
.photo :is(img[src^="/inspiration/"],img[src^="/src/localGoods/"]) { padding: 5%; }
.closet { min-width: 0; container-type: inline-size; scroll-margin-top: 78px; }
.closet-tools { display: flex; justify-content: space-between; gap: 12px; flex-wrap: wrap; border-bottom: 1px solid; padding-bottom: 16px; }
.kinds,.facets,.shelf-heading,.actions { display: flex; align-items: center; gap: 6px; }
.kinds,.facets { flex-wrap: wrap; }
.kinds button,.facets input,.facets select,.more {
  width: auto; min-width: 0; height: 36px; padding: 0 10px; border: 1px solid; background: var(--panel); font-size: 13px;
}
.kinds button[aria-pressed=true],.kinds button:hover,.more:hover { color: var(--panel); background: var(--ink); border-color: var(--ink); }
.facets { flex: 1 1 530px; }
.facets input { flex: 1 1 170px; }
.facets select { max-width: 130px; padding: 0 5px; }
.clear,.shelf-heading button,.actions button { font-size: 12px; font-weight: bold; }
.clear,.actions button:first-child,.shelf-heading button:hover { color: var(--danger); }
.none { padding: 32px 0; text-align: center; }
.shelf-heading { gap: 10px; margin: 26px 0 12px; }
.shelf-heading strong { font-size: 18px; line-height: 1.1; padding-left: 9px; border-left: 4px solid var(--accent); }
.shelf-heading span { color: var(--muted); font-size: 12px; }
.shelf-heading button { margin-left: auto; }
.pieces { display: grid; grid-template-columns: repeat(var(--cols), minmax(0,1fr)); gap: 16px 12px; }
.piece-card { min-width: 0; background: var(--panel); border: 1px solid #1114; }
.piece-card:hover,.piece-card:focus-within { border-color: var(--ink); box-shadow: 2px 2px var(--ink); }
.tile { display: block; width: 100%; text-align: left; padding: 0 0 8px; }
.photo { display: grid; place-items: center; position: relative; aspect-ratio: 1.12; overflow: hidden; }
.photo img,.photo svg { position: absolute; width: 100%; height: 100%; object-fit: contain; }
.tile strong,.tile small { display: block; margin: 7px 9px 0; white-space: nowrap; text-overflow: ellipsis; overflow: hidden; }
.tile small { font-size: 11px; color: var(--muted); margin-top: 2px; }
.actions { margin: 0 9px; border-top: 1px solid #1112; justify-content: space-between; }
.actions button { padding: 7px 0; }
.actions button:last-child { color: var(--muted); font-weight: normal; }
.actions button:hover { text-decoration: underline; }
.more { display: block; margin: 16px auto 4px; }
.picker .shelves { max-height: min(48vh,420px); overflow: auto; padding: 0 5px 4px 0; }
.picker .shelf-heading { margin: 12px 0; }
.picker .shelf-heading strong { font-size: 14px; }
.picker .tile { font-size: 13px; }
.tile[aria-pressed=true] { outline: 2px solid var(--accent); outline-offset: -2px; }
.photo b { position: absolute; right: 5px; top: 5px; width: 22px; text-align: center; background: var(--accent); color: white; }
.toggle,.summary { display: none; }
@container (max-width: 600px) {
  .closet-tools { gap: 8px; padding-bottom: 10px; }
  .facets { display: grid; grid-template-columns: repeat(4,minmax(0,1fr)); }
  .facets input { width: 100%; grid-column: span 3; font-size: 16px; height: 44px; }
  .facets select { grid-column: span 2; max-width: none; font-size: 16px; height: 44px; }
  .facets:not(.expanded) select, .expanded .summary { display: none; }
  .toggle { display: block; border: 1px solid; font-size: 13px; min-height: 44px; }
  .toggle[aria-expanded=true] { background: var(--ink); color: var(--panel); }
  .summary { display: block; grid-column: span 3; font-size: 13px; overflow-wrap: anywhere; }
  .clear { grid-column: 4; }
  .kinds { flex-wrap: nowrap; width: 100%; overflow: auto; gap: 4px; }
  .kinds button { flex: 1 0 auto; padding: 0 5px; height: 40px; font-size: 13px; }
  .clear,.shelf-heading button,.actions button,.more { min-height: 40px; min-width: 40px; }
  .shelf-heading { flex-wrap: wrap; }
  .pieces { gap: 10px 8px; }
  .shelf-heading { margin: 10px 0 6px; }
  .shelf-heading strong { font-size: 16px; }
}
@container (max-width: 330px) {
  .kinds { gap: 3px; }
  .kinds button { padding: 0 3px; font-size: 12px; }
  .facets input { text-overflow: ellipsis; }
}
</style>
