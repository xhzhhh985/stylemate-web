<script setup lang="ts">
import { ref } from 'vue'
import { channels, inChannel, cuts, routines, type Taste } from '../lookRanking'
import type { Outfit } from '../outfitTypes'
import { seasons } from '../labels'
import { styles } from '../styleIntent'

const props = defineProps<{ compact?: boolean; samples: Outfit[]; photos: boolean; taste: Taste }>()
const emit = defineEmits<{ save: [taste: Taste] }>()
const cut = defineModel<string>('cut', { required: true })
const channel = defineModel<string>('channel', { required: true })
const dialog = ref<HTMLDialogElement>()
const draft = ref<Taste>({ cut: '', styles: [], views: [] })
function configure() {
  draft.value = { ...props.taste, styles: [...props.taste.styles] }
  dialog.value?.showModal()
}
function save() {
  emit('save', draft.value)
  dialog.value?.close()
}
</script>
<template>
  <div class="tools">
    <div class="segments">
      <template v-if="photos && !compact">
        <button type="button" v-for="name in ['', ...cuts]" :key="name"
          :aria-pressed="cut === name" @click="cut = name">{{ name || '全部' }}</button>
      </template>
      <button class="configure" type="button" @click="configure">推荐偏好</button>
    </div>
    <div v-if="!compact" class="scenes">
      <button v-for="name in Object.keys(channels).filter(c => c !== '上班' && samples.some(p => p.demo && inChannel(p,c)))" type="button" :key="name"
        :aria-pressed="channel === name" @click="channel = channel === name ? '' : name">{{ name }}</button>
    </div>
  </div>
  <dialog ref="dialog" aria-label="推荐偏好" @click.self="dialog?.close()">
    <form @submit.prevent="save">
      <h2>你平时喜欢怎么穿？</h2>
      <p>偏好只影响推荐顺序，保存在此浏览器，随时可以修改。</p>
      <h3 v-if="photos">优先看</h3>
      <div v-if="photos" class="segments">
        <button v-for="name in ['', ...cuts]" :key="name" type="button"
          :aria-pressed="draft.cut === name" @click="draft.cut = name">{{ name || '不限' }}</button>
      </div>
      <h3>优先推荐哪个季节？</h3>
      <div class="segments">
        <button v-for="name in ['', ...seasons]" :key="name" type="button"
          :aria-pressed="(draft.season || '') === name" @click="draft.season = name">{{ name || '当季' }}</button>
      </div>
      <h3>平时去哪里？</h3>
      <div class="segments">
        <button v-for="name in ['', ...routines]" :key="name" type="button"
          :aria-pressed="(draft.routine || '') === name" @click="draft.routine = name">{{ name || '不限' }}</button>
      </div>
      <h3>喜欢的风格 · 可多选</h3>
      <div class="choices">
        <label v-for="name in styles" :key="name">
          <input v-model="draft.styles" type="checkbox" :value="name" /> {{ name }}
        </label>
      </div>
      <p>也会参考衣橱、互动和最近浏览的风格。未选风格时沿用账号偏好。</p>
      <button type="button" class="text-button" @click="draft.views=[]">{{ draft.views.length ? '清除本机浏览偏好' : '没有浏览记录' }}</button>
      <footer>
        <button type="button" class="outline-button" @click="dialog?.close()">暂不设置</button>
        <button class="primary-button">保存偏好</button>
      </footer>
    </form>
  </dialog>
</template>
<style scoped>
.segments,.scenes,.choices,footer { display:flex; align-items:center; flex-wrap:wrap; gap:6px; }
.segments button,.scenes button,.choices label { padding:6px 12px; font-size:13px; cursor:pointer; }
.segments button { border-radius:4px; }
.segments button[aria-pressed=true] { background:var(--ink); color:var(--panel); }
.segments .configure { margin-left:auto; color:#ad311b; text-decoration:underline; text-underline-offset:4px; }
.scenes { margin-top:8px; overflow:auto; flex-wrap:nowrap; scrollbar-width:none; }
.scenes button { flex:none; }
.scenes button,.choices label { border:1px solid #19191535; background:var(--panel); border-radius:20px; }
.scenes button[aria-pressed=true],.choices label:has(:checked) { border-color:var(--accent); color:#ab291a; background:#fff1eb; }
dialog { max-height:90dvh;overflow:auto;padding:0; border:1px solid; width:min(440px,94vw); color:var(--ink); background:var(--panel); }
dialog::backdrop { background:#14110c88; }
form { padding:24px; }
h2 { font-size:22px; }
h3 { margin:20px 0 8px; font-size:15px; }
p { font-size:13px; margin:12px 0; color:var(--muted); }
input { accent-color:var(--accent); }
footer { margin-top:20px; justify-content:flex-end; }
@media(max-width:420px){.segments button,.scenes button{padding:7px 8px} .segments,.scenes{gap:4px}}
</style>
