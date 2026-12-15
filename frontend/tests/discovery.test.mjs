import test from 'node:test'
import assert from 'node:assert/strict'
import { defaults, filterLocal } from '../src/discovery.ts'

const look = {
  title: '午后', scene: '通勤', author: '小林', style: '复古', season: '秋',
  description: '', garments: [{ name: '薄外套', category: '外套', color: '绿', season: '秋', style: '休闲' }],
}
test('社区示例和个人穿搭按关键词与整套、单品属性组合筛选', () => {
  const filters = { ...defaults(), season: '秋', category: '外套', color: '绿', style: '通勤' }
  assert.deepEqual(filterLocal([look], '秋季 绿色 林', filters), [look])
  for (const mismatch of [{ season: '春' }, { style: '运动' }, { color: '红' }, { category: '下装' }]) {
    assert.deepEqual(filterLocal([look], '', { ...filters, ...mismatch }), [])
  }
  assert.deepEqual(filterLocal([look], '你好', defaults()), [])
})
test('按点赞排序不影响原列表', () => {
  const posts = [look, { ...look, likes: 5 }]
  assert.equal(filterLocal(posts, '', { ...defaults(), sort: 'likes' })[0].likes, 5)
  assert.equal(posts[0], look)
})
