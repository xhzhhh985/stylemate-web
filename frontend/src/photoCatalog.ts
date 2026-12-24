import { selectedPieces, selectedOutfits } from './photoSelection.ts'
import { removeUnchangedDemoItems } from './demoData.ts'
import { tones } from './labels.ts'
import { looks, pieces } from './photoData.ts'
import type { Garment, Outfit } from './outfitTypes'

const originals: Garment[] = pieces.map(([id, name, category, color, season, style]) => ({
  id, name, category, color, season, style,
  tone: tones[color]!, surface: '#f0eee9', imageUrl: '/inspiration/' + id + '.webp',
}))

export const photoItems = originals.filter(item => selectedPieces.has(item.id))
const retired = originals.filter(item => !selectedPieces.has(item.id))
export function reviewedGuestItems(saved: Garment[]) {
  return removeUnchangedDemoItems(saved, retired)
}

export function photoWardrobe(saved: Garment[], additions: Garment[]) {
  const existing = reviewedGuestItems(saved)
  const ids = new Set(existing.map(g => g.id))
  return [...additions.filter(g => !ids.has(g.id)), ...existing]
}

// Use the actual photographed pieces for search, comparison and recreation.
// The separately licensed wardrobe examples in the detail view are substitutes.
function pictured(name: string, id: number, season: string, style: string): Garment {
  const category = /连衣裙|吊带长裙|卫衣裙/.test(name) ? '连衣裙'
    : /鞋|靴/.test(name) ? '鞋子'
    : /包|帽|领带|腰带|领巾|配饰|围巾|丝巾|发箍|手套|袜/.test(name) ? '配饰'
    : /裤|裙/.test(name) ? '下装'
    : /外套|西装|西服|夹克|大衣|羽绒|马甲|皮衣|开衫|风衣|斗篷|棉服/.test(name) ? '外套' : '上衣'
  const color = name.startsWith('米白') ? '米' : name.startsWith('卡其') ? '卡其' : /^(咖|驼)/.test(name) ? '棕' : name.startsWith('藏青') ? '藏青' : name.match(/[白黑灰绿黄棕粉米蓝红橙紫]/)?.[0] ??
    (/浅色|裸色|丝巾|运动鞋/.test(name) ? '米' : /牛仔/.test(name) ? '蓝' : /豹纹/.test(name) ? '棕' : '黑')
  return { name, id, category, color, season, style, tone: tones[color]!, surface: '#f0eee9' }
}

const byId = new Map(photoItems.map(item => [item.id, item]))
// Editorial styling categories for these outfits only, independent of the person wearing them.
const menswear = new Set([2058,3619])
const neutral = new Set([3728,1396])
export const photoLooks: Outfit[] = looks.map(([id, title, scene, season, style, tags]) => ({
  id: -49_000_000_000 - id, title, scene, season, style, tags,
  cut: menswear.has(id) ? '男装' : neutral.has(id) ? '中性' : '女装',
  imageUrl: '/inspiration/' + id + '.webp',
  description: '照片搭配 · ' + tags.join('、'),
  author: 'StyleMate 精选灵感', demo: true, published: false,
  garments: tags.map((name, i) => pictured(name, -id * 10 - i, season, style)),
}))

export type Selection = Pick<Outfit,'title'|'scene'|'season'|'style'|'cut'> & {
  key:number; tags:string[]; imageUrl:string; source:string
}
const sources = new Map<number,string>()
export function selectedLooks(rows:Selection[]):Outfit[]{
  return rows.filter(row => selectedOutfits.has(row.key)).map(({key, title, scene, season, style, tags, imageUrl, source, cut})=>{
    const id = -49_000_000_000 - key
    const original=photoLooks.find(look=>look.id===id)
    if(original) return {...original,imageUrl,title}
    const look:Outfit={
      id,title,scene,season,style,tags,cut,imageUrl,
      description:tags.join('、'), author:'StyleMate 精选灵感',demo:true,published:false,
      garments:tags.map((name,i)=>pictured(name,-key*10-i,season,style||'休闲')),
    }
    catalog.set(id,look)
    if(/^https?:\/\//.test(source)) sources.set(id,source)
    return look
  })
}

// Only catalog entries supply credits and alternatives.
const catalog = new Map(photoLooks.map(look => [look.id, look]))
export function photoLinks(post: Outfit) {
  const look = post.demo && catalog.get(post.id)
  if (!look || !look.tags?.length) return
  const id = -look.id - 49_000_000_000
  const alternatives = looks.find(row => row[0] === id)?.[6].flatMap(key => byId.get(key) ?? []) ??
    look.garments.flatMap(g => photoItems.filter(p => p.category===g.category && p.color===g.color).slice(0,1))
  return {
    credits: sources.get(look.id) ?? '/inspiration/credits.html#p' + id,
    alternatives,
  }
}
