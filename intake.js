'use strict'
const roles=['plate','a','matte'],clips={},loading=new Set(),workflow=$('workflow')
let lastMode='warp'
function enabled(){return workflow.value==='lock'?roles:roles.slice(0,2)}
function ready(){
 const keys=enabled(),all=keys.every(k=>clips[k])
 const repeated=all&&new Set(keys.map(k=>clips[k].token)).size!==keys.length
 $('render').disabled=!all||loading.size>0||repeated
 $('swap').disabled=loading.size>0||!clips.a&&!clips.plate
 $('ready').textContent=loading.size?'Reading local media…':repeated?'Choose different clips':all?'Ready · '+keys.length+' inputs':keys.filter(k=>clips[k]).length+' / '+keys.length+' clips selected'
}
function paint(k){
 const block=$(k),file=clips[k],drop=block.querySelector('.drop')
 const title=document.createElement('b'),hint=document.createElement('span')
 if(file){
  const img=new Image();img.src='data:image/jpeg;base64,'+file.poster;img.alt=''
  title.textContent=file.name
  hint.textContent=file.width+' × '+file.height+' · '+(file.fps?+file.fps.toFixed(3)+' fps':'FPS unknown')+' · '+file.codec.toUpperCase()+(file.seconds?' · '+file.seconds.toFixed(1)+'s':'')
  drop.replaceChildren(img,title,hint)
 }else{
  const icon=document.createElement('span');icon.className='ghost';icon.textContent='＋'
  title.textContent='Drop video or browse'
  hint.textContent={plate:'The performance you filmed',a:'The generated version to match',matte:'White keeps the original subject'}[k]
  drop.replaceChildren(icon,title,hint)
 }
 block.querySelector('.bare').hidden=!file
 block.querySelector('select').value=file?.folderId||''
 ready()
}
async function loadClip(k,data,file){
 if(loading.has(k))return
 loading.add(k);ready();$('error').textContent=''
 const drop=$(k).querySelector('.drop');drop.disabled=true;drop.textContent=file?'Copying locally…':'Reading clip…'
 try{
  let z
  if(file){
   const res=await fetch('clip',{method:'POST',headers:{'X-Local-Name':encodeURIComponent(file.name),'Content-Type':'application/octet-stream'},body:file})
   z=await res.json();if(z.error)throw Error(z.error)
  }else z=await request('clip',data)
  if(!z.cancelled)clips[k]={...z,folderId:data?.token}
 }catch(e){$('error').textContent='Could not load clip. '+e.message}
 finally{loading.delete(k);drop.disabled=false;paint(k)}
}
for(const [i,k] of roles.entries()){
 const block=document.createElement('div');block.className='slot';block.id=k
 const name=['Original plate','AI version','Subject matte'][i]
 block.innerHTML='<h3><span class="num">0'+(i+1)+'</span>'+name+'</h3><button class="drop" type="button" aria-label="Choose '+name+'"></button><select aria-label="'+name+' from folder" hidden></select><button class="bare" type="button">Remove</button>'
 $('slots').append(block)
 block.querySelector('.drop').onclick=()=>loadClip(k,{})
 block.querySelector('.bare').onclick=()=>{delete clips[k];paint(k)}
 block.querySelector('select').onchange=e=>{if(e.target.value)loadClip(k,{batch,token:e.target.value});else{delete clips[k];paint(k)}}
 block.ondragover=e=>{e.preventDefault();block.classList.add('over')}
 block.ondragleave=()=>block.classList.remove('over')
 block.ondrop=e=>{
  e.preventDefault();block.classList.remove('over')
  const files=[...e.dataTransfer.files]
  if(files.length!==1){$('error').textContent='Drop one video per slot.';return}
  loadClip(k,null,files[0])
 }
 paint(k)
}
$('pick').onclick=async()=>{
 try{
  const z=await request('folder',{});if(z.cancelled)return
  batch=z.batch
  for(const k of roles){
   const el=$(k).querySelector('select');el.hidden=false
   el.replaceChildren(new Option('Select from folder',''))
   for(const [token,name] of Object.entries(z.files))el.add(new Option(name,token))
  }
 }catch(e){fail(e)}
}
$('swap').onclick=()=>{[clips.plate,clips.a]=[clips.a,clips.plate];paint('plate');paint('a')}
workflow.onchange=()=>{
 const lock=workflow.value==='lock'
 if(!lock)lastMode=workflow.value
 $('matte').hidden=!lock
 $('toggle').textContent=lock?'Use two clips instead':'＋ Use a matte'
 $('render').textContent=lock?'Build both looks →':'Analyze & align →'
 $('outputHint').textContent=lock?'Lossless MOV + protected MP4':'Aligned + auto-cropped ProRes HQ · Picture only'
 $('hint').textContent={warp:'Match the shot and refine small shifts around faces and gestures. Run Adaptive first for a direct A/B comparison.',conform:'Match the edit and camera motion without local landmark analysis.',adaptive:'Prioritize facial features and gestures when aligning each shot. Requires local MediaPipe.',lock:'Restore opaque subject pixels on an already matched take. All three clips need the same length and rate.'}[workflow.value]
 ready()
}
$('toggle').onclick=()=>{workflow.value=workflow.value==='lock'?lastMode:'lock';workflow.onchange()}
workflow.value=({'?adaptive':'adaptive','?conform':'conform','?lock':'lock'})[location.search]||'warp'
workflow.onchange()
$('inputs').onsubmit=e=>{e.preventDefault();if(!$('render').disabled)start({batch:'individual',mode:workflow.value,roles:Object.fromEntries(enabled().map(k=>[k,clips[k].token]))})}
