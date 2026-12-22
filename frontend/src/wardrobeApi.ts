export async function wardrobeRequest<T>(
  userId: number | undefined, path: string, method = 'GET', body?: unknown,
): Promise<T> {
  const response = await fetch('/api/v1/' + path, {
    method, cache: 'no-store',
    ...(path.startsWith('ai/') ? {signal: AbortSignal.timeout(path.endsWith('/intent') ? 4500 : 20_000)} : {}),
    headers: { 'Content-Type': 'application/json', ...(userId ? { 'X-StyleMate-User': String(userId) } : {}) },
    ...(body === undefined ? {} : { body: JSON.stringify(body) }),
  }).catch(() => { throw new Error('无法连接服务器，请检查网络后重试') })
  if (response.status === 204) return undefined as T
  if (!response.ok) {
    const data = await response.json().catch(() => null)
    if (response.status === 401) throw new Error('登录已过期，请重新登录')
    if (typeof data?.detail === 'string') throw new Error(data.detail)
    if (response.status === 422) throw new Error('请检查字段长度、图片格式及单品数量（最多 12 件）')
    throw new Error('衣橱请求失败，请稍后重试')
  }
  // Existing wardrobe components use optional properties for missing photos and links.
  return JSON.parse(await response.text(), (_, value) => value ?? undefined) as T
}
