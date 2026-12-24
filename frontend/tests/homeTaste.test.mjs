import { test } from 'node:test'
import assert from 'node:assert/strict'
import { feedback, highlights, wardrobeOrder, closetSets, shortcuts } from '../src/homeTaste.ts'
import { readTaste, rankLooks } from '../src/lookRanking.ts'
const taste = readTaste(null)
const ctx = { taste, season: '夏', history: [], liked: [], favorites: [], items: [] }
const top = { id: 1, category: '上衣', style: '运动', name: '短袖', color: '白', season: '夏' }
const post = { id: 9, style: '运动', season: '夏', garments: [top] }
test('首页反馈持久化，减少相似风格并保留明确偏好', () => {
  const down = readTaste(JSON.stringify(feedback(taste, post, false)))
  assert.deepEqual(down.hidden, [9])
  assert.equal(
    rankLooks(
      [
        { ...post, id: 10 },
        { ...post, id: 11, style: '正式' },
      ],
      { ...ctx, taste: down },
    )[0].id,
    11,
  )
  const up = feedback(down, post, true)
  assert.deepEqual(up.less, [])
  assert.deepEqual(up.hidden, [])
  assert.deepEqual(feedback(up, post, false).styles, ['运动'])
  assert.deepEqual(taste.styles, [])
  assert.deepEqual(readTaste('{"hidden":[null,"1",3]}').hidden, [3])
})
test('快捷场景去重，日常场景与风格优先', () => {
  const scenes = shortcuts({ ...taste, routine: '校园', styles: ['运动'] })
  assert.deepEqual(scenes.slice(0, 2), ['上学', '运动休闲'])
  assert.equal(new Set(scenes).size, scenes.length)
  assert.equal(shortcuts({ ...taste, routine: '职场' })[0], '日常通勤')
})
test('衣橱末尾也能入选，优先同季、多品类，组合不会混季或重复', () => {
  const items = Array.from({ length: 45 }, (_, i) => ({ ...top, id: 10 + i, season: '冬' }))
  items.push({ ...top, id: 2, category: '下装', style: '正式' }, top, { ...top, id: 3 })
  const sorted = wardrobeOrder({ ...ctx, items, taste: { ...taste, styles: ['运动'] } }, [])
  assert.deepEqual(
    highlights(sorted, '夏')
      .slice(0, 2)
      .map((g) => g.id),
    [1, 2],
  )
  const sets = closetSets(sorted, '夏', '我')
  assert.equal(sets.length, 2)
  assert.ok(sets.every((p) => p.garments.every((g) => g.season === '夏')))
  assert.equal(items[0].id, 10)
  assert.deepEqual(closetSets([], '夏', '我'), [])
})
test('收藏、浏览与参考穿搭可以改变同季单品排序', () => {
  const items = [{ ...top, id: 2, style: '正式', color: '灰' }, top]
  for (const [patch, refs] of [
    [{ history: [{ ...post, serverId: 8 }], favorites: [8] }, []],
    [{ taste: { ...taste, views: ['运动'] } }, []],
    [{}, [post]],
  ]) {
    assert.equal(wardrobeOrder({ ...ctx, items, ...patch }, refs)[0].id, 1)
  }
})
