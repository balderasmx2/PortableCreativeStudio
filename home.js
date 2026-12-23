'use strict'
const $=id=>document.getElementById(id)
let active=false
async function refresh(){
 if(active)return
 try{
  const selected=$('source').value,items=await (await fetch('catalog')).json()
  $('source').replaceChildren(new Option('Choose a video from this computer…','pick'))
  const last=items.find(i=>i.lighting)
  $('last').hidden=!last
  if(last){$('last').href='night.html?relight#'+last.lighting;$('last').textContent='Reopen lighting review · '+last.lighting+' →'}
  for(const i of items)$('source').add(new Option(i.label,i.id))
  if(items.some(i=>i.id===selected))$('source').value=selected
  $('hint').textContent=items.length?items.length+' local exports available. Select one above, then open a tool. Demo buttons use sample footage.':'After exporting a version, return here to use it in another tool.'
 }catch(e){$('notice').textContent='Could not refresh exports. Check that Studio is running.'}
}
async function launch(tool,source){
 if(active)return
 active=true
 const child=window.open('about:blank','_blank')
 const msg=source==='pick'?'Select a local video in the file picker.':'Preparing a local review…'
 if(child){
  child.opener=null
  child.document.title='Preparing Creative Studio'
  child.document.body.style='background:#101823;color:#7ee7cf;font:20px system-ui;padding:10vw'
  child.document.body.textContent=msg+' Keep this tab open.'
 }
 $('notice').textContent=msg
 document.querySelectorAll('button').forEach(b=>b.disabled=true)
 try{
  const res=await fetch('open-tool',{method:'POST',body:JSON.stringify({tool,source})})
  const z=await res.json()
  if(z.error)throw Error(z.error)
  if(z.cancelled){if(child)child.close();$('notice').textContent='Selection cancelled.';return}
  if(child&&!child.closed)child.location.replace(z.url)
  $('notice').replaceChildren()
  const a=document.createElement('a');a.href=z.url;a.target='_blank';a.rel='noreferrer';a.textContent='Open prepared review ↗'
  $('notice').append(a)
 }catch(e){
  if(child)child.close()
  $('notice').textContent=e.message
 }finally{active=false;document.querySelectorAll('button').forEach(b=>b.disabled=false)}
}
for(const group of document.querySelectorAll('[data-tool]')){
 group.firstElementChild.onclick=()=>launch(group.dataset.tool,$('source').value)
 group.lastElementChild.onclick=()=>launch(group.dataset.tool,'demo')
}
$('exercise').onclick=async()=>{
 if(active)return
 active=true
 document.querySelectorAll('button').forEach(b=>b.disabled=true)
 $('notice').textContent='Generating a 48-frame sample, subject matte and Night render…'
 try{
  const z=await (await fetch('lighting-demo',{method:'POST',body:'{}'})).json()
  if(!z.id)throw Error(z.error||'Sample unavailable.')
  location.href='night.html?relight#'+z.id
 }catch(e){$('notice').textContent=e.message}
 finally{active=false;document.querySelectorAll('button').forEach(b=>b.disabled=false)}
}
$('refresh').onclick=refresh
window.addEventListener('focus',refresh)
refresh()
