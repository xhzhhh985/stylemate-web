import {readFile,writeFile,copyFile} from 'node:fs/promises'
import {constants} from 'node:fs'
import {resolve} from 'node:path'
import {fileURLToPath} from 'node:url'

const selection=JSON.parse(await readFile(resolve(process.argv[2]),'utf8'))
if(!selection.locked||!selection.images.length) throw Error('需要已确认的定稿')
process.chdir(fileURLToPath(new URL('../../',import.meta.url)))
const path='src/approved.json'
const backup='../.local-run/approved-before-63.json'
await copyFile(path,backup,constants.COPYFILE_EXCL).catch(e=>{if(e.code!=='EEXIST')throw e})
const previous=JSON.parse(await readFile(backup,'utf8'))
const html=await readFile('../.local-run/StyleMate-63.html','utf8')
const catalog=JSON.parse(html.split('const data=')[1].split(',pages=')[0])
const labels={
 'mag-13212095':['秋','复古',['米色风衣','条纹上衣','百褶长裙','红色贝雷帽']],
 'mag-14927971':['秋','通勤',['驼色长外套','棕色高筒靴','棕色手提包']],
 'mag-8346962':['秋','简约',['黑色外套','黑色长裤','米色围巾','米色手提包']],
}
const keys=new Set(), additions=[]
for(const {id,title,type,status,source} of selection.images){
 const row=catalog[id]
 if(status!=='keep'||type!=='穿搭'||row?.[0]!==title||row[3]!==source)throw Error('清单与审核页不符 '+id)
 if(id.startsWith('mag-')){
   const [season,style,tags]=labels[id]
   const url=new URL(row[4])
   if(url.origin!=='https://img.magnific.com'||!url.pathname.startsWith('/free-photo/'))throw Error(id)
   additions.push({key:5_000_000_000+Number(id.slice(4)),title,season,style,tags,source,imageUrl:url.href,
     scene:style==='通勤'?'通勤':'日常',cut:'女装',chapter:'外套与层次'})
 }else keys.add(id.startsWith('local-')?parseInt(id.slice(6,14),16)+100000:id.startsWith('r')?9000+Number(id.slice(1)):Number(id))
}
const rows=previous.filter(r=>keys.has(r.key))
const insert=rows.findIndex(r=>r.chapter==='外套与层次')
rows.splice(insert<0?rows.length:insert,0,...additions)
if(rows.length!==selection.images.length||new Set(rows.map(r=>r.key)).size!==rows.length)throw Error('清单不完整或重复')
await writeFile(path,JSON.stringify(rows,null,2))
console.log(rows.length,'approved,',additions.length,'external previews')
