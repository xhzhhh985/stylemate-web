import test from 'node:test'
import assert from 'node:assert/strict'
import { moreScenes, outdoorCandidate, sceneScore } from '../src/scenes.ts'
import { localGoal, needsConfirmation } from '../src/styleIntent.ts'
import { recommendFromWardrobe } from '../src/wardrobeRecommendations.ts'

test('口语季节和上班场景无需联网，未理解的限制仍须确认', () => {
  const target = localGoal('夏天上班', { season: '夏', category: '', color: '' })
  assert.equal(target.scene, '通勤')
  assert.equal(target.style, '通勤')
  assert.equal(needsConfirmation('夏天上班', target), false)
  assert.equal(needsConfirmation('夏天上班不要穿裙子', target), true)
  assert.equal(needsConfirmation('夏天上班', localGoal('夏天上班', null)), true)
})

test('只说出游活动也能搭配，额外限制不能丢失', () => {
  for (const text of ['出去玩', '周末出去玩', '明天想出去玩儿', '出门玩']) {
    const goal = localGoal(text, null)
    assert.equal(goal.scene, '旅行')
    assert.equal(needsConfirmation(text, goal), false)
  }
  const phrase = '出去玩不要裙子'
  assert.equal(needsConfirmation(phrase, localGoal(phrase, null)), true)
  assert.equal(localGoal('你好', null), null)
})

test('上学和活动短句直接匹配，不忽略额外要求', () => {
  for (const phrase of ['上学', '明天去上课', '参加毕业典礼', '去看演唱会', '参观美术馆']) {
    const goal = localGoal(phrase, null)
    assert.ok(goal?.scene)
    assert.equal(needsConfirmation(phrase, goal), false)
  }
  assert.equal(needsConfirmation('上学不要裙子', localGoal('上学不要裙子', null)), true)
  assert.equal(localGoal('随便乱写', null), null)
})

test('常见活动与自然口语直接搭配，保留额外限制', () => {
  for (const text of [
    ...moreScenes,
    '明天去爬山',
    '周末和朋友吃饭',
    '今天下午去健身房',
    '登山',
    '周末去爬山穿什么？',
    '去打羽毛球',
    '参加婚礼',
  ]) {
    const goal = localGoal(text, null)
    assert.ok(goal?.scene, text)
    assert.equal(needsConfirmation(text, goal), false, text)
  }
  for (const text of ['爬山不要裙子', '上班后去爬山', '不想去爬山']) {
    assert.equal(needsConfirmation(text, localGoal(text, null)), true, text)
  }
  const shoe = { category: '鞋子', name: '运动鞋', style: '运动' }
  const sandal = { ...shoe, name: '凉鞋', style: '休闲' }
  assert.equal(outdoorCandidate(sandal, '爬山'), false)
  assert.ok(sceneScore(shoe, '徒步') > sceneScore(sandal, '徒步'))
})

test('prompt constraints are never relaxed by local parsing', () => {
  assert.equal(localGoal('你好', null), null)
  const target = localGoal('秋季绿色外套通勤', { category: '外套', season: '秋', color: '绿' })
  assert.equal(target.style, '通勤')
  assert.equal(needsConfirmation('不要绿色外套', target), true)
  const items = Array.from({ length: 6 }, (_, i) => ({
    id: i,
    category: i ? '下装' : '上衣',
    season: '秋',
    color: '绿',
    style: i === 5 ? '通勤' : '运动',
  }))
  assert.equal(recommendFromWardrobe(items, target).length, 0)
  const found = recommendFromWardrobe(items, { ...target, category: '上衣', styleFilter: '通勤' })
  assert.equal(found[0].garments[1].id, 5)
})

import { recommendProduct } from '../src/wardrobeRecommendations.ts'
test('trial keeps product first, alternatives use real clothes only', () => {
  const product = { id: 0, category: '外套', season: '秋', style: '休闲', color: '绿' }
  const items = ['上衣', '下装', '外套', '外套'].map((category, i) => ({
    ...product,
    id: i + 1,
    color: i === 3 ? '绿' : '黑',
    category,
  }))
  const trial = recommendProduct(items, product, true)
  assert.equal(trial[0].garments[0].id, 0)
  const similar = recommendProduct(items, product, false)
  assert.equal(similar[0].garments[0].id, 4)
  assert.ok(similar.every((o) => o.garments.every((g) => g.id > 0)))
  assert.deepEqual(recommendProduct([], product, true), [])
})

import { recommendFromWardrobeSelection } from '../src/wardrobeRecommendations.ts'
test('a large wardrobe preserves explicit choices and matches a late style', () => {
  const list = Array.from({ length: 600 }, (_, i) => ({
    id: i + 1,
    category: ['上衣', '下装', '鞋子', '外套'][i % 4],
    color: '蓝',
    season: '秋',
    style: i === 597 ? '通勤' : '休闲',
  }))
  list[0].season = '四季'
  const selected = recommendFromWardrobeSelection(list, [1, 598, 599, 600])
  assert.ok(selected.length)
  assert.deepEqual(
    selected[0].garments.map((i) => i.id).sort((a, b) => a - b),
    [1, 598, 599, 600],
  )
  const best = recommendFromWardrobe(list, {
    season: '秋',
    color: '蓝',
    category: '上衣',
    styleFilter: '通勤',
  })
  assert.ok(best.length && best.every((o) => o.garments.some((g) => g.id === 598)))
})
