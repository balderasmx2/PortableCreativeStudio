'use strict'
const $=id=>document.getElementById(id)
const tools=[
 ['performance','Scene','Performance Transfer','Align an AI take to the original performance. Refine local drift without a matte or lock a subject with one.','Plate + AI take · optional matte','Local Performance Warp','performance.html?warp'],
 ['stage','Scene','3D Blocking','Design cameras and cut a six-second storyboard with Perplexity on one 3D set.','Set dimensions or plan','Open stage','index.html'],
 ['world','Scene','World Remix','Ask Perplexity which of two worlds keeps the traveler easier to see.','Built-in traveler','Open Passage','passage.html'],
 ['matte','Scene','Matte Composite','Keep the original performance and check matte edges against a new background.','Plate + version + matte','Import layers','takes.html'],
 ['day','Lighting','Day to Night','Tint and darken the subject to match a night background.','Plate + night version + matte','Import shots','takes.html?day'],
 ['relight','Lighting','Smart Relight','Recover texture in deep shadows and compare three lighting treatments.','Night pass','Review night pass','night.html?relight'],
 ['transfer','Motion','Camera Motion Transfer','Apply movement from a reference shot to another clip.','Clip + motion reference','Match movement','motion'],
 ['smooth','Motion','Motion Repair','Find repeated frames and rebuild stutters with optical flow.','Short clip','Inspect cadence','motion'],
 ['steady','Motion','Stabilizer','Smooth unwanted camera bumps and check the crop at the edges.','Short clip','Stabilize','motion'],
 ['handheld','Motion','Handheld','Add subtle drift or documentary shake with a repeatable camera path.','Short clip','Shape movement','motion'],
 ['lens','Optics','Lens Lab','Set focus and aperture, soften edges and compare optical treatments.','SDR clip','Open Lens Lab','lens'],
 ['film','Optics','Film Look','Shape grain and vignette in Lens Lab. Compare texture before exporting.','SDR clip','Adjust texture','lens'],
 ['stop','Timing','Stop Motion','Hold poses on twos or threes while keeping selected gestures at full speed.','Progressive CFR clip','Set timing','stop']
]
$('scene').innerHTML=artwork('hero',20)
let active=false
const modules=['lens','motion','stop']
function button(parent,label,action){
 const b=document.createElement('button')
 b.textContent=label;b.onclick=action;parent.append(b);return b
}
function link(parent,label,url){
 const a=document.createElement('a');a.href=url;a.textContent=label;parent.append(a);return a
}
for(const [i,[key,group,name,desc,need,label,target]] of tools.entries()){
 const card=document.createElement('article')
 card.dataset.tool=key;card.dataset.group=group
 card.innerHTML='<div class="art">'+artwork(key,i)+'<span>'+group+'</span></div><div class="copy"><h3>'+name+'</h3><p>'+desc+'</p><div class="input"><b>Input &nbsp;</b>'+need+'</div><div class="actions"></div></div>'
 const actions=card.querySelector('.actions')
 if(modules.includes(target))button(actions,label+' ↗',()=>launch(key,target,$('source').value))
 else if(key==='relight'){
  const select=document.createElement('select');select.id='nightCase';select.setAttribute('aria-label','Night pass to review')
  actions.before(select);select.style.cssText='width:100%;margin-bottom:10px'
  link(actions,'Start from plate →','takes.html?day').id='relightLink'
  select.onchange=()=>{
   $('relightLink').href=select.value?target+'#'+select.value:'takes.html?day'
   $('relightLink').textContent=select.value?label+' →':'Start from plate →'
  }
 }else link(actions,label+' →',target)
 if(key==='performance'){link(actions,'Performance lock','performance.html');link(actions,'Adaptive conform','performance.html?adaptive');link(actions,'Auto conform','performance.html?conform');link(actions,'Try demo','performance.html?demo')}else if(!['stage','world'].includes(key))button(actions,'Try demo',()=>launch(key,target,'demo')).setAttribute('aria-label','Try '+name+' demo')
 else card.querySelector('.input').append(key==='stage'?' · Sample loaded':' · Demo')
 $('grid').append(card)
}
const workflow=new Set(['performance','stage','world','matte','day','relight','transfer'])
for(const group of ['All','AI workflow',...new Set(tools.map(t=>t[1]))]){
 const b=button($('filters'),group,()=>{
  for(const node of $('filters').children)node.setAttribute('aria-pressed',node===b)
  let count=0
  for(const card of $('grid').children){
   const visible=group==='AI workflow'?workflow.has(card.dataset.tool):group==='All'||card.dataset.group===group
   card.hidden=!visible
   if(visible)count++
  }
  $('count').textContent=count+' of '+tools.length
 })
}
$('filters').firstChild.click()
function notice(message){
 $('notice').textContent=message
 if(message&&$('notice').getBoundingClientRect().bottom<0)$('notice').scrollIntoView({block:'center'})
}
async function refresh(){
 if(active)return
 try{
  const selected=$('source').value,night=$('nightCase').value,items=await (await fetch('catalog')).json()
  $('source').replaceChildren(new Option('Choose a local clip when opening a tool','pick'))
  $('nightCase').replaceChildren()
  const last=items.find(i=>i.lighting)
  $('last').hidden=!last
  if(last){$('last').href='night.html?relight#'+last.lighting;$('last').textContent='Reopen lighting review →'}
  for(const i of items){
   $('source').add(new Option(i.label,i.id))
   if(i.night)$('nightCase').add(new Option(i.label,i.night))
  }
  const sel=$('nightCase')
  sel.hidden=!sel.options.length
  if([...sel.options].some(o=>o.value===night))sel.value=night
  sel.onchange()
  if(items.some(i=>i.id===selected))$('source').value=selected
 }catch(e){notice('Could not refresh local exports. Check the Studio service.')}
}
async function launch(mode,tool,source){
 if(active)return
 active=true
 const module=modules.includes(tool)
 const child=module?window.open('about:blank','_blank'):null
 const message=source==='pick'?'Choose a video in the file picker.':module?'Preparing your clip…':'Building a 48-frame example on this computer…'
 if(child){
  child.opener=null;child.document.title='Creative Studio'
  child.document.body.style='background:#10151b;color:#91f1d2;font:18px system-ui;padding:10vw'
  child.document.body.textContent=message+' Keep this tab open.'
 }
 notice(message)
 document.querySelectorAll('button').forEach(b=>b.disabled=true)
 try{
  const z=await (await fetch(module?'open-tool':'lighting-demo',{method:'POST',body:JSON.stringify(module?{tool,source,mode}:{demo:mode})})).json()
  if(z.cancelled){child?.close();notice('Selection cancelled.');return}
  if(z.error)throw Error(z.error)
  if(!module){
   if(!z.id)throw Error('Sample unavailable.')
   location.href=({day:'night.html',matte:'takes.html',relight:'night.html?relight'})[mode]+'#'+z.id
   return
  }
  if(!z.url)throw Error('Desk unavailable.')
  const url=z.url+'#'+mode
  if(child&&!child.closed)child.location.replace(url)
  notice('Your clip is ready. ');link($('notice'),'Open prepared review ↗',url).target='_blank'
 }catch(e){child?.close();notice(e.message)}
 finally{active=false;document.querySelectorAll('button').forEach(b=>b.disabled=false)}
}
$('exercise').onclick=()=>launch('relight','night.html','demo')
$('refresh').onclick=refresh
window.addEventListener('focus',refresh)
window.addEventListener('pageshow',refresh)

fetch('performance-latest').then(r=>r.json()).then(({id})=>{
 if(!id)return
 $('quick').href='performance.html#'+id
 $('quick').textContent='▶ Last transfer'
 const v=document.createElement('video')
 v.muted=true;v.src=id+'/review.webm'
 v.onloadedmetadata=()=>{v.currentTime=Number.isFinite(v.duration)?v.duration*.48:0}
 v.onseeked=()=>{
  const c=document.createElement('canvas');c.width=960;c.height=540
  const ctx=c.getContext('2d')
  const w=v.videoWidth/2,h=v.videoHeight/2;ctx.drawImage(v,0,0,w/2,h,0,0,480,540)
  ctx.drawImage(v,w*1.5,h,w/2,h,480,0,480,540)
  ctx.fillStyle='#91f1d2';ctx.fillRect(479,0,2,540)
  $('scene').replaceChildren(c)
 }
}).catch(()=>{})
