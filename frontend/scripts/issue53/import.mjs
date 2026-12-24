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
