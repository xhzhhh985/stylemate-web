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
