<script setup lang="ts">
import {computed} from 'vue'
import {currentSlots,type Remake} from '../recreate'
import type {Outfit} from '../outfitTypes'
import LookSpread from './LookSpread.vue'
import GarmentArt from './GarmentArt.vue'
const props=defineProps<{plan:Remake; source:Outfit; guest:boolean; empty:boolean}>()
const ids=defineModel<number[]>({required:true})
const emit=defineEmits<{wardrobe:[];reset:[];limit:[]}>()
const slots=computed(()=>currentSlots(props.plan,ids.value))
const missing=computed(()=>slots.value.filter(s=>!s.match))
function replace(index:number,event:Event){
 const select=event.target as HTMLSelectElement
 const slot=slots.value[index]!
 const next=slot.candidates.find(c=>String(c.item.id)===select.value)?.item
 if(next && !slot.match && ids.value.length>=12){select.value='';emit('limit');return}
 const updated=ids.value.filter(id=>id!==slot.match?.id)
 if(next)updated.push(next.id)
 ids.value=updated
}
</script>
<template>
<div class="fit">
  <div class="reference"><LookSpread :look="source"/></div>
  <div class="choices">
    <header><strong>{{guest?'演示衣橱':'我的衣橱'}} · {{plan.season}}季试搭</strong>
      <button v-if="slots.length&&!empty" class="text-button" @click="emit('reset')">恢复推荐</button></header>
    <p v-if="empty">衣橱还是空的，先添加自己有的衣物。</p>
    <p v-else-if="!slots.length">这套穿搭没有标注单品，可以参照照片手动选衣。</p>
    <p v-else aria-live="polite">已搭 {{slots.length-missing.length}} / {{slots.length}} 件{{ missing.length?'，还缺 '+missing.map(s=>s.source.name).join('、'):slots.length===1?'，只标注了单件，可手动补充':'，标注单品已配齐' }}</p>
    <div v-for="(slot,index) in slots" :key="index" class="slot">
      <div class="thumb">
        <img v-if="slot.match?.imageUrl" :src="slot.match.imageUrl" :alt="slot.match.name"/>
        <GarmentArt v-else-if="slot.match" :category="slot.match.category" :color="slot.match.tone" compact/>
        <span v-else>—</span>
      </div>
      <div class="original">{{slot.source.name}}<small>{{slot.reason || (slot.candidates.length?'尚未选择':'暂无当季替代')}}</small></div>
      <select :aria-label="'替换'+slot.source.name" :value="slot.match?.id ?? ''" :disabled="!slot.candidates.length" @change="replace(index,$event)">
        <option value="">暂不搭配</option>
        <option v-for="c in slot.candidates" :key="c.item.id" :value="c.item.id" :disabled="ids.includes(c.item.id)&&slot.match?.id!==c.item.id">{{c.item.name}}</option>
      </select>
    </div>
    <button v-if="empty" class="text-button" @click="emit('wardrobe')">去衣橱录入单品 →</button>
  </div>
</div>
</template>
<style scoped>
.fit{display:grid;grid-template-columns:minmax(0,2fr) minmax(0,3fr);gap:24px;margin:14px 0}
.reference{height:clamp(250px,30vw,400px);background:#efeee8}
header,.slot{display:flex;align-items:center;justify-content:space-between;gap:10px}
header{padding:8px 0}
p,small{font-size:13px;color:var(--muted)}
p{margin:4px 0 12px}
.slot{border-top:1px solid var(--line);padding:10px 0;font-size:14px}
.thumb{width:52px;height:62px;display:grid;place-items:center;background:#f0eee9;overflow:hidden}
.thumb img,.thumb :deep(svg){width:100%;height:62px;object-fit:contain}
.original{flex:1;min-width:0;overflow-wrap:anywhere}
small{display:block;margin-top:4px;color:#8b3824}
select{width:43%;min-width:0;font:inherit;background:var(--panel);padding:9px 4px;border:1px solid var(--line)}
@media(max-width:700px){.fit{grid-template-columns:100%;gap:8px}.reference{height:220px}.slot{gap:6px;font-size:12px}.thumb{width:38px}small{font-size:11px}}
</style>
