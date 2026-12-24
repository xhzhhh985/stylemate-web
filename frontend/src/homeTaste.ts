import type { Context, Taste } from './lookRanking'
import type { Outfit, Garment } from './outfitTypes'
import { fitsSeason, commonSeason } from './labels.ts'
import { recommendFromWardrobe } from './wardrobeRecommendations.ts'

export function feedback(t: Taste, post: Outfit, like: boolean): Taste {
  const style = post.style
  const hidden = (t.hidden ?? []).filter((id) => id !== post.id)
  if (!like) hidden.push(post.id)
  if (!style) return { ...t, hidden }
  const less = (t.less ?? []).filter((s) => s !== style)
  const styles = t.styles.filter((s) => s !== style)
  if (like) styles.unshift(style)
  else if (!t.styles.includes(style)) less.unshift(style)
  return { ...t, hidden, less, styles: like ? styles : t.styles }
}

export function styleWeight(t: Taste, style: string) {
  const recent = t.views.filter((s) => s === style).length
  const routine =
    t.routine === '校园'
      ? ['休闲', '简约', '运动']
      : t.routine === '职场'
        ? ['通勤', '正式', '简约']
        : []
  return (
    (t.styles.includes(style) ? 32 : 0) +
    Math.min(12, recent * 3) +
    (routine.includes(style) ? 10 : 0) -
    (t.less?.includes(style) ? 28 : 0)
  )
}

export function shortcuts(t: Taste) {
  const base = ['日常通勤', '周末出游', '约会晚餐', '运动休闲', '上学']
  const map: Record<string, string> = {
    通勤: '日常通勤',
    正式: '见客户',
    甜美: '约会晚餐',
    运动: '运动休闲',
    休闲: '周末出游',
    简约: '逛街',
    复古: '演唱会',
  }
  const first = t.routine === '校园' ? ['上学'] : t.routine === '职场' ? ['日常通勤'] : []
  const favorites = Object.keys(map)
    .filter((s) => styleWeight(t, s) > 0)
    .sort((a, b) => styleWeight(t, b) - styleWeight(t, a))
    .map((s) => map[s]!)
  return [...new Set([...first, ...favorites, ...base])]
}

export function wardrobeOrder(ctx: Context, picks: Outfit[]) {
  const { items, taste, season, history, liked, favorites } = ctx
  const interests = new Set(
    history
      .filter((p) => p.serverId && (liked.includes(p.serverId) || favorites.includes(p.serverId)))
      .map((p) => p.style),
  )
  const references = picks.slice(0, 7).flatMap((p) => p.garments)
  const score = (g: Garment) =>
    styleWeight(taste, g.style) +
    (fitsSeason(g.season, season) ? 46 : 0) +
    (interests.has(g.style) ? 9 : 0) +
    (references.some((r) => r.category === g.category && r.color === g.color) ? 12 : 0) +
    (picks.slice(0, 3).some((p) => p.style === g.style) ? 6 : 0)
  return items
    .map((g) => ({ g, score: score(g) }))
    .sort((a, b) => b.score - a.score)
    .map((x) => x.g)
}

export function highlights(rows: Garment[], season: string) {
  const now = rows.filter((g) => fitsSeason(g.season, season))
  const unique = new Map<string, Garment>()
  for (const g of now) if (!unique.has(g.category)) unique.set(g.category, g)
  return [...new Set([...unique.values(), ...rows])].slice(0, 4)
}

export function closetSets(rows: Garment[], season: string, author: string) {
  const results: Outfit[] = []
  const used = new Set<number>()
  const seen = new Set<string>()
  const now = rows.filter((g) => fitsSeason(g.season, season))
  // Only anchor on core pieces. Rotate previously used companions to the back.
  for (const pool of [now, rows]) {
    if (pool === rows && now.length === rows.length) break
    const tried = new Set<string>()
    for (const item of pool) {
      if (results.length === 3) return results
      if (used.has(item.id) || !['上衣', '下装', '连衣裙'].includes(item.category)) continue
      const bucket = item.category + item.season
      if (tried.has(bucket)) continue
      const ordered = [...pool].sort((a, b) => Number(used.has(a.id)) - Number(used.has(b.id)))
      const candidate = recommendFromWardrobe(
        ordered,
        { ...item, season: pool === now ? season : item.season },
        item.id,
        1,
      )[0]
      if (!candidate) {
        tried.add(bucket)
        continue
      }
      const garments = candidate.garments
      const key = garments
        .map((g) => g.id)
        .sort()
        .join(',')
      if (seen.has(key)) continue
      seen.add(key)
      garments.forEach((g) => used.add(g.id))
      results.push({
        id: -30000000000 - results.length,
        title: item.name + '的搭配',
        scene: item.style,
        season: commonSeason(garments.map((g) => g.season)),
        garments,
        style: item.style,
        color: item.color,
        author,
        published: false,
        generated: true,
        description: garments.map((g) => g.name).join(' · '),
      })
    }
    if (results.length) break
  }
  return results
}
