import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { photoWardrobe, reviewedGuestItems, selectedLooks, photoItems, photoLooks, photoLinks } from '../src/photoCatalog.ts'
import { demoItems, inspiration } from '../src/demoData.ts'
import { defaults, filterLocal } from '../src/discovery.ts'
import { wardrobeKey, outfitsKey } from '../src/wardrobeStorage.ts'

test('两套示例与游客存储互相独立', () => {
  assert.deepEqual([demoItems.length, inspiration.length, photoItems.length, photoLooks.length], [33,24,51,6])
  for (const key of [wardrobeKey, outfitsKey]) assert.notEqual(key('guest'), key('guest-photos'))
  for (const look of photoLooks) {
    assert.ok(look.demo && !look.ownerId && !look.published && !look.serverId)
    assert.ok(photoLinks(look).alternatives.every(item => photoItems.includes(item)))
  }
  for (const season of ['春','夏','秋','冬']) assert.ok(photoLooks.some(row => row.season === season))
})

test('每张 WebP 均有独立文件及出处', () => {
  const rows = [...photoLooks, ...photoItems]
  const credits = readFileSync('public/inspiration/credits.html', 'utf8')
  assert.equal(new Set(rows.map(r=>r.imageUrl)).size, 57)
  for (const row of rows) {
    const file = readFileSync('public'+row.imageUrl)
    assert.equal(file.toString('ascii',8,12),'WEBP')
    assert.ok(credits.includes('id="p'+row.imageUrl.split('/').pop().split('.')[0]+'"'))
  }
})

test('按照片实际衣物筛选，公开示例只提供来源和替代单品', () => {
  const look = photoLooks.find(p=>p.imageUrl.endsWith('/2058.webp'))
  assert.equal(filterLocal([look], '卫衣', {...defaults(), color:'蓝'})[0], look)
  assert.equal(filterLocal([look], '', {...defaults(), category:'鞋子'}).length,0)
  assert.equal(photoLinks({...look, demo:false}), undefined)
  assert.equal(photoLinks(inspiration[0]),undefined)
  const links = photoLinks({...look,tags:['私人文字']})
  assert.deepEqual(Object.keys(links).sort(),['alternatives','credits'])
  assert.equal(links.credits,'/inspiration/credits.html#p2058')
})

test('定稿清理旧游客样本，保留编辑和自建衣物，不恢复手动删除的样本', () => {
  const old = {id:257,name:'撞色领短袖',category:'上衣',color:'白',season:'夏',style:'复古',
    tone:'#e8dfcb',surface:'#f0eee9',imageUrl:'/inspiration/257.webp'}
  const changed = {...old,name:'我的短袖'}
  const added = {...old,id:99999}
  assert.deepEqual(reviewedGuestItems([old,added]),[added])
  assert.deepEqual(reviewedGuestItems([changed]),[changed])
  assert.deepEqual(reviewedGuestItems([]),[])
  assert.deepEqual(selectedLooks([{key:8053}]),[])
})

test('本地新单品保留同编号编辑和游客自建内容，后续加载不恢复已删项', () => {
  const sample = {...photoItems[0], id:670001}
  const edited = {...sample, name:'我修改的上衣'}
  const personal = {...sample, id:900001}
  assert.deepEqual(photoWardrobe([personal], [sample]), [sample, personal])
  assert.deepEqual(photoWardrobe([edited, personal], [sample]), [edited, personal])
  assert.deepEqual(photoWardrobe([personal], []), [personal])
})
