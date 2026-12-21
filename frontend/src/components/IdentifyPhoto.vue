<script setup lang="ts">
import { packSeasons } from '../labels'
import { ref, watch } from 'vue'
import { wardrobeRequest } from '../wardrobeApi'
import type { Garment } from '../outfitTypes'
type Tags = Partial<Pick<Garment, 'category' | 'color' | 'name' | 'style'>> & {
  seasons: string[]
  status: string
}
const props = defineProps<{ uid?: number; image: string; purpose: 'product' | 'garment' }>()
const emit = defineEmits<{ apply: [tags: Partial<Garment>]; blocked: [value: boolean] }>()
const busy = ref(false)
const message = ref('')
let sequence = 0
watch(
  () => [props.image, props.uid],
  () => {
    sequence++
    busy.value = false
    message.value = ''
  },
)
async function identify() {
  const ticket = ++sequence
  busy.value = true
  message.value = ''
  try {
    const { source, tags } = await wardrobeRequest<{ source: string; tags?: Tags }>(
      props.uid,
      !props.uid && props.purpose === 'product' ? 'ai/guest/identify' : 'ai/identify',
      'POST',
      { image: props.image, purpose: props.purpose },
    )
    if (ticket !== sequence) return
    if (!tags) {
      message.value =
        source === 'limited'
          ? '识别繁忙，请稍后重试或手填。'
          : 'AI 未配置或暂时不可用，请手动填写。'
      return
    }
    if (tags.status !== 'ok') {
      emit('blocked', true)
      message.value =
        tags.status === 'multiple' ? '请裁剪到一件衣物再试。' : '未识别到衣物，请换图。'
      return
    }
    const { status, seasons, ...fields } = tags
    const patch: Partial<Garment> = { ...fields }
    if (!patch.name) delete patch.name
    if (seasons.length) patch.season = packSeasons(seasons)
    emit('blocked', false)
    emit('apply', patch)
    message.value =
      (source === 'mock' ? '模拟数据，未分析图片。' : '请核对识别结果。') +
      (seasons.length > 1 ? '建议 ' + seasons.join('、') + '，已勾选适用季节。' : '') +
      (Object.keys(patch).length < 5 ? '未确定的项目保留原值，请手动确认。' : '')
  } catch (e) {
    message.value = (e as Error).message
  } finally {
    if (ticket === sequence) busy.value = false
  }
}
</script>
<template>
  <div v-if="image.startsWith('data:')" class="full recognition">
    <button type="button" class="outline-button" :disabled="busy" @click="identify">
      {{ busy ? '识别中…' : 'AI 识别' }}
    </button>
    <small>启用云端时，点击仅将这张图发送给当前 AI 服务商。也可直接手填。</small>
    <strong role="status">{{ message }}</strong>
  </div>
</template>
<style scoped>
.recognition {
  display: grid;
  gap: 0.5rem;
  margin: 0.75rem 0;
  justify-items: start;
  font-size: 0.88rem;
}
.recognition strong {
  color: #a82d15;
}
</style>
