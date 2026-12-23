import test from 'node:test'
import assert from 'node:assert/strict'
import { stylingRequests } from '../src/stylingRequests.ts'

test('同时提交只调用一次，结果五分钟后过期', async () => {
  let now = 0
  const cache = stylingRequests(Boolean, () => now)
  let n = 0
  const get = () => cache.get('rank', async () => ++n)
  assert.deepEqual(await Promise.all([get(), get()]), [1,1])
  now = 299999
  assert.equal(await get(), 1)
  now++
  assert.equal(await get(), 2)
})

test('失败、降级与切换账号后的旧响应不影响重试', async () => {
  const cache = stylingRequests(Boolean)
  await assert.rejects(cache.get('a', async () => { throw Error('offline') }))
  assert.equal(await cache.get('a', async () => false), false)
  let finish
  const old = cache.get('a', () => new Promise(resolve => { finish = resolve }))
  cache.clear()
  assert.equal(await cache.get('a', async () => 2), 2)
  finish(false)
  await old
  assert.equal(await cache.get('a', async () => 3), 2)
  assert.equal(await cache.get('b', async () => 4), 4)
})
