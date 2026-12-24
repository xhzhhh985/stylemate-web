import {readFile,readdir} from 'node:fs/promises'
import {join,parse} from 'node:path'
import {createHash} from 'node:crypto'

export async function importLibrary(root,data,additional=false){
 const sources=new Map()
 const csv=await readFile(join(root,'素材清单.csv'),'utf8').catch(e=>{
   if(e.code!=='ENOENT') throw e
   return ''
 })
 for(const row of csv.split(/\r?\n/)){
   const [,folder,name,,,,,link]=row.split(',')
   if(/^https?:\/\//i.test(link)) sources.set(folder.replaceAll(' / ','/')+'/'+name,new URL(link).href)
 }
 for(const type of (additional?['穿搭','单品','一整套套装']:['穿搭','单品'])){
   const dir=join(root,type)
   const files=(await readdir(dir,{recursive:true})).sort((a,b)=>a.localeCompare(b,'zh-CN'))
   for(const path of files){
     if(type==='一整套套装'&&!/[\\/]/.test(path))continue
     const {name,ext}=parse(path)
     if(!/^\.(jpe?g|webp|png)$/i.test(ext))continue
     const bytes=await readFile(join(dir,path))
     const id='local-'+createHash('sha256').update(bytes).digest('hex')
     if(data[id])continue
     const relative=type+'/'+path.replaceAll('\\','/')
     const title=name.replace(/^\d+_/,'').replace(/[<>&"]/g,'')
     const mime=ext.slice(1).toLowerCase().replace(/^jpg$/,'jpeg')
     data[id]=[title,relative.split('/').slice(1,-1).join(' '),type==='单品'?type:'穿搭',sources.get(relative)||'',
       'data:image/'+mime+';base64,'+bytes.toString('base64'),'本地图库','',relative]
   }
   console.log(type,Object.values(data).filter(r=>r[7]?.startsWith(type+'/')).length)
 }
}

export async function appendBatch(root, folder, data){
 const dir=join(root,folder)
 const csv=await readFile(join(dir,'素材清单.csv'),'utf8')
 const hashes=new Set(Object.values(data).filter(r=>r[4].startsWith('data:')).map(r=>
   createHash('sha256').update(Buffer.from(r[4].split(',')[1],'base64')).digest('hex')))
 const counts=new Map()
 for(const line of csv.trim().split(/\r?\n/).slice(1)){
   const [,category,file,,,,,source]=line.split(',')
   if(!category||!file||/[\\/:]/.test(category+file)||category==='..'||!/^https?:\/\//i.test(source)||!file.endsWith('.jpg'))throw Error('清单格式错误 '+line)
   const bytes=await readFile(join(dir,category,file))
   if(bytes.readUInt16BE()!==0xffd8)throw Error('不是 JPEG '+file)
   const hash=createHash('sha256').update(bytes).digest('hex')
   if(hashes.has(hash)){console.log('重复图片',file);continue}
   hashes.add(hash)
   const title=parse(file).name.replace(/^\d+_/,'').replace(/[<>&"]/g,'').replaceAll('+',' · ')
   data['local-'+hash]=[title,category,'穿搭',new URL(source).href,
     'data:image/jpeg;base64,'+bytes.toString('base64'),'本地图库','',[folder,category,file].join('/'),'new','',category]
   counts.set(category,(counts.get(category)||0)+1)
 }
 console.log(Object.fromEntries(counts))
}
