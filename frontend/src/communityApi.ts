import type { Category, Outfit } from './outfitTypes'
import type { Filters } from './discovery'

export type CommunityGarment = {
  id: number
  name: string
  category: string
  color: string
  season: string
  style: string
  tone: string
  surface: string
  imageUrl?: string | null
}

export type CommunityPost = {
  moderation: string
  gallery: string[]
  tags: string[]
  id: number
  ownerId: number
  author: string
  authorAvatarUrl: string | null
  title: string
  scene: string
  season: string
  color: string | null
  style: string | null
  description: string
  imageUrl: string | null
  garments: CommunityGarment[]
  createdAt: string
  likes: number
  withdrawn: boolean
}

export type CommunityDraft = Pick<CommunityPost, 'title' | 'scene' | 'season' | 'description' | 'garments'> & {
  color?: string
  style?: string
  imageUrl?: string
}

async function communityRequest<T>(path: string, options: RequestInit = {}): Promise<T> {
  const response = await fetch(`/api/v1/community${path}`, {
    ...options,
    credentials: 'same-origin',
    headers: { 'Content-Type': 'application/json', ...options.headers },
  })
  if (!response.ok) {
    if (response.status === 401) throw new Error('登录已过期，请重新登录')
    if (response.status === 422) {
      const body = await response.json().catch(() => null)
      throw new Error(typeof body?.detail === 'string' ? body.detail : '穿搭信息或图片不符合要求')
    }
    throw new Error(`社区服务请求失败（${response.status}）`)
  }
  return response.json() as Promise<T>
}

export async function listCommunityPosts(): Promise<CommunityPost[]> {
  const posts: CommunityPost[] = []
  let before = ''
  while (true) {
    const batch = await communityRequest<CommunityPost[]>('/outfits' + before)
    const last = batch.at(-1)
    if (!last || (posts.length && last.id >= posts.at(-1)!.id)) return posts
    posts.push(...batch)
    if (batch.length < 100) return posts
    before = '?before=' + last.id
  }
}

export function createCommunityPost(outfit: CommunityDraft): Promise<CommunityPost> {
  return communityRequest('/outfits', { method: 'POST', body: JSON.stringify(outfit) })
}

export function fromCommunityPost(post: CommunityPost): Outfit {
  return {
    ...post,
    id: -post.id,
    serverId: post.id,
    color: post.color ?? undefined,
    style: post.style ?? undefined,
    imageUrl: post.imageUrl ?? undefined,
    garments: post.garments.map(item => ({ ...item, category: item.category as Category, imageUrl: item.imageUrl ?? undefined })),
    published: !post.withdrawn,
  }
}

export type FeedPage = { items: Outfit[]; total: number; hasMore: boolean }
export async function fetchFeed(
  filters?: Filters, q = '', author?: number, favorites = false, cursor?: Outfit, signal?: AbortSignal, following = false,
): Promise<FeedPage> {
  const params = new URLSearchParams({ limit: '20', q, ...filters })
  if (author) params.set('author', String(author))
  if (following) params.set('following', 'true')
  if (favorites) params.set('favorites', 'true')
  if (cursor) {
    params.set('before', String(cursor.serverId))
    params.set('beforeLikes', String(cursor.likes ?? 0))
  }
  const data = await communityRequest<{ items: CommunityPost[]; total: number; hasMore: boolean }>(
    '/feed?' + params, { signal },
  )
  return { ...data, items: data.items.map(fromCommunityPost) }
}
