import {test} from 'node:test'
import assert from 'node:assert/strict'
import {currentSlots,recreate} from '../src/recreate.ts'
import {readTaste,recommendations} from '../src/lookRanking.ts'

const shirt={id:1,name:'米色衬衫',color:'米',season:'春',style:'通勤',category:'上衣'}
const skirt={...shirt,id:2,name:'米色半裙',category:'下装'}
const bag={...shirt,id:3,name:'米色包',category:'配饰'}
const look={id:99,scene:'通勤',season:'春',style:'通勤',title:'衬衫与半裙',garments:[shirt,skirt]}
const context={taste:readTaste(null),season:'春',items:[shirt,skirt],history:[],favorites:[],liked:[]}

test('能配齐至少需要两件标注且不重复占用同一件衣服',()=>{
 const results=recommendations([look,{...look,id:100,garments:[bag]},{...look,id:101,garments:[shirt,shirt]}],{...context,items:[shirt,skirt,bag]})
 assert.deepEqual(results.filter(r=>r.ready).map(r=>r.post.id),[99])
 assert.equal(results.find(r=>r.post.id===101).matches,1)
 assert.equal(recommendations([look],{...context,items:[]})[0].matches,0)
})
test('同类不同用途不强行补位，跨季衣物不列为候选',()=>{
 const plan=recreate({...look,garments:[skirt,bag]},[{...skirt,name:'米色长裤'},{...bag,name:'米色帽子'},{...skirt,id:4,season:'秋'}])
 assert.equal(plan.matched,0)
 assert.deepEqual(plan.slots.map(s=>s.candidates.length),[0,0])
})
test('近色衬衫排在同色无关款式前，手动替换及清空会更新理由',()=>{
 const white={...shirt,id:5,color:'白',name:'白色衬衫'}
 const knit={...shirt,id:6,name:'米色毛衣'}
 const plan=recreate(look,[knit,white,skirt])
 assert.equal(plan.slots[0].match.id,5)
 assert.match(currentSlots(plan,[5,2])[0].reason,/近色/)
 assert.match(currentSlots(plan,[6,2])[0].reason,/同色/)
 assert.ok(currentSlots(plan,[]).every(s=>!s.match))
 assert.equal(plan.slots[0].match.id,5)
})
test('推荐与试搭采用同一季节交集，不跨季拼齐',()=>{
 const mixed={...look,season:'四季'}
 const items=[shirt,{...skirt,season:'秋'}]
 const [entry]=recommendations([mixed],{...context,items})
 assert.equal(entry.matches,1)
 assert.equal(entry.ready,false)
 assert.equal(recreate(mixed,items,'秋').season,'秋')
})
test('推荐偏好能读取有效季节并忽略非法值',()=>{
 assert.equal(readTaste('{"season":"夏"}').season,'夏')
 assert.equal(readTaste('{"season":"夏秋"}').season,'')
 const [entry]=recommendations([look],{...context,taste:{...context.taste,routine:'职场',styles:['通勤']}})
 assert.match(entry.reason,/职场 · 通勤/)
})
