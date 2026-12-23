import { inChannel, cuts } from './lookRanking.ts'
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

// Keep narrow occasions separate from broad audiences. Unknown terms still
// have to match the catalog, so an unrelated query never returns the full feed.
const topics: Record<string,string> = {
  大学生:'校园', 大学:'校园', 学生党:'校园', 校园:'校园',
  上课:'早八', 上学:'早八', 早八:'早八', 早八人:'早八',
  职场:'职场', 上班族:'职场', 打工人:'职场', 实习生:'实习', 实习:'实习',
  面试:'面试', 校招:'面试', 通勤:'上班', 上班:'上班', 办公室:'上班', 办公:'上班',
  图书馆:'自习', 自习:'自习', 北京:'北京街拍', 上海:'上海街拍', 国内:'国内街拍',
}
const terms = Object.keys(topics).sort((a,b) => b.length-a.length)
const tokens = new RegExp('(' + [...terms,...cuts,'[春夏秋冬][季天]?','[白黑绿蓝棕灰红黄紫粉橙米]色'].join('|') + ')','g')
export function searchInspiration(rows: Outfit[], query: string, filters: Filters) {
  const conditions = new Set<string>()
  const seasons = new Set<string>()
  const text = query.replace(/(北京|上海|国内)街拍/g,'$1').replace(tokens, word => {
    if (/^[春夏秋冬]/.test(word)) {
      seasons.add(word.charAt(0))
      return ' '
    }
    if (Object.hasOwn(topics,word) || cuts.includes(word)) {
      conditions.add(topics[word] ?? word)
      return ' '
    }
    return ' ' + word + ' '
  })
  const rest = conditions.size || seasons.size ? text.replace(/穿搭|怎么穿/g,' ') : text
  return filterLocal(rows,rest,filters).filter(row => [...seasons].every(s => fitsSeason(row.season,s)) && [...conditions].every(name =>
    cuts.includes(name) ? row.cut === name : inChannel(row,name)))
}
