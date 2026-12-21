import test from 'node:test'
import assert from 'node:assert/strict'
import { purchaseCheck, signature } from '../src/stylingTools.ts'
import { parseTextTarget, matchesGarment } from '../src/matchRules.ts'
import { composeLooks, wardrobeSelectionIssue } from '../src/wardrobeRecommendations.ts'
const make = (id, category, season) => ({
  id,
  category,
  season,
  color: '藏青',
  style: '休闲',
  name: category,
})
const top = make(1, '上衣', '春秋'),
  pants = make(2, '下装', '秋冬'),
  coat = make(3, '外套', '春冬')
test('多季节须有整套交集，任意两件相容还不够', () => {
  const items = [top, pants, coat]
  assert.ok(wardrobeSelectionIssue(items, [1, 2, 3]))
  const goal = { category: '', season: '秋', color: '' }
  assert.deepEqual(
    composeLooks(items, [1], goal)[0].garments.map((g) => g.id),
    [1, 2],
  )
  assert.equal(composeLooks(items, [1], { ...goal, season: '冬' }).length, 0)
  assert.ok(matchesGarment(top, '秋季藏青色上衣'))
  assert.equal(parseTextTarget('浅蓝色上衣', ['上衣']).color, '浅蓝')
  assert.equal(parseTextTarget('米色上衣', ['上衣']).color, '米')
  assert.equal(parseTextTarget('米白色上衣', ['上衣']).color, '白')
})
test('买前参考不重复计数，剔除不同季节、互斥品类和缺少基础单品的组合', () => {
  const product = { ...top, id: 0 }
  const { matches, similar } = purchaseCheck(product, [
    top,
    coat,
    pants,
    make(4, '连衣裙', '春'),
    make(5, '鞋子', '四季'),
  ])
  assert.equal(similar, 1)
  assert.deepEqual(
    matches.map((g) => g.id),
    [2, 5],
  )
  assert.equal(purchaseCheck(product, [coat]).matches.length, 0)
  assert.equal(signature({ garments: [top, pants] }), signature({ garments: [pants, top] }))
})
