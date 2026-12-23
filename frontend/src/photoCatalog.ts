import { tones } from './labels.ts'
import { looks, pieces } from './photoData.ts'
import type { Garment, Outfit } from './outfitTypes'

export const photoItems: Garment[] = pieces.map(([id, name, category, color, season, style]) => ({
  id, name, category, color, season, style,
  tone: tones[color]!, surface: '#f0eee9', imageUrl: '/inspiration/' + id + '.webp',
}))

// Use the actual photographed pieces for search, comparison and recreation.
// The separately licensed wardrobe examples in the detail view are substitutes.
function pictured(name: string, id: number, season: string, style: string): Garment {
  const category = /连衣裙|吊带长裙/.test(name) ? '连衣裙'
    : /鞋|靴/.test(name) ? '鞋子'
    : /包|帽|带$|围巾|丝巾|发箍|手套|袜/.test(name) && name !== '黑色吊带' ? '配饰'
    : /裤|裙/.test(name) ? '下装'
    : /外套|西装|夹克|大衣|羽绒|马甲|皮衣|开衫|风衣/.test(name) ? '外套' : '上衣'
  const color = name.startsWith('卡其') ? '卡其' : name.match(/[白黑灰绿黄棕粉米蓝红橙紫]/)?.[0] ??
    (/浅色|裸色|丝巾|运动鞋/.test(name) ? '米' : /牛仔/.test(name) ? '蓝' : /豹纹/.test(name) ? '棕' : '黑')
  return { name, id, category, color, season, style, tone: tones[color]!, surface: '#f0eee9' }
}

const byId = new Map(photoItems.map(item => [item.id, item]))
// Editorial styling categories for these outfits only, independent of the person wearing them.
const menswear = new Set([5019,7101,7109,7448,5020,514,2058,3635,2098,1300,12,1317,3619])
const neutral = new Set([6335,7100,7102,7105,7106,508,3728,3715,13,2040,1396,2109,3712,3733,3634])
export const photoLooks: Outfit[] = looks.map(([id, title, scene, season, style, tags, keys]) => ({
  id: -49_000_000_000 - id, title, scene, season, style, tags,
  cut: menswear.has(id) ? '男装' : neutral.has(id) ? '中性' : '女装',
  imageUrl: '/inspiration/' + id + '.webp',
  description: (id >= 7100 && id < 7200 ? '单品拼搭' : [5017,5019,5020,5021].includes(id) ? '上海街拍' :
    id === 7448 ? '韩系穿搭' : id >= 6300 ? '北京街拍' : '照片搭配') + ' · ' + tags.join('、'),
  author: 'StyleMate 精选灵感', demo: true, published: false,
  garments: id >= 7100 && id < 7200 ? keys.map(key => ({...byId.get(key)!, season})) : tags.map((name, i) => pictured(name, -id * 10 - i, season, style)),
}))

// Only the public catalog can supply outbound search terms.
const catalog = new Map(photoLooks.map(look => [look.id, look]))
export function photoLinks(post: Outfit, index = 0) {
  const look = post.demo && catalog.get(post.id)
  if (!look || !look.tags?.length) return
  const item = look.tags[index] ?? look.tags[0]!
  const keyword = encodeURIComponent(item)
  const id = -look.id - 49_000_000_000
  const alternatives = looks.find(row => row[0] === id)![6].map(key => byId.get(key)!)
  return {
    credits: '/inspiration/credits.html#p' + id,
    notes: 'https://www.xiaohongshu.com/search_result?keyword=' +
      encodeURIComponent([item, look.scene, '穿搭'].join(' ')),
    taobao: 'https://s.taobao.com/search?q=' + keyword,
    jd: 'https://search.jd.com/Search?keyword=' + keyword + '&enc=utf-8',
    item, alternatives,
  }
}
