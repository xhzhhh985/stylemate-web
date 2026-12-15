import test from 'node:test'
import assert from 'node:assert/strict'
import { initialFilters, previews, selectGarments, batchSize } from '../src/closet.ts'

const items = Array.from({ length: 1000 }, (_, i) => ({
  name: '大衣' + i, category: i % 2 ? '外套' : '上衣', season: '秋', color: '黑', style: '通勤',
}))

test('衣橱按分类展示一排，衣物较少时不重复展示', () => {
  for (const columns of [2, 3, 5, 6]) {
    const groups = previews(items, columns)
    assert.deepEqual(groups.map(g => g.total), [1000, 500, 500])
    assert.ok(groups.every(g => g.items.length === columns))
    assert.equal(previews(items.slice(0, columns), columns).length, 1)
  }
})

test('组合筛选覆盖整份衣橱，排序保持原始记录不变', () => {
  const filters = { ...initialFilters(), query: '秋季黑色外套', style: '通勤', color: '黑', oldest: true }
  const results = selectGarments(items, filters)
  assert.equal(results.length, 500)
  assert.equal(results[0].name, '大衣999')
  assert.equal(results[batchSize].name, '大衣951')
  assert.equal(items[0].name, '大衣0')
  for (const change of [{ season: '春' }, { color: '绿' }, { category: '上衣' }, { style: '休闲' }]) {
    assert.deepEqual(selectGarments(items, { ...filters, ...change }), [])
  }
})
