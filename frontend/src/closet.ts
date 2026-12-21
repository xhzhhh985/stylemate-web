import type { Garment, Category } from './outfitTypes'
import { matchesGarment } from './matchRules.ts'

export const categories = ['上衣', '下装', '连衣裙', '外套', '鞋子', '配饰'] as const satisfies readonly Category[]
export const batchSize = 24
export const initialFilters = () => ({ category: '', query: '', season: '', color: '', style: '', oldest: false })

// Both the server and the guest wardrobe prepend newly added items.
export function selectGarments(items: Garment[], filters: ReturnType<typeof initialFilters>) {
  const { category, query, season, color, style, oldest } = filters
  const result = items.filter(g =>
    (!category || category === g.category) && (!season || g.season.includes(season))
    && (!color || color === g.color) && (!style || style === g.style)
    && (!query.trim() || matchesGarment(g, query)),
  )
  return oldest ? result.reverse() : result
}

export function previews(items: Garment[], columns: number) {
  const groups = [{ label: '最近添加', category: '', total: items.length, items: items.slice(0, columns) }]
  if (items.length > columns) {
    for (const category of categories) {
      const rows = items.filter(g => g.category === category)
      if (rows.length) groups.push({ label: category, category, total: rows.length, items: rows.slice(0, columns) })
    }
  }
  return groups
}
