import test from 'node:test'
import assert from 'node:assert/strict'
import { composeLooks } from '../src/wardrobeRecommendations.ts'
const clothes = ['上衣', '下装', '外套', '外套', '鞋子', '下装'].map((category, i) => ({
  category,
  id: i + 1,
  style: i === 0 ? '通勤' : '休闲',
  season: i === 5 ? '春' : '秋',
  color: i === 3 ? '绿' : '黑',
  name: category,
}))
const product = { ...clothes[3], id: 0 }
const target = { color: '', category: '', season: '秋' }
test('文字、商品和本人单品合用时不替换选中的衣物', () => {
  for (const trial of [true, false]) {
    const rows = composeLooks(clothes, [1, 5], { ...target, style: '通勤' }, product, trial)
    assert.ok(rows.length)
    assert.equal(rows[0].garments[0].id, trial ? 0 : 4)
    assert.ok(rows.every((x) => [1, 5].every((id) => x.garments.some((g) => g.id === id))))
  }
})
test('固定单品不应绕过季节、颜色与品类条件', () => {
  assert.deepEqual(composeLooks(clothes, [6], target), [])
  assert.deepEqual(composeLooks(clothes, [3], { ...target, color: '绿', category: '外套' }), [])
  assert.deepEqual(composeLooks(clothes, [3], target, product, true), [])
  assert.deepEqual(composeLooks(clothes, [1], { ...target, season: '春' }, product, false), [])
  assert.ok(
    composeLooks(clothes, [1], { ...target, color: '绿', category: '外套' })[0].garments.some(
      (g) => g.id === 4,
    ),
  )
})
