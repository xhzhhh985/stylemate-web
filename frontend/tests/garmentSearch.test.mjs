import assert from 'node:assert/strict'
import test from 'node:test'
import { matchesGarment } from '../src/matchRules.ts'
import { demoItems } from '../src/demoData.ts'

const find = query => demoItems.filter(item => matchesGarment(item, query))

test('春季、春天与春只筛出春季单品', () => {
  const spring = demoItems.filter(item => item.season === '春')
  for (const word of ['春季', '春天', '春']) assert.deepEqual(find(word), spring)
})

test('品类、颜色、名称和风格可以组合，保留未知条件', () => {
  assert.ok(find('春季绿色上衣').some(item => item.id === 1))
  assert.deepEqual(find('秋季 通勤 下装'), demoItems.filter(i => i.season === '秋' && i.style === '通勤' && i.category === '下装'))
  assert.ok(find('薄荷').length)
  assert.deepEqual(find('春季 你好'), [])
  assert.deepEqual(find('  '), demoItems)
})
