export type Goal = {
  name: string
  color: string
  season: string
  category: string
  keyword?: string
  style?: string
  scene?: string
}
export const styles = ['通勤', '休闲', '运动', '复古', '正式', '甜美', '简约']
export function localGoal(value: string, target: Goal | null): Goal | null {
  const name = value.trim()
  const style = styles.find((s) => name.includes(s))
  const scene = ['约会', '通勤', '日常', '运动', '旅行', '聚会', '面试'].find((s) =>
    name.includes(s),
  )
  if (!style && !scene && !target) return null
  return {
    name,
    category: target?.category || '',
    color: target?.color || '',
    season: target?.season || '',
    keyword: style || scene ? undefined : target?.keyword,
    style,
    scene,
  }
}

export function describeGoal(g: Goal) {
  return [
    ...new Set([g.season, g.color, g.category, g.style, g.scene, g.keyword].filter(Boolean)),
  ].join(' · ')
}

export function needsConfirmation(value: string, g: Goal) {
  let rest = value.trim()
  for (const w of [g.category, g.color, g.season, g.style, g.scene, g.keyword])
    if (w) rest = rest.replaceAll(w, '')
  return !!rest.replace(/[色季的款，、。\s]/g, '')
}
