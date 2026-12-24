import { fitsSeason, seasons } from './labels.ts'
import type { Garment, Outfit } from './outfitTypes'

const families = [
  /包/, /帽/, /围巾|丝巾|领巾/, /腰带/, /领带/, /袜/, /眼镜/,
  /裙裤|裤/, /裙/, /羽绒|棉服/, /大衣|风衣/, /西服|西装/, /夹克/,
  /卫衣/, /衬衫|衬衣/, /针织|毛衣/, /T恤|短袖|白T/i, /吊带|背心/, /靴/, /运动鞋|跑鞋/,
]
function family(item: Garment) {
  return families.findIndex(pattern => pattern.test(item.name || ''))
}
const palettes = [['白','米'],['灰','深灰','黑'],['蓝','浅蓝','藏青'],['卡其','驼','棕'],['绿','军绿'],['红','酒红','粉']]

function candidate(source: Garment, item: Garment) {
  if (source.category !== item.category) return
  const kind = family(source)
  const sameKind = kind >= 0 && kind === family(item)
  // Never fill a bag slot with a hat, or replace a skirt with pants automatically.
  if (kind >= 0 && !sameKind && ['配饰','下装'].includes(source.category)) return
  const sameColor = item.color === source.color
  const similar = !sameColor && palettes.some(p => p.includes(item.color) && p.includes(source.color))
  const sameStyle = item.style === source.style
  const reason = [sameKind && '同类',sameColor ? '同色' : similar ? '近色' : '换色',sameStyle && '同风格'].filter(Boolean).join(' · ')
  const score = (sameColor ? 8 : similar ? 4 : 0) + (sameKind ? 6 : 0) + (sameStyle ? 3 : 0)
  return {item,score,reason}
}

export function recreate(reference: Pick<Outfit, 'season' | 'garments'>, closet: Garment[], preferredSeason = '') {
  const options = seasons.filter(s => !reference.season || reference.season==='混合'||fitsSeason(reference.season,s))
  const looks = (options.length ? options : seasons).map(season => {
    const available = closet.filter(g => fitsSeason(g.season,season))
    const used = new Set<number>()
    const slots = reference.garments.map(source => {
      const candidates = available.filter(g=>g.category===source.category)
        .map(item=>candidate(source,item)).filter(c=>c!==undefined).sort((a,b)=>b.score-a.score)
      return {source,candidates,match:undefined as Garment | undefined}
    })
    let score = 0
    for (const slot of [...slots].sort((a,b)=>a.candidates.length-b.candidates.length ||
      (b.candidates[0]?.score ?? 0)-(a.candidates[0]?.score ?? 0))) {
      const choice = slot.candidates.find(c=>!used.has(c.item.id))
      if (!choice || used.size>=12) continue
      slot.match=choice.item
      used.add(choice.item.id)
      score+=100+choice.score
    }
    return {score,slots,season,matched:used.size}
  })
  return looks.sort((a,b)=>b.matched-a.matched || b.score-a.score ||
    Number(b.season===preferredSeason)-Number(a.season===preferredSeason))[0]!
}

export type Remake = ReturnType<typeof recreate>

// Preserve explicit choices while reflecting changes from the full wardrobe picker.
export function currentSlots(plan: Remake, ids: number[]) {
  const free = new Set(ids)
  const chosen = plan.slots.map(s=>{
    if (s.match && free.delete(s.match.id)) return s.match
  })
  return plan.slots.map((slot,i)=>{
    const match = chosen[i] ?? slot.candidates.find(c=>free.has(c.item.id))?.item
    if(match)free.delete(match.id)
    return {...slot,match,reason:slot.candidates.find(c=>c.item.id===match?.id)?.reason}
  })
}
