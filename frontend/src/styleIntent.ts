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
function normalizeRequest(value: string) {
  return value.trim()
    .replace(/([春夏秋冬])(?:天|季)/g, '$1')
    .replace(/米白/g,'白')
    .replace(/上班|办公/g, '通勤')
    .replace(/(?:今天|明天|周末)?(?:我想|想|准备|打算)?(?:出去玩(?:儿)?|出门玩|去玩|出游|旅游)/g, '旅行')
    .replace(/逛街|散步/g, '日常')
}

export function localGoal(value: string, target: Goal | null): Goal | null {
  const name = value.trim()
  const normalized = normalizeRequest(name)
  const style = styles.find((s) => name.includes(s)) ??
    (normalized.includes('通勤') ? '通勤' : undefined)
  const scene = ['约会', '通勤', '日常', '运动', '旅行', '聚会', '面试'].find((s) =>
    normalized.includes(s),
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
  let rest = normalizeRequest(value)
  for (const w of [g.category, g.color, g.season, g.style, g.scene, g.keyword])
    if (w) rest = rest.replaceAll(w, '')
  return !!rest.replace(/[色季的款，、。\s]/g, '')
}
