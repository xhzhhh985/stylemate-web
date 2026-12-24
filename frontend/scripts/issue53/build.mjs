import {resolve} from 'node:path'
import {importLibrary} from './import.mjs'
const library=process.argv[2] && resolve(process.argv[2])
import {readFile,writeFile,mkdir} from 'node:fs/promises'
import {fileURLToPath} from 'node:url'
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
if(library) await importLibrary(library,data)
const review=library?await readFile('review.js','utf8'):''
const filename=library?'StyleMate-55.html':'StyleMate-54.html'
await writeFile('../../../.local-run/'+filename,(await readFile('issue.html','utf8'))
 .replace('/*CATALOG*/',()=>JSON.stringify(data).replaceAll('<','\\u003c'))
 .replace('/*REVIEW*/',()=>review))