import {readFile,writeFile} from 'node:fs/promises'
import {fileURLToPath} from 'node:url'
import {resolve} from 'node:path'

const selection=JSON.parse(await readFile(resolve(process.argv[2]),'utf8'))
if(!selection.locked)throw Error('请提供定稿清单')
process.chdir(fileURLToPath(new URL('.',import.meta.url)))
const previous=await readFile('../../../.local-run/StyleMate-59.html','utf8')
const catalog=JSON.parse(previous.split('const data=')[1].split(',pages=')[0])
const approved=JSON.parse(await readFile('../../src/approved.json','utf8'))
const keys=new Map(approved.map((row,index)=>[row.imageUrl.split('/').pop().split('.')[0],{...row,index}]))
const data={}
for(const {id,status,title} of selection.images){
 const row=catalog[id]
 if(!row||title!==row[0]||status!=='keep'||data[id])throw Error('无法核对 '+id)
 const key=id.startsWith('local-')?parseInt(id.slice(6,14),16)+100000:id.startsWith('r')?9000+Number(id.slice(1)):Number(id)
 const matched=keys.get(String(key))
 if(!matched)throw Error('缺少画册记录 '+id)
 row[8]='previous'
 row[10]=matched.chapter
 row[11]=matched.index
 data[id]=row
}
// External preview links only. Keep the original page available for attribution.
const candidates=[
  [
    "米色风衣与红色贝雷帽",
    "https://www.magnific.com/free-photo/happy-lady-red-beret-trench-poses-with-tickets-beige-background-joyful-young-woman-long-stylish-skirt-autumn-coat-looks-camera_13212095.htm",
    "https://img.magnific.com/free-photo/happy-lady-red-beret-trench-poses-with-tickets-beige-background-joyful-young-woman-long-stylish-skirt-autumn-coat-looks-camera_197531-18702.jpg"
  ],
  [
    "驼色长外套与高筒靴",
    "https://www.magnific.com/free-photo/young-woman-beige-coat-walking-outdoors-black-wall-background_14927971.htm",
    "https://img.magnific.com/free-photo/young-woman-beige-coat-walking-outdoors-black-wall-background_1303-27301.jpg"
  ],
  [
    "黑色外套与浅色围巾",
    "https://www.magnific.com/free-photo/fashion-model-black-trenchcoat-beige-handbag_8346962.htm",
    "https://img.magnific.com/free-photo/fashion-model-black-trenchcoat-beige-handbag_114579-8565.jpg"
  ]
]
for(const [title,link,url] of candidates){
 const id='mag-'+link.match(/_(\d+)\.htm/)[1]
 data[id]=[title,'外套 风衣 大衣','穿搭',link,url,'Magnific · 在线预览','','','new','',null,-1]
}
const script=await readFile('review.js','utf8')
const template=await readFile('issue.html','utf8')
await writeFile('../../../.local-run/StyleMate-63.html',template
 .replace('/*CATALOG*/',()=>JSON.stringify(data).replaceAll('<','\\u003c'))
 .replace('/*REVIEW*/',()=>script))
console.log(selection.images.length,candidates.length)
