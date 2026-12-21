<script setup lang="ts">
import { computed, ref } from 'vue'
import { purchaseCheck, type Preferences } from '../stylingTools'
import type { Garment } from '../outfitTypes'
const props = defineProps<{
  product: Garment
  items: Garment[]
  prefs: Preferences
  guest: boolean
}>()
const check = computed(() => purchaseCheck(props.product, props.items))
const ranges = ref<Record<string, number[]>>({ height: [], weight: [] })
const measures = computed(() =>
  [
    { key: 'height', label: '身高 cm', value: props.prefs.height },
    { key: 'weight', label: '体重 kg', value: props.prefs.weight },
  ].filter((m) => m.value),
)
function assess(key: string, value: number | null) {
  const [low, high] = ranges.value[key]!
  if (!low || !high || !value) return ''
  if (low > high) return '请检查上下限'
  return value >= low && value <= high ? '在建议范围内' : '超出建议范围，建议试穿或换码'
}
</script>
<template>
  <aside class="purchase">
    <strong
      >买前参考 · {{ guest ? '演示衣橱' : '我的衣橱' }}有 {{ check.matches.length }} 件可搭</strong
    >
    <p>{{ check.similar ? '同色同类已有 ' + check.similar + ' 件。' : '' }}{{ check.tip }}</p>
    <details v-if="check.matches.length">
      <summary>查看可搭单品</summary>
      {{ check.matches.map((g) => g.name).join('、') }}
    </details>
    <small>按共同季节和品类统计可组成整套的单品，未考虑价格和实际版型。</small>
    <details v-if="measures.length">
      <summary>用商家尺码表核对身高体重</summary>
      <p>输入同一尺码的建议范围。结果只作参考，合身程度还要看围度与剪裁。</p>
      <div v-for="m in measures" :key="m.key">
        {{ m.label }} · {{ m.value }}
        <input
          v-model.number="ranges[m.key]![0]"
          type="number"
          :aria-label="m.label + '下限'"
          placeholder="下限"
        />
        至
        <input
          v-model.number="ranges[m.key]![1]"
          type="number"
          :aria-label="m.label + '上限'"
          placeholder="上限"
        />
        <b>{{ assess(m.key, m.value) }}</b>
      </div>
    </details>
    <small v-else-if="!guest">在「我的 → 搭配偏好」填写身高或体重，可核对商家尺码表。</small>
  </aside>
</template>
<style scoped>
.purchase {
  max-width: 850px;
  margin: 0 auto 24px;
  padding: 18px 22px;
  background: var(--panel);
  border: 1px solid;
  border-left: 5px solid var(--accent);
  line-height: 1.7;
}
p {
  margin: 6px 0;
}
small {
  display: block;
  color: var(--muted);
}
summary {
  cursor: pointer;
  font-weight: 600;
}
details {
  font-size: 14px;
  margin: 8px 0;
}
input {
  width: 72px;
  padding: 5px;
  margin: 4px;
  border: 1px solid;
}
</style>
