import {test} from 'node:test'
import assert from 'node:assert/strict'
import {rankLooks,seasonNow,readTaste,channels} from '../src/lookRanking.ts'
import {photoLooks} from '../src/photoCatalog.ts'

const base = {season:'冬',taste:readTaste(null),items:[],liked:[],favorites:[],history:[]}
const a = {id:1,season:'夏',style:'运动',scene:'散步',garments:[]}
const b = {...a,id:2,season:'冬',style:'简约',cut:'中性',scene:'上班',garments:[{category:'上衣',color:'白',season:'冬'}]}
const c = {...a,id:3,season:'冬'}
test('四季跨年、损坏的偏好与本机记录上限',()=>{
  assert.deepEqual([12,1,3,6,9].map(seasonNow),['冬','冬','春','夏','秋'])
  assert.deepEqual(readTaste('!'),base.taste)
  assert.equal(readTaste(JSON.stringify({views:Array(30).fill('运动')})).views.length,20)
})
test('推荐考虑季节、偏好、历史、互动及自己的衣橱',()=>{
  const winner = (rows,options={})=>rankLooks(rows,{...base,...options})[0].id
  assert.equal(winner([a,b]),2)
  assert.equal(winner([c,b],{taste:{...base.taste,routine:'职场'}}),2)
  assert.equal(readTaste('{"routine":"校园"}').routine,'校园')
  assert.equal(winner([c,b],{taste:{styles:['简约'],cut:'中性',views:[]}}),2)
  assert.equal(winner([c,b],{items:b.garments}),2)
  assert.equal(winner([c,b],{favorites:[5],history:[{...b,serverId:5}]}),2)
  assert.equal(winner([c,b],{taste:{...base.taste,views:['简约','简约']}}),2)
  assert.equal(winner([c,{...b,likes:99}]),2)
})
test('相似穿搭错开，不改变原始次序；专题来源和分类齐全',()=>{
  const rows=[c,{...c,id:4},b]
  assert.deepEqual(rankLooks(rows,base).map(p=>p.id),[3,2,4])
  assert.deepEqual(rows.map(p=>p.id),[3,4,2])
  assert.equal(photoLooks.filter(r=>channels.上海街拍.test(r.description)).length,4)
  assert.equal(photoLooks.filter(r=>channels.韩系.test(r.description)).length,1)
  assert.equal(new Set(photoLooks.map(r=>r.cut)).size,3)
})

import {defaults, searchInspiration} from '../src/discovery.ts'
const find = q => searchInspiration(photoLooks,q,defaults())
test('场景同义词和多条件取交集，窄场景不混入宽泛分类',()=>{
  assert.deepEqual(find('大学生穿搭'),find('校园'))
  assert.deepEqual(find('上班'),find('通勤'))
  assert.ok(find('上班').length>5)
  assert.ok(find('夏天上课').length>=2)
  assert.ok(find('夏天上课').every(p=>p.season==='夏' && ['早八','上课','上学'].includes(p.scene)))
  assert.ok(find('实习生 衬衫').some(p=>p.scene==='实习'))
  assert.ok(find('上班').every(p=>p.scene!=='面试'))
  assert.ok(find('北京街拍').length===3)
  assert.equal(find('实习 火星').length,0)
  assert.equal(find('春季冬季上班').length,0)
  assert.ok(find('上课').every(p=>p.scene!=='答辩'))
})
test('实物拼搭中的照片链接和单品一一对应',()=>{
  const sets=find('单品拼搭')
  assert.equal(sets.length,8)
  for(const set of sets) assert.deepEqual(set.tags,set.garments.map(g=>g.name))
})
