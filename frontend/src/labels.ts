export const tones: Record<string, string> = {
  白: '#e8dfcb',
  黑: '#414849',
  绿: '#7ba993',
  蓝: '#54758b',
  棕: '#a87a59',
  灰: '#9da6a3',
  红: '#b8746f',
  米: '#eee1c5',
  卡其: '#bda481',
  藏青: '#263553',
  粉: '#e1a6b9',
  紫: '#9276ab',
  黄: '#e9bf50',
  橙: '#d88146',
  酒红: '#732c40',
  驼: '#c49668',
  军绿: '#676f4b',
  浅蓝: '#a1c6e5',
  深灰: '#55595e',
}
export const colors = Object.keys(tones).sort((a, b) => b.length - a.length)
export const seasons = ['春', '夏', '秋', '冬']
export function packSeasons(values: string[]) {
  const selected = seasons.filter((s) => values.includes(s))
  return values.includes('四季') || selected.length === 4 ? '四季' : selected.join('')
}
export function commonSeason(values: string[]) {
  return packSeasons(
    seasons.filter((s) => values.every((v) => !v || v === '四季' || v.includes(s))),
  )
}
export function fitsSeason(value: string, filter: string) {
  return (
    !filter || (filter === '四季' ? value === '四季' : value === '四季' || value.includes(filter))
  )
}
