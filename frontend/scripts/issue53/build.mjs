import {resolve} from 'node:path'
import {importLibrary,appendBatch} from './import.mjs'
const library=process.argv[2] && resolve(process.argv[2])
import {readFile,writeFile,mkdir} from 'node:fs/promises'
import {fileURLToPath} from 'node:url'
const previous=process.argv[3] && resolve(process.argv[3])
const extra=process.argv[4]
if(extra&&(!previous||/[\\/:]/.test(extra)||extra==='..'))throw Error('需要定稿和批次文件夹名')
process.chdir(fileURLToPath(new URL('.',import.meta.url)))
const data=JSON.parse(await readFile('catalog.json','utf8'))
const credits=await readFile('../../public/inspiration/credits.html','utf8')
for(const [id,r] of Object.entries(data)){
 r[0]=r[0].replace('去答辩','').replace('通勤装','套装')
 if(r[2]==='穿搭' && Number(id)<8000) r[1]=r[1].split(' · ').slice(1).join(' · ')
 if(id.startsWith('r')) continue
 if(!r[3]){
 const line=credits.split('\n').find(x=>x.includes('id="p'+id+'"'))
 const links=[...line.matchAll(/href="([^"]+)"/g)]
 r[3]=links[0][1].replaceAll('&amp;','&')
 r[5]=line.replace(/.*?<\/b> · /,'').split('<br>')[0]+' · '+line.split('</a>').at(-2).split('>').pop()
 r[6]=links[1]?.[1]||''
 }
 const path=(+id>=8000?'':'../../public/inspiration/')+id+'.webp'
 r[4]='data:image/webp;base64,'+(await readFile(path)).toString('base64')
}
await mkdir('../../../.local-run',{recursive:true})
if(library) await importLibrary(library,data,!!previous)
if(previous){
 const selection=JSON.parse(await readFile(previous,'utf8'))
 if(!selection.locked || !selection.images.length) throw Error('需要已确认的定稿')
 const keep=new Set()
 for(const {id,status,type} of selection.images){
   if(status!=='keep'||data[id]?.[2]!==type||keep.has(id))throw Error('无法核对定稿 '+id)
   keep.add(id)
 }
 for(const [id,row] of Object.entries(data)){
   if(keep.has(id)){
     row[8]='previous'
     if(id.startsWith('r')){
       const img=await readFile('../../../.local-run/selected/'+id+'.jpg').catch(()=>null)
       if(img) row[4]='data:image/jpeg;base64,'+img.toString('base64')
     }
   }else if(!extra&&row[7]?.startsWith('一整套套装/')){
     row[8]='new'
     if(/05_咖色学院风平铺|09_米白卫衣长裙围巾/.test(row[7]))row[9]='有水印'
   }else delete data[id]
 }
 if(extra)await appendBatch(library,extra,data)
 console.log('定稿',keep.size,'合计',Object.keys(data).length)
}
const review=library?await readFile('review.js','utf8'):''
const filename=extra?'StyleMate-59.html':previous?'StyleMate-56.html':library?'StyleMate-55.html':'StyleMate-54.html'
await writeFile('../../../.local-run/'+filename,(await readFile('issue.html','utf8'))
 .replace('/*CATALOG*/',()=>JSON.stringify(data).replaceAll('<','\\u003c'))
 .replace('/*REVIEW*/',()=>review))