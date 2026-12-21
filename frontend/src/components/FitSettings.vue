<script setup lang="ts">
import { ref } from 'vue'
import { styles } from '../styleIntent'
import { wardrobeRequest } from '../wardrobeApi'
import type { Preferences } from '../stylingTools'
const props = defineProps<{ uid: number; value: Preferences }>()
const emit = defineEmits<{ saved: [value: Preferences] }>()
const draft = ref({
  height: props.value.height,
  weight: props.value.weight,
  styles: [...props.value.styles],
})
const busy = ref(false)
const message = ref('')
async function save() {
  busy.value = true
  try {
    const saved = await wardrobeRequest<Preferences>(props.uid, 'ai/preferences', 'PUT', {
      ...draft.value,
      height: draft.value.height || null,
      weight: draft.value.weight || null,
    })
    emit('saved', saved)
    message.value = '偏好已保存，下次搭配时生效。'
  } catch {
    message.value = '未能保存，请重试。'
  } finally {
    busy.value = false
  }
}
</script>
<template>
  <details class="fit">
    <summary>搭配偏好 · {{ value.styles.join('、') || '未设置' }}</summary>
    <form @submit.prevent="save" @input="message = ''">
      <p>可多选。符合本次需求时，优先推荐你喜欢的风格。</p>
      <div class="style-list">
        <label v-for="s in styles" :key="s"
          ><input type="checkbox" v-model="draft.styles" :value="s" />{{ s }}</label
        >
      </div>
      <div class="metrics">
        <label
          >身高（厘米）<input
            type="number"
            min="50"
            max="250"
            v-model.number="draft.height"
            placeholder="选填"
        /></label>
        <label
          >体重（公斤）<input
            type="number"
            min="10"
            max="300"
            step="0.1"
            v-model.number="draft.weight"
            placeholder="选填"
        /></label>
      </div>
      <p>
        身高体重随账号私密保存，用于商品尺码核对，不随偏好发送给
        AI。清空后保存即可删除。风格偏好会用于云端排序。
      </p>
      <button class="primary-button" :disabled="busy">保存偏好</button>
      <span role="status">{{ message }}</span>
    </form>
  </details>
</template>
<style scoped>
.fit {
  padding: 16px 0;
  border-bottom: 1px solid;
  font-size: 14px;
}
summary {
  cursor: pointer;
  font-weight: 700;
}
.style-list,
.metrics {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  margin: 12px 0;
}
.style-list label {
  display: flex;
  gap: 4px;
  align-items: center;
}
.style-list input {
  width: 16px;
  height: 16px;
  accent-color: var(--accent);
}
.metrics label {
  flex: 1;
  min-width: 125px;
}
.metrics input {
  display: block;
  padding: 9px;
  width: 100%;
  border: 1px solid;
  margin-top: 6px;
}
p {
  color: var(--muted);
  line-height: 1.65;
}
</style>
