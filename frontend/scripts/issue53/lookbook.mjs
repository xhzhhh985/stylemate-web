import { readFile, writeFile, mkdir } from 'node:fs/promises'
import { fileURLToPath } from 'node:url'
import { createHash } from 'node:crypto'

process.chdir(fileURLToPath(new URL('../../',import.meta.url)))
const edition=process.argv[2]||'58'
if(!/^\d+$/.test(edition))throw Error('Invalid edition')
const rows=JSON.parse(await readFile('src/approved.json','utf8'))
const template=await readFile('scripts/issue53/lookbook.html','utf8')
const seen=new Set()
const images=await Promise.all(rows.map(async row=>{
  if(row.imageUrl.startsWith('https://img.magnific.com/free-photo/')){
    if(seen.has(row.imageUrl)||!row.chapter)throw Error('Invalid external preview')
    seen.add(row.imageUrl)
    return {title:row.title,chapter:row.chapter,file:row.imageUrl,src:row.imageUrl}
  }
  const file=row.imageUrl.split('/').pop()
  if(!/^\d+\.(jpg|webp)$/.test(file)||!row.chapter)throw Error('Invalid selection')
  const bytes=await readFile('public/approved/'+file)
  const hash=createHash('sha256').update(bytes).digest('hex')
  if(seen.has(hash))throw Error('Duplicate '+file)
  seen.add(hash)
  const mime=bytes.toString('ascii',8,12)==='WEBP'?'webp':bytes[0]===137?'png':'jpeg'
  return {title:row.title,chapter:row.chapter,file,src:'data:image/'+mime+';base64,'+bytes.toString('base64')}
}))
const render=items=>template.replace('/*IMAGES*/',()=>JSON.stringify(items).replaceAll('<','\\u003c'))
await mkdir('../.local-run',{recursive:true})
await writeFile('public/approved/index.html',render(images.map(({file,title,chapter})=>({src:file,title,chapter}))))
await writeFile('../.local-run/StyleMate-'+edition+'.html',render(images))
console.log(seen.size,'unique images')
