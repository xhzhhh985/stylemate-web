import { fitsSeason } from './labels.ts'
import { searchOutfits } from './outfitBrowse.ts'
import type { Outfit } from './outfitTypes'

export type Filters = { style: string; season: string; color: string; category: string; sort: 'latest' | 'likes' }
export const defaults = (): Filters => ({ style: '', season: '', color: '', category: '', sort: 'latest' })

export function filterLocal(rows: Outfit[], q: string, filters: Filters) {
  const { style, season, color, category, sort } = filters
  const result = searchOutfits(rows, q.replace(/([春夏秋冬])[季天]/g, '$1').replace(/([白黑绿蓝棕灰红黄紫粉橙米])色/g, '$1')).filter(row =>
    (!style || row.style?.includes(style) || row.scene.includes(style)) &&
    fitsSeason(row.season,season) &&
    (!color || row.color?.includes(color) || row.garments.some(g => g.color.includes(color))) &&
    (!category || row.garments.some(g => g.category === category)),
  )
  if (sort === 'likes') result.sort((a, b) => (b.likes ?? 0) - (a.likes ?? 0))
  return result
}
