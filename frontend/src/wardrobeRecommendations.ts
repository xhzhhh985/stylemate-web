import priors from './data/compatibility.json' with { type: 'json' }
import type { MatchTarget } from './matchRules'

export type WardrobeItem = {
  id: number
  name: string
  category: string
  color: string
  season: string
  style: string
}

export type WardrobeLook<T extends WardrobeItem> = { garments: T[]; score: number }

const pairCounts = priors.pairCounts as Record<string, number>
const categoryCounts = priors.categoryCounts as Record<string, number>

function pairScore(left: string, right: string): number {
  const key = [left, right].sort().join('|')
  return (pairCounts[key] ?? 0) / Math.max(1, categoryCounts[left] ?? 1)
}

function inSeason(item: WardrobeItem, season: string): boolean {
  return !season || item.season === season || item.season === '四季'
}

function fitsAnchor(item: WardrobeItem, target: MatchTarget): boolean {
  return (
    (!target.category || item.category === target.category) &&
    (!target.color || item.color === target.color) &&
    inSeason(item, target.season) &&
    (!target.keyword || `${item.name}${item.style}`.includes(target.keyword))
  )
}

function compatibleSeason(left: WardrobeItem, right: WardrobeItem): boolean {
  return left.season === '四季' || right.season === '四季' || left.season === right.season
}

function lookScore(items: WardrobeItem[], anchor: WardrobeItem): number {
  let score = 0
  for (const item of items) {
    if (item.id === anchor.id) continue
    score += pairScore(anchor.category, item.category)
    if (item.style === anchor.style) score += 0.12
    if (item.color === anchor.color) score += 0.05
  }
  return score
}

/** Recommend only real wardrobe items. Dataset counts rank options; garment rules keep outfits wearable. */
export function recommendFromWardrobe<T extends WardrobeItem>(
  items: readonly T[],
  target: MatchTarget & { styleFilter?: string },
  anchorId?: number,
  limit = 8,
): WardrobeLook<T>[] {
  const anchors = items.filter(
    (item) => (anchorId === undefined || item.id === anchorId) && fitsAnchor(item, target),
  )
  const found = new Map<string, WardrobeLook<T>>()
  // Examine every eligible garment, then bound combinations per season.
  // Selection mode puts required IDs first, so each remains in its own bucket.
  const groups = new Map<string, Map<string, T[]>>()
  for (const item of items) {
    if (!inSeason(item, target.season)) continue
    const bySeason = groups.get(item.category) ?? new Map<string, T[]>()
    const bucket = bySeason.get(item.season) ?? []
    bucket.push(item)
    bySeason.set(item.season, bucket)
    groups.set(item.category, bySeason)
  }
  for (const group of groups.values()) {
    for (const bucket of group.values()) {
      if (target.styleFilter)
        bucket.sort(
          (a, b) => Number(b.style === target.styleFilter) - Number(a.style === target.styleFilter),
        )
      bucket.splice(8)
    }
  }

  for (const anchor of anchors) {
    const options = (category: string) => {
      const buckets = groups.get(category)
      if (!buckets) return []
      return Array.from(buckets.values())
        .flat()
        .filter((i) => i.id !== anchor.id && compatibleSeason(anchor, i))
    }
    const extras = ['鞋子', '外套', '配饰'].map((c) => [c, options(c)] as const)
    const bases: T[][] = []
    if (anchor.category === '连衣裙') bases.push([anchor])
    else if (anchor.category === '上衣')
      bases.push(...options('下装').map((item) => [anchor, item]))
    else if (anchor.category === '下装')
      bases.push(...options('上衣').map((item) => [item, anchor]))
    else {
      const tops = options('上衣')
      const bottoms = options('下装')
      for (const top of tops)
        for (const bottom of bottoms) {
          if (compatibleSeason(top, bottom)) bases.push([top, bottom])
        }
      bases.push(...options('连衣裙').map((item) => [item]))
    }

    for (const base of bases) {
      if (!base.every((item) => compatibleSeason(anchor, item))) continue
      const selected = [...base]
      if (!selected.some((item) => item.id === anchor.id)) selected.push(anchor)
      for (const [category, choices] of extras) {
        if (selected.some((item) => item.category === category)) continue
        const choice = choices.find((item) =>
          selected.every((other) => compatibleSeason(other, item)),
        )
        if (choice) selected.push(choice)
      }
      if (
        selected.length < 2 ||
        (target.styleFilter && !selected.some((i) => i.style === target.styleFilter))
      )
        continue
      const key = selected
        .map((item) => item.id)
        .sort((a, b) => a - b)
        .join(',')
      const score = lookScore(selected, anchor)
      if (!found.has(key) || found.get(key)!.score < score)
        found.set(key, { garments: selected, score })
    }
  }

  return [...found.values()].sort((a, b) => b.score - a.score).slice(0, limit)
}

/** A selected set must fit the one-piece or top-and-bottom outfit structure. */
export function wardrobeSelectionIssue<T extends WardrobeItem>(
  items: readonly T[],
  selectedIds: readonly number[],
): string | null {
  if (!selectedIds.length) return '请先从衣橱选择衣物。'
  const selected = [...new Set(selectedIds)].map((id) => items.find((item) => item.id === id))
  if (selected.some((item) => !item)) return '选择的衣物已不在衣橱中，请重新选择。'
  const garments = selected as T[]
  const seasons = new Set(garments.map((item) => item.season).filter((season) => season !== '四季'))
  if (seasons.size > 1) return '所选衣物的季节不一致，请调整后再推荐。'
  if (
    garments.some((item) => item.category === '连衣裙') &&
    garments.some((item) => ['上衣', '下装'].includes(item.category))
  ) {
    return '连衣裙不能与上衣或下装同时作为这一套的基础衣物。'
  }
  const categories = new Set<string>()
  for (const item of garments) {
    if (categories.has(item.category)) return `同一套暂不支持选择多件${item.category}，请保留一件。`
    categories.add(item.category)
  }
  return null
}

/** Keep every selected item in every result; never substitute another wardrobe item for it. */
export function recommendFromWardrobeSelection<T extends WardrobeItem>(
  items: readonly T[],
  selectedIds: readonly number[],
  limit = 8,
): WardrobeLook<T>[] {
  if (wardrobeSelectionIssue(items, selectedIds)) return []
  const required = [...new Set(selectedIds)].map((id) => items.find((item) => item.id === id)!)
  const requiredSet = new Set(required.map((item) => item.id))
  const ordered = [...required, ...items.filter((item) => !requiredSet.has(item.id))]
  const anchor = required[0]!
  const season = required.find((i) => i.season !== '四季')?.season ?? ''
  const selectedCategories = new Set(required.map((i) => i.category))
  const pool = ordered.filter((i) => requiredSet.has(i.id) || !selectedCategories.has(i.category))
  return recommendFromWardrobe(pool, { ...anchor, season }, anchor.id, Number.POSITIVE_INFINITY)
    .filter((look) =>
      required.every((item) => look.garments.some((garment) => garment.id === item.id)),
    )
    .slice(0, limit)
}

/** ID zero is reserved for the unowned product, never a saved garment. */
export function recommendProduct<T extends WardrobeItem>(
  items: readonly T[],
  product: T,
  trial: boolean,
) {
  const pool = trial ? [product, ...items] : items
  const target = {
    category: product.category,
    season: product.season,
    color: trial ? product.color : '',
  }
  const looks = recommendFromWardrobe(pool, target, trial ? product.id : undefined, Infinity)
  const score = (look: WardrobeLook<T>) => {
    const anchor = look.garments.find((i) => i.category === product.category)!
    return Number(anchor.color === product.color) * 2 + Number(anchor.style === product.style)
  }
  for (const look of looks)
    look.garments.sort(
      (a, b) => Number(b.category === product.category) - Number(a.category === product.category),
    )
  return looks.sort((a, b) => score(b) - score(a)).slice(0, 8)
}

/** One search may pin owned garments, add a temporary product and constrain the whole look. */
export function composeLooks<T extends WardrobeItem>(
  items: readonly T[],
  selected: number[],
  target: MatchTarget & { style?: string },
  product?: T,
  trial = false,
  limit = 8,
): WardrobeLook<T>[] {
  const pool = trial && product ? [product, ...items] : [...items]
  const fixed = trial && product ? [product.id, ...selected] : selected
  if (fixed.length && wardrobeSelectionIssue(pool, fixed)) return []
  const required = fixed.map((id) => pool.find((g) => g.id === id)!)
  const pinnedSeason = required.find((g) => g.season !== '四季')?.season
  const productSeason = product?.season === '四季' ? '' : product?.season
  const season = target.season || pinnedSeason || productSeason || ''
  if ((pinnedSeason && pinnedSeason !== season) || (productSeason && productSeason !== season))
    return []
  const used = new Set(required.map((g) => g.category))
  const candidates = [
    ...required,
    ...pool.filter((g) => !used.has(g.category) && inSeason(g, season)),
  ]
  // Pin related categories before limiting the combinations so late matches are kept.
  const needAnchor = !!(target.category || target.color || target.keyword)
  const satisfy = (g: T) => fitsAnchor(g, target)
  const similar = product && !trial
  const similarity = (g: T) =>
    product ? Number(g.color === product.color) * 2 + Number(g.style === product.style) : 0
  const possible = similar
    ? candidates
        .filter((g) => g.category === product.category)
        .sort((a, b) => similarity(b) - similarity(a))
    : [undefined]
  const found = new Map<string, WardrobeLook<T>>()
  for (const option of possible) {
    const pins = option && !fixed.includes(option.id) ? [...required, option] : required
    const choices =
      needAnchor && !pins.some(satisfy)
        ? candidates.filter((g) => satisfy(g) && !pins.some((p) => p.category === g.category))
        : [undefined]
    for (const choice of choices) {
      const locked = choice ? [...pins, choice] : pins
      const cats = new Set(locked.map((g) => g.category))
      const subset = [...locked, ...candidates.filter((g) => !cats.has(g.category))]
      const anchor = locked[0]
      const looks = recommendFromWardrobe(
        subset,
        { category: '', color: '', season, styleFilter: target.style },
        anchor?.id,
        Infinity,
      )
      for (const look of looks) {
        if (!locked.every((g) => look.garments.some((x) => x.id === g.id))) continue
        const key = look.garments
          .map((g) => g.id)
          .sort()
          .join(',')
        const lead = option ?? anchor
        if (lead) look.garments.sort((a, b) => Number(b.id === lead.id) - Number(a.id === lead.id))
        if (option) look.score += similarity(option) * 10
        if (!found.has(key)) found.set(key, look)
      }
      if (found.size >= limit * 3) break
    }
    if (found.size >= limit * 3) break
  }
  return [...found.values()].sort((a, b) => b.score - a.score).slice(0, limit)
}
