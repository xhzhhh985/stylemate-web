<script setup lang="ts">
import { computed, watch } from 'vue'
import type { Outfit } from '../outfitTypes'
import type { recommendations, Taste } from '../lookRanking'
import InspirationTools from './InspirationTools.vue'
import LookSpread from './LookSpread.vue'
import StyleIcon from './StyleIcon.vue'

const props=defineProps<{ samples:Outfit[]; undo:boolean; picks:ReturnType<typeof recommendations>; taste:Taste; photos:boolean; guest:boolean; empty:boolean }>()
defineEmits<{rate:[post:Outfit,like:boolean]; undo:[]; save:[taste:Taste];open:[post:Outfit];tryOn:[post:Outfit];more:[]}>()
const offset=defineModel<number>('offset',{required:true})
const readyOnly=defineModel<boolean>('readyOnly',{required:true})
const pool=computed(()=>readyOnly.value?props.picks.filter(r=>r.ready):props.picks.slice(1))
const batch=computed(()=>pool.value.slice(offset.value,offset.value+6))
watch(readyOnly,()=>{offset.value=0})
watch(pool,rows=>{if(offset.value>=rows.length)offset.value=0},{immediate:true})
function rotate(){
  offset.value=offset.value+6>=pool.value.length?0:offset.value+6
}
</script>
<template>
<section class="picks">
  <div class="heading">
    <h2><StyleIcon name="star"/> 为你推荐</h2>
    <InspirationTools compact cut="" channel="" :samples="samples" :photos="photos" :taste="taste" @save="$emit('save',$event)"/>
    <button v-if="pool.length>6" class="shuffle" @click="rotate">换一批 ↻</button>
  </div>
  <div v-if="undo" class="notice" role="status">推荐已调整 <button @click="$emit('undo')">撤销</button></div>
  <div class="options">
    <button :aria-pressed="!readyOnly" @click="readyOnly=false">全部灵感</button>
    <button :aria-pressed="readyOnly" @click="readyOnly=true">{{guest?'演示衣橱':'我的衣橱'}}能配齐</button>
    <button class="more" @click="$emit('more')">逛社区 →</button>
  </div>
  <div v-if="batch.length" class="cards">
    <article v-for="entry in batch" :key="entry.post.id">
      <button class="story" @click="$emit('open',entry.post)">
        <div class="art"><LookSpread :look="entry.post"/></div>
        <h3>{{entry.post.title}}</h3>
      </button>
      <p>{{entry.reason}}<span v-if="entry.total && !empty"> · 可搭 {{entry.matches}}/{{entry.total}} 件</span></p>
      <div class="feedback">
        <button v-if="entry.post.style" :aria-pressed="taste.styles.includes(entry.post.style)"
          @click="taste.styles.includes(entry.post.style) ? $emit('save',{...taste,styles:taste.styles.filter(s=>s!==entry.post.style)}) : $emit('rate',entry.post,true)">{{taste.styles.includes(entry.post.style)?'♥ 已选':'♡ 喜欢'}}{{entry.post.style}}</button>
        <button @click="$emit('rate',entry.post,false)">不感兴趣</button>
      </div>
      <button class="remake" @click="$emit('tryOn',entry.post)">{{guest?'用演示衣橱试搭':'用我的衣橱试搭'}} →</button>
    </article>
  </div>
  <p v-else-if="!readyOnly" role="status">这批灵感已经看完了，可以在推荐偏好里恢复隐藏的穿搭。</p>
  <p v-else role="status">{{empty?'衣橱还是空的，录入衣物后再来看看。':'暂时没有能配齐至少两件标注衣物的搭配。可以在全部灵感中查看缺少的单品。'}}</p>
</section>
</template>
<style scoped>
.feedback,.notice{display:flex;align-items:center;gap:12px;flex-wrap:wrap;font-size:13px;color:var(--muted)}
.feedback button{padding:5px 0}
.feedback [aria-pressed=true],.notice button{color:#a42d19}
.notice{margin-top:12px}
.picks{margin:24px 0 52px;border-top:2px solid var(--ink);padding-top:22px}
.heading,.options,h2{display:flex;align-items:center;gap:16px}
h2{font-size:clamp(22px,2.2vw,32px);letter-spacing:-.045em;gap:9px;margin-right:auto}
h2 .ic{color:var(--accent)}
.shuffle,.more,.options button{font-size:14px;font-weight:600}
.options{margin:16px 0;gap:8px}
.options button:not(.more){border:1px solid var(--line);border-radius:40px;padding:7px 15px}
.options button[aria-pressed=true]{background:var(--ink);color:var(--panel)}
.more{margin-left:auto}
.cards{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:32px 22px}
.story{display:block;width:100%;text-align:left}
.art{aspect-ratio:1/1.1;background:#eceae2;display:grid;grid-template-rows:minmax(0,1fr);overflow:hidden}
.art :deep(.spread > img){display:block}
h3{margin:12px 0 4px;font-size:17px;line-height:1.4;overflow:hidden;white-space:nowrap;text-overflow:ellipsis}
p{font-size:14px;color:var(--muted);margin:0 0 8px}
.remake{font-size:14px;font-weight:650;color:#a42d19;padding:6px 0}
button:hover{color:var(--accent)}
@media(max-width:760px){
.cards{grid-template-columns:repeat(2,minmax(0,1fr));gap:22px 12px}
.heading{gap:5px;flex-wrap:wrap}
.options button:not(.more){padding:6px 9px}
.options button,.shuffle,.remake,p{font-size:12px}
h3{font-size:14px}
}
</style>
