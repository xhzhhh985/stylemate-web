import type { Garment } from './outfitTypes'

const easy = ['休闲', '简约', '运动']
const active = ['运动', '休闲']
const smart = ['正式', '通勤', '简约']
const social = ['甜美', '简约', '复古']
type Scene = [string, RegExp, string[]]
const scenes: Scene[] = [
  ['爬山', /爬山|登山|爬坡|爬[一-龥]{1,4}山/, active],
  ['徒步', /徒步|远足|hiking/i, active],
  ['露营', /露营|野营|野餐|郊游|踏青/, easy],
  ['跑步', /跑步|晨跑|夜跑|慢跑|跑马拉松/, active],
  ['健身', /健身房|健身|锻炼|撸铁|瑜伽/, active],
  ['骑行', /骑行|骑车|骑自行车/, active],
  ['打球', /打(?:羽毛|篮|足|网|乒乓|排)?球|踢足球/, active],
  ['运动', /运动休闲|运动/, active],
  ['面试', /面试|应聘|求职/, smart],
  ['答辩', /毕业答辩|论文答辩|答辩|演讲|汇报/, smart],
  ['商务会议', /商务会议|开会|见客户|商务洽谈|出差/, smart],
  ['通勤', /日常通勤|上班|通勤|办公|工作日/, smart],
  ['上学', /上学|返校|校园|学校/, easy],
  ['上课', /上课|听课/, easy],
  ['自习', /自习室|自习|图书馆|备考|考试/, easy],
  ['毕业典礼', /毕业典礼|拍毕业照/, smart],
  ['婚礼', /婚礼|婚宴|喝喜酒/, smart],
  ['约会', /约会晚餐|约会|相亲|见对象/, social],
  ['聚餐', /聚餐|聚个餐|吃饭|吃火锅|吃晚饭|吃晚餐/, social],
  ['聚会', /同学聚会|生日会|聚会|派对|团建|年会/, social],
  ['演唱会', /演唱会|音乐节|看演出/, ['休闲', '复古']],
  ['看电影', /看电影|电影院/, easy],
  ['逛街', /逛街|逛商场|购物/, easy],
  ['散步', /散步|遛狗|遛弯|逛公园/, easy],
  ['海边', /海边|沙滩|海岛/, ['休闲', '甜美']],
  ['旅行', /周末出游|出游|旅游|旅行|出去玩儿?|出门玩|去玩|度假/, easy],
  ['居家', /在家|居家|宅家/, easy],
  ['日常', /日常|出门/, easy],
]
export const moreScenes = [
  '上学',
  '答辩',
  '面试',
  '见客户',
  '爬山',
  '徒步',
  '露营',
  '跑步',
  '健身',
  '骑行',
  '打球',
  '约会',
  '聚餐',
  '婚礼',
  '演唱会',
  '逛街',
  '海边',
  '居家',
]
export function detectScene(text: string) {
  for (const [scene, pattern] of scenes) {
    const word = text.match(pattern)?.[0]
    if (word) return { scene, word }
  }
}
type Item = Pick<Garment, 'name' | 'category' | 'style'>
const hiking = (scene?: string) => scene === '爬山' || scene === '徒步'
export function outdoorCandidate(g: Item, scene?: string) {
  if (!hiking(scene)) return true
  if (g.category === '鞋子')
    return (
      !/凉鞋|高跟|拖鞋|乐福|皮鞋|长靴/.test(g.name) &&
      (g.style === '运动' || /户外|登山|徒步|越野|运动/.test(g.name))
    )
  if (g.category === '配饰') return !/手提|托特|单肩|小包|耳环|项链/.test(g.name)
  return g.category !== '连衣裙' && !/裙|西装|大衣/.test(g.name)
}
export function sceneScore(g: Item, scene?: string) {
  const preferred = scenes.find((s) => s[0] === scene)?.[2]
  if (!preferred) return 0
  const i = preferred.indexOf(g.style)
  let score = i < 0 ? 0 : 1 - i * 0.2
  if (preferred === active) {
    if (g.category === '鞋子') score += g.style === '运动' ? 3 : -3
    if (/裙|凉鞋|高跟|手提|托特/.test(g.name)) score -= 3
    if (hiking(scene) && /户外|速干|冲锋|登山|徒步|越野/.test(g.name)) score += 4
  }
  return score
}
