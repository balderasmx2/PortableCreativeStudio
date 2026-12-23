'use strict'
const $=id=>document.getElementById(id),video=document.createElement('video'),ctx=$('image').getContext('2d')
const worlds={ember:'Ember Ridge',tide:'Moon Tide'}
let id=location.hash.slice(1),mode='split',look='ember',data,task='',loaded=false,ready=false
function draw(){
 if(!ready)return
 const pos=Math.round(9.6*+$('wipe').value),other=mode==='both'
 const frame=Math.min(143,Math.floor(video.currentTime*24+.02))
 $('frame').textContent='F'+String(frame).padStart(3,'0')
 $('seek').value=frame
 function paint(source,x,w,name){
  if(!w)return
  ctx.drawImage(video,x,source*540,w,540,x,0,w,540)
  const width=ctx.measureText(name).width+24
  if(w<width+30)return
  const l=x?945-width:15
  ctx.fillStyle='#0c131cea';ctx.fillRect(l,14,width,32);ctx.fillStyle='#ffffff';ctx.fillText(name,l+12,35)
 }
 ctx.font='bold 14px monospace'
 if(mode==='single'){ctx.drawImage(video,0,look==='ember'?540:1080,960,540,0,0,960,540);return}
 paint(other?1:0,0,pos,other?'EMBER RIDGE':'GRAY STAGE')
 paint(other||look==='tide'?2:1,pos,960-pos,other?'MOON TIDE':worlds[look].toUpperCase())
 ctx.fillStyle='white';ctx.fillRect(pos-1,0,2,540);ctx.beginPath();ctx.arc(pos,270,19,0,Math.PI*2);ctx.fill()
 ctx.fillStyle='#121823';ctx.font='bold 19px system-ui';ctx.fillText('↔',pos-10,276)
}
let lastFrame=null,raf
function resetSpeed(){
 lastFrame=null;video.playbackRate=1;video.loop=true
}
function animate(){
 if(video.paused)return
 if(lastFrame!==null && video.currentTime>=(lastFrame+1)/24){
  seek(lastFrame);return
 }
 draw();raf=requestAnimationFrame(animate)
}
function seek(f){video.pause();resetSpeed();video.currentTime=(Math.min(143,Math.max(0,f))+.15)/24}
function select(n){
 look=n
 const s=data.looks[n]
 for(const k in worlds)$(k).setAttribute('aria-pressed',k===n)
 $('prompt').textContent=s.prompt
 $('export').href=id+'/'+n+'.mp4';$('export').download=data.shot+'-'+n+'.mp4'
 $('export').textContent='Download '+worlds[n]+' ↓'
 $('readout').textContent='Edge contrast '+s.mean.toFixed(1)+' / 255 · Lowest at F'+s.weakest_frame
 $('weak').onclick=()=>{setMode('single');seek(s.weakest_frame)}
 if(mode==='both')setMode('single')
 draw()
}
function setMode(k){
 mode=k
 for(const b of ['split','single','both'])$(b).setAttribute('aria-pressed',b===mode)
 $('wipe').hidden=k==='single'
 if(k==='both')$('wipe').value=50
 draw()
}
for(const k of ['split','single','both'])$(k).onclick=()=>setMode(k)
$('wipe').oninput=draw
$('seek').oninput=e=>seek(+e.target.value)
$('back').onclick=()=>seek(+$('seek').value-1)
$('next').onclick=()=>seek(+$('seek').value+1)
$('play').onclick=async()=>{if(video.paused)await video.play();else video.pause()}
video.onplaying=()=>{cancelAnimationFrame(raf);$('play').textContent='Pause';animate()}
video.onpause=()=>{cancelAnimationFrame(raf);$('play').textContent='Play';draw()}
video.onended=()=>{if(lastFrame!==null)seek(lastFrame)}
video.onseeked=draw
video.onerror=()=>{$('error').textContent='The preview needs WebM / VP9 playback. Download the MP4 below.'}
video.onloadeddata=()=>{ready=true;$('show').disabled=$('slow').disabled=false;seek(72)}
$('send').ondragstart=e=>e.dataTransfer.setData('text/plain',task)
$('send').onclick=()=>{$('tip').textContent='Drag this button into a new Perplexity Local chat and press Send.'}
function display(z){
 loaded=true;data=z.data;task=z.task
 $('load').hidden=true;$('desk').hidden=false
 $('case').textContent=id
 $('shot').textContent=data.shot+'   /   '+z.plan.camera.lens+' mm'
 $('proof').textContent='144 / 144 frames checked   ·   '+data.changed_opaque_pixels+' protected pixels changed'
 for(const k in worlds){$(k).querySelector('img').src=id+'/'+k+'.jpg';$(k).onclick=()=>select(k)}
 for(const [k,file] of Object.entries({report:'camera-report.md',plan:'blocking.json',plate:'plate.mp4',matte:'matte.mp4',evidence:'evidence.json'}))$(k).href=id+'/'+file
 select(look)
 video.loop=true;video.muted=true;video.playsInline=true;fetch(id+'/strip.webm').then(r=>r.blob()).then(blob=>{video.src=URL.createObjectURL(blob)}).catch(()=>video.onerror())
}
async function read(url,opts){
 const r=await fetch(url,opts);if(!r.ok)throw Error('Case unavailable. Open a new take.')
 const z=await r.json();if(z.error)throw Error(z.error);return z
}
async function poll(){
 try{
  if(!id){
   const p=await read('traveler.json')
   id=(await read('render',{method:'POST',body:JSON.stringify(p)})).id
   history.replaceState(null,'','#'+id)
  }
  if(!/^st-[0-9a-f]{10}$/.test(id))throw Error('Unknown shot.')
  const z=await read(id+'/status')
  if(z.phase==='Ready'){
   if(!loaded)display(z)
   if(z.choice){
    $('handoff').hidden=true;$('review').hidden=false
    $('choice').textContent='Suggested · '+worlds[z.choice.look]
    $('result').textContent=z.choice.reason
    const chosen=z.choice.look,stats=data.looks[chosen],f=stats.weakest_frame
    const start=Math.max(0,f-6),end=Math.min(143,f+6)
    for(const k of Object.keys(worlds)){
     const line=document.createElement('div'),value=document.createElement('b')
     line.className='row spread'
     value.textContent=data.looks[k].mean.toFixed(2)
     line.append(worlds[k],value)
     const track=document.createElement('div'),bar=document.createElement('div')
     track.className='track'
     bar.style.width=100*data.looks[k].mean/Math.max(.01,...Object.values(data.looks).map(a=>a.mean))+'%'
     if(k===chosen)bar.style.background='var(--gold)'
     track.append(bar);$('scores').append(line,track)
    }
    $('cue').textContent='Check the left outline at F'+f+', where contrast drops to '+stats.minimum.toFixed(2)+'. Can you still see the scarf against the hills?'
    $('show').textContent='Inspect '+worlds[chosen]+' · F'+f
    $('slow').textContent='▶  F'+start+'–'+end+' at ¼ speed'
    $('show').onclick=()=>{select(chosen);setMode('single');seek(f);$('image').scrollIntoView({block:'center'})}
    $('slow').onclick=async()=>{
     select(chosen);setMode('single');seek(start)
     lastFrame=end;video.loop=false;video.playbackRate=.25
     $('image').scrollIntoView({block:'center'})
     try{await video.play()}catch(e){if(e.name!=='AbortError')$('error').textContent='Playback unavailable. Step through the frames instead.'}
    }
    return
   }
  }else{
   $('phase').textContent=z.phase+' · '+z.frame+' / 144'
   $('progress').value=z.frame
  }
  setTimeout(poll,loaded?1700:550)
 }catch(e){$('load').hidden=true;$('error').textContent=e.message}
}
poll()
