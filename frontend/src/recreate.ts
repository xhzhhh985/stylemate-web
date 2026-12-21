import { fitsSeason } from './labels.ts'
import type { Garment, Outfit } from './outfitTypes'

const seasons = ['春', '夏', '秋', '冬']
export function recreate(reference: Pick<Outfit, 'season' | 'garments'>, closet: Garment[]) {
  const options = seasons.filter(s=>reference.season==='混合'||fitsSeason(reference.season,s))
  // Try one coherent season at a time. Reserve exact matches before substitutes.
  const looks = options.map(season => {
    const available = closet.filter(g => fitsSeason(g.season,season))
    const used = new Set<number>()
    const slots = reference.garments.map(source => {
      const candidates = available.filter(g => g.category === source.category).map(item => ({
        item, score: Number(item.color === source.color) * 4 + Number(item.style === source.style) * 2
          + Number(item.season === source.season),
      })).sort((a, b) => b.score - a.score)
      return { source, candidates, match: undefined as Garment | undefined }
    })
    let score = 0
    for (const slot of [...slots].sort((a, b) => (b.candidates[0]?.score ?? 0) - (a.candidates[0]?.score ?? 0))) {
      const choice = slot.candidates.find(c => !used.has(c.item.id))
      if (!choice) continue
      slot.match = choice.item
      used.add(choice.item.id)
      score += 100 + choice.score
    }
    return { score, slots, season }
  })
  return looks.sort((a, b) => b.score - a.score)[0]!
}
