import { colors, fitsSeason } from './labels.ts'
export type MatchTarget = { category: string; color: string; season: string; keyword?: string }
export type MatchGarment = { category: string; color: string; season: string; name?: string; style?: string }
export type MatchOutfit = { season: string; garments: MatchGarment[]; color?: string; title?: string; scene?: string; description?: string; style?: string }
export type TextTarget = MatchTarget & { name: string }

export function parseTextTarget(value: string, categories: readonly string[], searchableTexts: readonly string[] = []): TextTarget | null {
  const name = value.trim()
  if (!name) return null

  const category = categories.find(word => name.includes(word)) ?? (name.includes('裤') ? '下装' : name.includes('裙') ? '连衣裙' : '')
  const color = colors.find(word => name.replaceAll('米白','白').includes(word)) ?? ''
  const season = ['春', '夏', '秋', '冬'].find(word => name.includes(word)) ?? ''
  if (!category && !color && !season) {
    return searchableTexts.some(text => text.includes(name))
      ? { name, category: '', color: '', season: '', keyword: name }
      : null
  }

  return { name, category, color, season }
}

export function matchesOutfit(target: MatchTarget, outfit: MatchOutfit): boolean {
  if (target.season && !fitsSeason(outfit.season,target.season)) return false

  if (target.keyword) {
    return [outfit.title, outfit.scene, outfit.description, outfit.style, ...outfit.garments.flatMap(item => [item.name, item.style])]
      .some(text => text?.includes(target.keyword!))
  }

  if (!target.category && target.color && outfit.color === target.color) return true

  if (!outfit.garments.length) {
    return !target.category && (!target.color || outfit.color === target.color)
  }

  return outfit.garments.some(item =>
    (!target.category || item.category === target.category) &&
    (!target.color || item.color === target.color) &&
    (!target.season || fitsSeason(item.season,target.season)),
  )
}

export function matchesGarment(item: MatchGarment, query: string): boolean {
  const fields = [item.name, item.category, item.color, item.season, item.style]
    .map(field => field?.normalize('NFKC').toLowerCase() ?? '')
  const terms = query.normalize('NFKC').toLowerCase()
    .split(/([春夏秋冬][季天]?|四季|(?:卡其|藏青|酒红|军绿|浅蓝|深灰|[白黑绿蓝棕灰红米粉紫黄橙驼])色?|上衣|下装|连衣裙|外套|鞋子|配饰|[\s,、]+)/)
    .filter(term => term && !/^[\s,、]+$/.test(term))
  return terms.every(term => {
    if (/^[春夏秋冬][季天]?$/.test(term)) return item.season.includes(term[0]!)
    if (term.endsWith('色') && colors.includes(term.slice(0,-1))) return fields.some(field=>field.includes(term.slice(0,-1)))
    return fields.some(field => field.includes(term))
  })
}
