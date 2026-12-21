import type { Garment, Outfit } from './outfitTypes'
import { seasons, fitsSeason } from './labels.ts'

export type Preferences = { height: number | null; weight: number | null; styles: string[] }
export const emptyPreferences = (): Preferences => ({ height: null, weight: null, styles: [] })
export const signature = (look: Outfit) =>
  look.garments
    .map((g) => g.id)
    .sort((a, b) => a - b)
    .join(',')

export function purchaseCheck(product: Garment, items: Garment[]) {
  const compatible = new Set<number>()
  const similar = new Set<number>()
  const base = ['上衣', '下装', '连衣裙']
  for (const s of seasons.filter((s) => fitsSeason(product.season, s))) {
    const pool = items.filter((g) => fitsSeason(g.season, s))
    const categories = new Set([product, ...pool].map((g) => g.category))
    for (const g of pool) {
      if (g.category === product.category) {
        if (g.color === product.color) similar.add(g.id)
        continue
      }
      const pair = [product.category, g.category]
      if (pair.includes('连衣裙') && pair.some((c) => c === '上衣' || c === '下装')) continue
      const dress = categories.has('连衣裙') && !pair.some((c) => c === '上衣' || c === '下装')
      const separates = categories.has('上衣') && categories.has('下装') && !pair.includes('连衣裙')
      if (dress || separates) compatible.add(g.id)
    }
  }
  const matches = items.filter((g) => compatible.has(g.id))
  const basics = matches.filter((g) => base.includes(g.category)).length
  const tip = similar.size
    ? '已有同色同类单品，先比较版型和用途再决定。'
    : !matches.length
      ? '现有衣物搭不成整套，建议先考虑补齐缺少的单品。'
      : basics >= 3 || matches.length >= 5
        ? '有多种搭法，适合反复穿。'
        : '可搭范围较窄，建议先试搭再决定。'
  return { matches, similar: similar.size, tip }
}
