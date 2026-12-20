import test from 'node:test'
import assert from 'node:assert/strict'
import { localGoal, needsConfirmation } from '../src/styleIntent.ts'
import { recommendFromWardrobe } from '../src/wardrobeRecommendations.ts'

test('prompt constraints are never relaxed by local parsing',()=>{
  assert.equal(localGoal('你好',null),null)
  const target=localGoal('秋季绿色外套通勤',{category:'外套', season:'秋', color:'绿'})
  assert.equal(target.style,'通勤')
  assert.equal(needsConfirmation('不要绿色外套',target),true)
  const items=Array.from({length:6},(_,i)=>({id:i,category:i?'下装':'上衣',season:'秋',color:'绿',style:i===5?'通勤':'运动'}))
  assert.equal(recommendFromWardrobe(items,target).length,0)
  const found=recommendFromWardrobe(items,{...target,category:'上衣',styleFilter:'通勤'})
  assert.equal(found[0].garments[1].id,5)
})
