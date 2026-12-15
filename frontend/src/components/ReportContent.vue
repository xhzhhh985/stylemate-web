<script setup lang="ts">
import { ref } from 'vue'
import { wardrobeRequest } from '../wardrobeApi'
const props = defineProps<{ userId: number; postId: number; commentId?: number }>()
const open = ref(false)
const reason = ref('')
const busy = ref(false)
const sent = ref(false)
const error = ref('')
async function send() {
  if (!reason.value.trim() || busy.value) return
  busy.value = true
  try {
    await wardrobeRequest(props.userId, 'community/outfits/' + props.postId + '/reports', 'POST',
      { commentId: props.commentId, reason: reason.value.trim() })
    sent.value = true
  } catch (e) {
    error.value = e instanceof Error ? e.message : '提交失败，请重试'
  } finally { busy.value = false }
}
</script>
<template>
  <small v-if="sent" role="status">已提交举报</small>
  <form v-else-if="open" class="report" @submit.prevent="send">
    <input v-model="reason" required maxlength="200" placeholder="请写明举报原因" aria-label="举报原因" />
    <button type="button" :disabled="busy" @click="open = false">取消</button>
    <button :disabled="busy || !reason.trim()">提交举报</button>
    <span v-if="error" role="alert">{{ error }}</span>
  </form>
  <button v-else type="button" class="flag" @click="open = true">{{ commentId ? '举报' : '举报这套穿搭' }}</button>
</template>
<style scoped>
.flag,small,.report { font-size: 12px; color: var(--muted); }
.flag { padding: 6px 0; }
.report { display: flex; flex-wrap: wrap; gap: 8px; width: 100%; margin: 8px 0; }
input { background: var(--panel); border: 1px solid; min-width: 0; padding: 6px; flex: 1 1 140px; }
button:last-child,[role=alert] { color: var(--danger); }
</style>
