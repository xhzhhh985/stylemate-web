import type { Outfit, Garment } from './outfitTypes'
import { fitsSeason } from './labels.ts'

export const cuts = ['女装','男装','中性']
export const channels: Record<string, RegExp> = {
  校园: /校园|上课|上学|答辩|自习|早八|社团|汇报|图书馆/,
  职场: /通勤|面试|办公|上班|商务|实习|校招/,
  上班: /上班|办公|通勤|实习/, 自习: /自习|图书馆/,
  早八: /上课|上学|早八/, 实习: /实习/, 面试: /面试|校招/,
  国内街拍: /上海街拍|北京街拍/, 上海街拍: /上海街拍/, 北京街拍: /北京街拍/,
  单品拼搭: /单品拼搭/, 韩系: /韩系穿搭/,
  约会: /约会|聚会|聚餐|咖啡|探店/,
  旅行: /旅行|出游|户外|露营|海边|度假|郊游/,
  户外: /运动|跑步|健身|骑行|打球|户外|徒步|露营/,
}
// Match editorial topics on the occasion and title, never on unrelated garment labels.
export function inChannel(post: Outfit, name: string) {
  return !name || !!channels[name]?.test([post.title, post.scene, post.description?.split(' · ')[0]].join(' '))
}

export function seasonNow(month = new Date().getMonth() + 1) {
  return ['冬','春','夏','秋'][Math.floor(month % 12 / 3)]!
}
export const routines = ['校园','职场']
export type Taste = { routine?: string; cut: string; styles: string[]; views: string[] }
export function readTaste(raw: string | null): Taste {
  try {
    const t = JSON.parse(raw || '{}')
    const strings = (a:unknown) => Array.isArray(a) ? a.filter(x => typeof x === 'string').slice(0,20) : []
    return { routine: routines.includes(t.routine) ? t.routine : '', cut: cuts.includes(t.cut) ? t.cut : '', styles: strings(t.styles), views: strings(t.views) }
  } catch { return {routine:'', cut:'', styles:[], views:[]} }
}

export type Context = {
  taste: Taste; season: string; items: Garment[]; liked: number[]; favorites: number[]; history: Outfit[]
}
export function rankLooks(rows: Outfit[], context: Context) {
  const {taste, season, items, liked, favorites, history} = context
  const interests = new Set(history.filter(p => p.serverId && (liked.includes(p.serverId) ||
    favorites.includes(p.serverId))).map(p => p.style).filter(Boolean))
  const closet = new Set(items.filter(g => fitsSeason(g.season,season)).map(g => g.category + g.color))
  const choices = rows.map((post, position) => {
    const style = post.style || ''
    const preferred = taste.styles.includes(style)
    const aligned = taste.cut && post.cut === taste.cut
    const fit = post.garments.filter(g => closet.has(g.category+g.color)).length / Math.max(1,post.garments.length)
    const recent = taste.views.filter(t => t === style).length
    const score = (preferred ? 16 : 0) + (aligned ? 9 : 0) + (fitsSeason(post.season,season) ? 25 : 0)
      + 20*fit + Math.min(15, (interests.has(style) ? 9 : 0) + recent*3)
      + Math.min(10, Math.log2(1+(post.likes || 0))*2) + 5*(1-position/rows.length)
    const street = post.demo && inChannel(post,'国内街拍')
    const daily = post.demo && (inChannel(post,'校园') || inChannel(post,'职场'))
    const routine = taste.routine && inChannel(post,taste.routine)
    // Offer transitional layers alongside winter looks, never override a season filter.
    const layering = street && season === '冬' && post.season === '秋'
    return {post,score:score + (street ? 12 : 0) + (daily ? 6 : 0)
      + (routine ? 20 : 0) + (layering ? 12 : 0)}
  })
  // Reduce repeated styles/scenes without mutating server order or pagination cursors.
  const result: Outfit[] = []
  while (choices.length) {
    let best = 0, high = -Infinity
    const last = result.at(-1)
    choices.forEach(({post,score},i) => {
      const adjusted = score - (post.style && post.style === last?.style ? 13 : 0)
        - (post.scene && post.scene === last?.scene ? 9 : 0)
        - (post.demo && post.description?.startsWith('单品拼搭') && last?.description?.startsWith('单品拼搭') ? 18 : 0)
      if (adjusted > high) { best = i; high = adjusted }
    })
    result.push(choices.splice(best,1)[0]!.post)
  }
  return result
}
