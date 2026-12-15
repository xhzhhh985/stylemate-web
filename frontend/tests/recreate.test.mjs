import test from 'node:test'
import assert from 'node:assert/strict'
import { recreate } from '../src/recreate.ts'

const shirt = { id: 1, category: '上衣', season: '秋', color: '绿', style: '通勤' }
const pants = { ...shirt, id: 2, category: '下装' }
test('同款只选同品类与合适季节的真实衣物，优先同色同风格', () => {
  const result = recreate({ season: '秋', garments: [shirt, pants] }, [
    { ...shirt, id: 3, season: '春' }, { ...shirt, id: 4, color: '黑' },
    { ...shirt, id: 5, season: '四季' }, { ...pants, id: 6, season: '冬' },
  ])
  assert.deepEqual(result.slots.map(s => s.match?.id), [5, undefined])
})
test('四季参考图选择覆盖最多的季节，重复品类不可重复使用单品', () => {
  const result = recreate({ season: '四季', garments: [shirt, shirt, pants] }, [shirt, pants])
  assert.equal(result.season, '秋')
  assert.deepEqual(result.slots.map(s => s.match?.id), [1, undefined, 2])
})
test('空衣橱不使用原帖单品补位', () => {
  assert.equal(recreate({ season: '春', garments: [shirt] }, []).slots[0].match, undefined)
})
