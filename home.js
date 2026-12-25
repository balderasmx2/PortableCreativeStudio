'use strict'
const $=id=>document.getElementById(id)
const tools=[
 ['performance','Scene','Performance Transfer','Correct small shifts against the original. Check eyes, lips and hands under the loupe.','Plate + AI take · optional matte','Local Performance Warp','performance.html?warp'],
 ['smooth','Motion','Motion Repair','Spot repeated frames that cause a hitch. Check for intentional holds before rebuilding motion.','Short clip','Inspect cadence','motion'],
 ['lens','Optics','Lens Lab','Soften harsh edges and add fine grain. Compare the finish before adding handheld motion.','SDR clip','Open Lens Lab','lens'],
 ['handheld','Motion','Handheld','Add subtle drift or documentary shake with a repeatable camera path.','Short clip','Shape movement','motion'],
 ['steady','Motion','Stabilizer','Smooth unwanted camera bumps and check the crop at the edges.','Short clip','Stabilize','motion'],
 ['transfer','Motion','Camera Motion Transfer','Apply movement from a reference shot to another clip.','Clip + motion reference','Match movement','motion'],
 ['matte','Scene','Matte Composite','Keep the original performance and check matte edges against a new background.','Plate + version + matte','Import layers','takes.html'],
 ['day','Lighting','Day to Night','Tint and darken the subject to match a night background.','Plate + night version + matte','Import shots','takes.html?day'],
 ['relight','Lighting','Smart Relight','Recover texture in deep shadows and compare three lighting treatments.','Night pass','Review night pass','night.html?relight'],
 ['stage','Scene','3D Blocking','Design cameras and cut a six-second storyboard with Perplexity on one 3D set.','Set dimensions or plan','Open stage','index.html'],
 ['world','Scene','World Remix','Ask Perplexity which of two worlds keeps the traveler easier to see.','Built-in traveler','Open Passage','passage.html'],
 ['film','Optics','Film Look','Shape grain and vignette in Lens Lab. Compare texture before exporting.','SDR clip','Adjust texture','lens'],
 ['stop','Timing','Stop Motion','Hold poses on twos or threes while keeping selected gestures at full speed.','Progressive CFR clip','Set timing','stop']
]
$('poster').innerHTML=artwork('hero',20)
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
 if(key==='performance'){link(actions,'With matte','performance.html?lock')}else if(!['stage','world'].includes(key))button(actions,'Try demo',()=>launch(key,target,'demo')).setAttribute('aria-label','Try '+name+' demo')
 else card.querySelector('.input').append(key==='stage'?' · Sample loaded':' · Demo')
 $('grid').append(card)
}
const workflow=new Set(['performance','smooth','lens','handheld','stage','world','matte','day','relight','transfer'])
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

const dialog=$('dialog'),recent=$('recent')
$('close').onclick=()=>dialog.close()
const cases=fetch('recent').then(r=>r.json()).catch(()=>[])
$('historyBtn').onclick=async()=>{
 $('dialogTitle').textContent='Recent transfers';recent.replaceChildren()
 const list=await cases
 if(!list.length)recent.textContent='No completed transfers yet. Run the guided demo to start.'
 for(const item of list){
  const a=link(recent,item.name,'performance.html#'+item.id)
  a.append(document.createElement('span'))
  a.lastChild.textContent=item.kind+' · '+(item.reviewed?'Reviewed':'Open')
  a.title=item.id
  a.prepend(document.createTextNode(item.id.slice(-4)+' · '))
 }
 dialog.showModal()
}
$('tour').onclick=async()=>{
 const list=await cases,example=list.find(x=>x.kind==='Local Warp')||list[0]
 $('dialogTitle').textContent='Try a performance review'
 recent.replaceChildren()
 const body=document.createElement('p')
 body.textContent=example?'Explore '+example.name+' using an existing local render. Try a wipe, jump to a flagged frame, then check the Perplexity panel.':'Build a 48-frame example locally. Compare the original, AI take and two matte treatments, then open the Perplexity panel.'
 recent.append(body)
 if(example)link(recent,'Walk through this case →','performance.html?guide#'+example.id)
 link(recent,'Run the built-in matte example','performance.html?demo')
 dialog.showModal()
}
function poster(key,src){
 const node=document.querySelector('[data-tool="'+key+'"] .art')
 const pic=new Image()
 pic.onload=()=>node.insertBefore(pic,node.querySelector('span'))
 pic.src=src
}
for(const key of ['stage','world','matte','day','relight','lens','stop'])poster(key,'poster/'+key)
poster('smooth','poster/motion')
cases.then(items=>{
 if(!items.length)return
 const pic=new Image(),c=$('scene').querySelector('canvas'),slider=$('scene').querySelector('input')
 pic.onload=()=>{
  const ctx=c.getContext('2d')
  c.hidden=$('scrub').hidden=false
  slider.oninput=()=>{
   const width=c.clientWidth,height=c.clientHeight
   if(!width||!height)return
   const cover=Math.max(width/800,height/450)
   const offset=(800*cover-width)/2
   const split=(width*slider.value/100+offset)/cover
   ctx.drawImage(pic,800,0,800,450,0,0,800,450)
   if(split)ctx.drawImage(pic,0,0,split,450,0,0,split,450)
   $('split').style.left=slider.value+'%'
  }
  new ResizeObserver(slider.oninput).observe(c)
  slider.oninput()
  $('caption').textContent=items[0].name+'  /  Drag to compare'
  const thumb=document.createElement('canvas');thumb.width=800;thumb.height=450
  thumb.getContext('2d').drawImage(pic,800,0,800,450,0,0,800,450)
  poster('performance',thumb.toDataURL())
 }
 pic.src='poster/latest'
})
