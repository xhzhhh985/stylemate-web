import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { photoItems, photoLooks, photoLinks } from '../src/photoCatalog.ts'
import { demoItems, inspiration } from '../src/demoData.ts'
import { defaults, filterLocal } from '../src/discovery.ts'
import { wardrobeKey, outfitsKey } from '../src/wardrobeStorage.ts'

test('两套示例与游客存储互相独立', () => {
  assert.deepEqual([demoItems.length, inspiration.length, photoItems.length, photoLooks.length], [33,24,100,41])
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
  assert.equal(new Set(rows.map(r=>r.imageUrl)).size, 141)
  for (const row of rows) {
    const file = readFileSync('public'+row.imageUrl)
    assert.equal(file.toString('ascii',8,12),'WEBP')
    assert.ok(credits.includes('id="p'+row.imageUrl.split('/').pop().split('.')[0]+'"'))
  }
})

test('按照片实际衣物筛选并仅用公开示例生成外链', () => {
  const look = photoLooks.find(p=>p.imageUrl.endsWith('/514.webp'))
  assert.equal(filterLocal([look], '夹克', {...defaults(), color:'卡其'})[0], look)
  assert.equal(filterLocal([look], '', {...defaults(), category:'鞋子'}).length,0)
  assert.equal(photoLinks({...look, demo:false}), undefined)
  assert.equal(photoLinks(inspiration[0]),undefined)
  const links = photoLinks({...look,tags:['私人文字']},1)
  assert.equal(new URL(links.jd).searchParams.get('keyword'),look.tags[1])
  assert.equal(new URL(links.taobao).searchParams.get('q'),look.tags[1])
  assert.ok(new URL(links.notes).searchParams.get('keyword').includes(look.tags[1]))
})
