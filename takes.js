'use strict'
const $=id=>document.getElementById(id),video=document.createElement('video'),ctx=$('image').getContext('2d')
let id=location.hash.slice(1),batch,mode='split',look='a',data,task,rate,last,raf,mask,ready=false
const forNight=location.search==='?day'
if(forNight&&!id){
 $('headline').textContent='Build a day-to-night shot.'
 $('subtitle').textContent='Choose a daytime plate, a matching night version and a subject matte in one folder. Compare the composite with Perplexity Local, then select Try night lighting after the review.'
}
const roles=['plate','a','b','matte']
function fail(e){$('error').textContent=e.message;$('load').hidden=true}
async function read(url,body){
 const res=await fetch(url,body?{method:'POST',body:JSON.stringify(body)}:{})
 if(!res.ok)throw Error('Case unavailable. Start a new import.')
 const z=await res.json()
 if(z.error)throw Error(z.error)
 return z
}
$('new').onclick=()=>{location.hash='';location.reload()}
$('folder').onclick=async()=>{
 $('folder').disabled=true;$('error').textContent=''
 try{
  const r=await read('folder',{})
  if(r.cancelled)return
  batch=r.batch
  for(const k of roles){
   $(k).replaceChildren(new Option(['plate','a'].includes(k)?'Choose a clip':'None',''))
   for(const [key,name] of Object.entries(r.files))$(k).add(new Option(name,key))
  }
  $('fields').hidden=$('build').hidden=false
 }catch(e){fail(e)}finally{$('folder').disabled=false}
}
$('build').onclick=async()=>{
 $('build').disabled=true;$('error').textContent=''
 try{
  if(forNight&&!$('matte').value)throw Error('Choose a subject matte for night lighting.')
  const r=await read('import',{batch,roles:Object.fromEntries(roles.map(k=>[k,$(k).value]))})
  id=r.id;history.replaceState(null,'','#'+id);$('form').hidden=true;poll()
 }catch(e){fail(e)}finally{$('build').disabled=false}
}
function draw(){
 if(!ready)return
 const f=Math.min(last,Math.floor(video.currentTime*rate+.02))
 $('frame').textContent='F'+f+' / '+last;$('seek').value=f
 const cut=+$('wipe').value*9.6
 const name=k=>mask&&$('lock').checked?'comp-'+k:k
 const left=mode==='both'?name('a'):mode==='before'?look:'plate'
 const right=mode==='both'?name('b'):mode==='mask'?'matte':name(look)
 function paint(k,x,w,label){
  if(w<=0)return
  ctx.drawImage(video,x,data.tracks.indexOf(k)*540,w,540,x,0,w,540)
  if(!label)return
  const text=k==='plate'?'ORIGINAL':k.startsWith('comp')?'PROTECTED '+k.at(-1).toUpperCase():'INCOMING '+k.toUpperCase()
  ctx.font='bold 14px monospace'
  const width=ctx.measureText(text).width+24
  if(w<width+30)return
  const l=x?945-width:15
  ctx.fillStyle='#0c131cea';ctx.fillRect(l,14,width,32);ctx.fillStyle='white';ctx.fillText(text,l+12,35)
 }
 if($('wipe').hidden){paint(right,0,960,false);return}
 paint(left,0,cut,true);paint(right,cut,960-cut,true)
 ctx.fillStyle='white';ctx.fillRect(cut-1,0,2,540);ctx.beginPath();ctx.arc(cut,270,18,0,Math.PI*2);ctx.fill()
 ctx.fillStyle='#121823';ctx.font='bold 19px system-ui';ctx.fillText('↔',cut-10,276)
}
function animate(){if(!video.paused){draw();raf=requestAnimationFrame(animate)}}
function seek(f){video.pause();video.currentTime=(Math.min(last,Math.max(0,f))+.15)/rate}
function setMode(k){
 mode=k
 for(const b of ['split','single','both','mask','before'])$(b).setAttribute('aria-pressed',b===k)
 $('wipe').hidden=['single','mask'].includes(k)
 if(k==='before')$('lock').checked=true
 select(look)
}
function select(k){
 look=k
 const s=data.looks[k],label=k.toUpperCase()
 $('va').setAttribute('aria-pressed',k==='a');$('vb').setAttribute('aria-pressed',k==='b')
 $('look').textContent='Version '+label
 $('note').textContent=mode==='mask'?'SUBJECT MATTE':mask&&$('lock').checked?'ORIGINAL SUBJECT':'INCOMING VERSION'
 $('score').textContent=(mask?'Composite edge contrast · ':'Average luma change · ')+s.mean
 $('alert').textContent=mask?'Inspect the weakest measured edge in the composite.':'Inspect the largest brightness difference. A new grade or setting can explain it.'
 $('weak').textContent='Inspect F'+s.review_frame
 $('weak').onclick=()=>{if(mask)$('lock').checked=true;setMode(mask?'before':'split');seek(s.review_frame)}
 $('export').hidden=!mask
 if(mask){
  $('export').href=id+'/'+k+'.mp4';$('export').download=id+'-'+label+'.mp4'
  $('export').textContent='Download composite '+label+' ↓'
 }
 draw()
}
for(const k of ['split','single','both','mask','before'])$(k).onclick=()=>setMode(k)
$('va').onclick=()=>{select('a');if(['both','mask'].includes(mode))setMode('single')}
$('vb').onclick=()=>{select('b');if(['both','mask'].includes(mode))setMode('single')}
$('lock').onchange=()=>setMode(['before','mask'].includes(mode)?'single':mode)
$('wipe').oninput=draw
$('seek').oninput=e=>seek(+e.target.value)
$('back').onclick=()=>seek(+$('seek').value-1)
$('next').onclick=()=>seek(+$('seek').value+1)
$('play').onclick=()=>video.paused?video.play():video.pause()
video.onplaying=()=>{cancelAnimationFrame(raf);$('play').textContent='Pause';animate()}
video.onpause=()=>{cancelAnimationFrame(raf);$('play').textContent='Play';draw()}
video.onseeked=draw
video.onerror=()=>fail(Error('Preview unavailable. Check VP9 playback support.'))
video.onloadeddata=()=>{ready=true;for(const k of ['show','other','slow'])$(k).disabled=false;seek(Math.floor(last/2))}
$('send').ondragstart=e=>e.dataTransfer.setData('text/plain',task)
$('send').onclick=()=>{$('tip').textContent='Drag this button into a new Local chat and press Send.'}
function display(z){
 data=z.data;task=z.task;mask=!!data.lock;last=data.frames[1]
 const [a,b]=data.fps.split('/');rate=+a/(+b||1)
 const v=data.sources.plate
 $('load').hidden=$('form').hidden=true;$('desk').hidden=false
 document.title=v.name+' · Creative Studio'
 $('spec').textContent=v.name+'   /   LOCAL TAKE   /   '+v.width+' × '+v.height+'   /   '+(last+1)+' frames · '+rate.toFixed(3)+' fps'
 $('headline').textContent=mask?'Same subject. New setting.':'Compare the performance.'
 $('subtitle').textContent=mask?'White in the matte keeps the original. Black reveals the incoming version. Check the blend before finishing.':'Frame numbers are paired directly. Check timing, framing and performance by eye.'
 $('seek').max=last;$('case').textContent=id
 $('mask').hidden=$('protect').hidden=!mask
 $('vb').hidden=$('both').hidden=!data.looks.b
 $('proof').textContent=mask?data.lock.checked_per_look.toLocaleString('en-US')+' opaque pixel samples per look · '+data.lock.changed+' changed before encoding':'Matched frame count and rate · alignment unverified'
 if(mask&&data.lock.border_frames.length){
  const f=data.lock.border_frames[0];$('edge').hidden=false;$('edge').textContent='Border F'+f
  $('edge').onclick=()=>{setMode('mask');seek(f)}
 }
 for(const [role,src] of Object.entries(data.sources)){
  const p=document.createElement('p'),b=document.createElement('b')
  b.textContent=role.toUpperCase()+' · ';p.append(b,src.name+' · '+src.width+' × '+src.height);$('sources').append(p)
 }
 $('evidence').href=id+'/evidence.json'
 setMode('split');video.loop=video.muted=video.playsInline=true
 fetch(id+'/takes.webm').then(r=>r.blob()).then(blob=>{video.src=URL.createObjectURL(blob)}).catch(fail)
}
function recommendation(choice){
 $('night').hidden=!mask
 $('night').href='night.html#'+id
 const key=choice.look,other=key==='a'?'b':'a',scores=data.looks
 $('handoff').hidden=true
 $('review').hidden=false
 $('choice').textContent=scores[other]?'Suggested version '+key.toUpperCase():'Review version '+key.toUpperCase()
 $('result').textContent=choice.reason
 $('summary').textContent=mask?'Check the outline, lighting and reflections.':'Check the timing and framing against the original.'
 if(mask&&scores[other]){
  const gap=Math.abs(scores.a.mean-scores.b.mean).toFixed(3)
  $('summary').textContent='Average edge contrast differs by '+gap+'. Check lighting and reflections by eye.'
  for(const [k,s] of Object.entries(scores)){
   const label=document.createElement('div'),track=document.createElement('div'),bar=document.createElement('div')
   label.textContent=k.toUpperCase()+'   ·   '+s.mean.toFixed(3)+' average   /   '+s.value.toFixed(3)+' minimum'
   label.className='row';track.className='track'
   bar.style.width=(100*s.mean/Math.max(scores.a.mean,scores.b.mean,0.001))+'%'
   if(k===key)bar.style.background='var(--gold)'
   track.append(bar);$('scores').append(label,track)
  }
 }
 for(const [button,k] of [[$('show'),key],[$('other'),other]]){
  if(!scores[k])continue
  const f=scores[k].review_frame
  button.hidden=false;button.disabled=!ready
  button.textContent=(scores[other]?'Compare A / B':'Compare with original')+' · F'+f+' ('+k.toUpperCase()+')'
  button.onclick=()=>{select(k);$('lock').checked=true;setMode(scores[other]?'both':'split');seek(f)}
 }
 $('slow').disabled=!ready
 $('slow').onclick=()=>{
  const slow=video.playbackRate===1
  video.playbackRate=slow ? 0.25 : 1
  $('slow').setAttribute('aria-pressed',slow)
  $('slow').textContent=slow?'Return to normal speed':'Play at ¼ speed'
  if(slow){if(video.paused)seek(+$('seek').value-6);video.play().catch(fail)}
 }
}
async function poll(){
 if(!id){$('form').hidden=false;return}
 try{
  if(!/^tk-[a-f0-9]{10}$/.test(id))throw Error('Invalid case ID')
  const z=await read(id+'/status')
  if(z.phase==='Ready'){
   if(!data)display(z)
   if(z.choice){
    recommendation(z.choice)
    return
   }
  }else{
   $('load').hidden=false;$('phase').textContent=z.phase+' · '+z.frame+' / '+z.total
   $('progress').max=z.total;$('progress').value=z.frame
  }
  setTimeout(poll,data?1800:800)
 }catch(e){fail(e);if(batch)$('form').hidden=false}
}
poll()
