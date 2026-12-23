export type Category = '上衣' | '下装' | '连衣裙' | '外套' | '鞋子' | '配饰'
export type Garment = { id: number; name: string; category: Category; color: string; season: string; style: string; tone: string; surface: string; imageUrl?: string }
export type Outfit = { cut?: string; moderation?: string; gallery?: string[]; tags?: string[]; id: number; title: string; scene: string; season: string; color?: string; style?: string; description: string; imageUrl?: string; author: string; authorAvatarUrl?: string | null; garments: Garment[]; published: boolean; demo?: boolean; generated?: boolean; serverId?: number; ownerId?: number; withdrawn?: boolean; likes?: number }
export type BrowseTab = 'community' | 'mine' | 'posts' | 'favorites' | 'following'

export type LookDraft = Pick<Outfit, 'title' | 'scene' | 'season' | 'description' | 'garments' | 'published' | 'gallery' | 'tags'> & {
  color: string
  style: string
  imageUrl: string
}
