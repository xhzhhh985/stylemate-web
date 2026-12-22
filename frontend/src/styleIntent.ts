import { detectScene } from './scenes.ts'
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
  return value
    .trim()
    .replace(/([春夏秋冬])(?:天|季)/g, '$1')
    .replace(/米白/g, '白')
}

// Only accept short activity phrases. Leave extra conditions for the intent parser.
function activity(text: string) {
  const phrase = text.replace(/^(?:今天|明天|周末)?(?:我想|想|准备|打算)?/, '')
  if (/[不别没穿衣裤裙鞋色]/.test(phrase)) return
  return /^(?:参加|去看|去听|去逛|去参加|看|逛|参观|出席|拜访|去打)[一-龥]{2,9}$/.test(phrase)
    ? phrase
    : undefined
}

export function localGoal(value: string, target: Goal | null): Goal | null {
  const name = value.trim()
  const normalized = normalizeRequest(name)
  const detected = detectScene(normalized)
  const scene = detected?.scene ?? activity(name)
  const style = styles.find((s) => name.includes(s)) ?? (scene === '通勤' ? '通勤' : undefined)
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
  const detected = detectScene(rest)
  if (detected && g.scene === detected.scene) {
    rest = rest
      .replace(detected.word, '')
      .replace(
        /^(?:这周末|周末|今天|明天|后天|下周|周[一二三四五六日])?(?:早上|上午|中午|下午|晚上)?(?:我想|我要|想要|准备|打算|想|要)?(?:和|跟)?(?:朋友们?|同学|家人|闺蜜|对象)?(?:一起)?(?:去参加|参加|去看|去|看)?/,
        '',
      )
      .replace(/(?:怎么穿|穿什么|穿啥|如何搭配|怎么搭配)[？?]?$/, '')
  }
  for (const w of [
    g.category,
    g.color,
    g.season,
    g.style,
    detected ? undefined : g.scene,
    g.keyword,
  ])
    if (w) rest = rest.replace(w, '')
  if (detected) rest = rest.replace(/^去$/, '')
  return !!rest.replace(/[色季的款，、。！？?!\s]/g, '')
}
