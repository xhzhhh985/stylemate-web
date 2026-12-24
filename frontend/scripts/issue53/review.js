review=(()=>{
 const batch=all.some(id=>data[id][8]==='previous')
 const categories=[...new Set(all.map(id=>data[id][10]).filter(Boolean))]
 const round=all.some(id=>id.startsWith('mag-'))
 const key=round?'stylemate.selection.63':categories.length?'stylemate.selection.59':batch?'stylemate.selection.56':'stylemate.selection.55'
 const ids=batch?[...all.filter(id=>data[id][8]==='new'),...all.filter(id=>data[id][8]==='previous')]:[...all.filter(id=>data[id][7]),...all.filter(id=>!data[id][7])]
 if(round) ids.sort((a,b)=>data[a][11]-data[b][11])
 let marks={},locked=false,saved=true
 try{
   const state=JSON.parse(localStorage.getItem(key)||'{}')
   marks=state.marks||marks
   locked=!!state.locked&&ids.some(id=>marks[id]==='keep')
 }catch{saved=false}
 // Earlier locked exports included only explicit keeps. Preserve those exact choices.
 for(const id of ids) marks[id]=marks[id]==='drop'||(locked&&marks[id]!=='keep')?'drop':'keep'
 const bar=document.createElement('div')
 bar.id='review'
 q('header').after(bar)
 dlg.querySelector('div').after(document.createElement('aside'))
 const kept=()=>ids.filter(id=>marks[id]==='keep')
 const status=id=>marks[id]
 let filter='keep',source=batch&&!round?'new':'all'
 function save(){
   try{localStorage.setItem(key,JSON.stringify({marks,locked}));saved=true}
   catch{saved=false}
 }
 function list(){
   document.body.classList.toggle('reviewing',!locked)
   if(locked)return kept()
   return ids.filter(id=>(source==='all'||data[id][10]===source||(batch?data[id][8]===source:!!data[id][7]===(source==='local')))&&
     status(id)===filter)
 }
 function controls(id){
   if(locked)return ''
   const removed=status(id)==='drop'
   return '<div class="actions" data-key="'+id+'"><button data-mark="'+(removed?'keep':'drop')+'">'+(removed?'恢复':'删除')+'</button></div>'
 }
 function update(){

   const n=kept().length,d=ids.filter(id=>marks[id]==='drop').length
   bar.innerHTML=(locked?'':'<select aria-label="素材来源"><option value="all">全部图库</option>'+(batch?'<option value="new">本轮新增</option><option value="previous">上轮定稿</option>':'<option value="local">新增图库</option><option value="old">原有图库</option>')+'</select>'+
     '<select aria-label="审核状态"><option value="keep">入选</option><option value="drop">已删除</option></select>')+
     '<summary>'+(locked?'已定稿 '+n+' 张':'当前 '+visible.length+' 张 · 共入选 '+n+' 张 · 已删除 '+d+' 张')+'</summary>'+
     (saved?'':'<b>浏览器无法保存，请导出清单</b>')+
     '<button id="export">导出清单</button><button class="go">'+(locked?'继续审核':'最终确定')+'</button>'
   if(!locked){
     const [a,b]=bar.querySelectorAll('select')
     for(const name of categories)a.add(new Option(name,name))
     if(round){a.options[1].text='Magnific 新图';a.options[2].text='原画册'}
     a.value=source;b.value=filter
     a.onchange=()=>{source=a.value;render();scrollTo(0,0)}
     b.onchange=()=>{filter=b.value;render();scrollTo(0,0)}
   }
   q('#export').onclick=download
   bar.querySelector('.go').onclick=()=>{
     if(!locked){
       if(!n)return alert('已全部删除，请先恢复至少一张图片。')
       const count=kept().filter(id=>data[id][2]==='穿搭').length
       page=count?0:1
     }
     locked=!locked
     source='all';filter='keep'
     save();go(page)
     if(locked)download()
   }
 }
 function download(){
   const rows=ids.map(id=>({id,title:data[id][0],type:data[id][2],file:data[id][7],source:data[id][3],status:status(id)}))
   const content=JSON.stringify({locked,images:locked?rows.filter(r=>r.status==='keep'):rows},null,2)
   const a=document.createElement('a')
   a.download=round?(locked?'StyleMate-63-定稿.json':'StyleMate-63-进度.json'):categories.length?(locked?'StyleMate-59-定稿.json':'StyleMate-59-进度.json'):batch?(locked?'StyleMate-56-定稿.json':'StyleMate-56-进度.json'):locked?'StyleMate-定稿.json':'StyleMate-审核进度.json'
   a.href=URL.createObjectURL(new Blob([content],{type:'application/json'}))
   a.click();setTimeout(()=>URL.revokeObjectURL(a.href),30000)
 }
 document.addEventListener('click',e=>{
   const mark=e.target.dataset.mark
   if(!mark||locked)return
   const id=e.target.parentElement.dataset.key
   marks[id]=mark
   save()
   q('main [data-key="'+id+'"]').closest('figure').remove()
   visible=visible.filter(key=>key!==id)
   if(!visible.length)render()
   else{
     q('footer span').textContent=visible.length+' 张'
     update()
   }
   if(dlg.open){
     if(!visible.length)dlg.close()
     else step(0)
   }
 })
 return {list,controls,update}
})()
