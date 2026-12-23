'use strict'
const $=s=>document.getElementById(s), id=location.hash.slice(1), trial=location.search==='?relight',stage=trial?'relight':'night',path=id+'/'+stage+'/'
const v=document.createElement('video'), ctx=$('image').getContext('2d')
let linked=false,waiting=false,rate,end,mode='split',started=false,raf,timer
function schedule(ms){clearTimeout(timer);timer=setTimeout(poll,ms)}
$('back').href='takes.html#'+id
if(trial){
 document.title='Shadow protection · Creative Studio'
 $('headline').textContent='Protect the shadows'
 $('description').textContent='Compare Night with Protected at the same frame. Protected brings back the darkest tones from Locked while keeping the night grade in brighter areas.'
 $('back').href='night.html#'+id
 $('back').textContent='← First review'
 $('question').textContent='Compare three looks'
 $('instructions').textContent='Drag into Perplexity Local and press Send. The agent checks the shadow and edge frames before suggesting a look.'
}
function draw(){
 if(v.readyState<2)return
 const f=Math.min(end,Math.floor(v.currentTime*rate+.02))
 $('frame').textContent='F'+f+' / '+end
 $('seek').value=f
 const left=trial?540:0,right=trial?1080:540
 if(mode==='split'){
  const x=Math.round(9.6*$('wipe').value)
  if(x)ctx.drawImage(v,0,left,x,540,0,0,x,540)
  if(x<960)ctx.drawImage(v,x,right,960-x,540,x,0,960-x,540)
  ctx.fillStyle='white';ctx.fillRect(x-1,0,2,540)
 }else ctx.drawImage(v,0,{locked:0,night:540,protected:1080}[mode],960,540,0,0,960,540)

}
$('lift').onclick=()=>{
 const on=$('lift').getAttribute('aria-pressed')!=='true'
 $('lift').setAttribute('aria-pressed',on)
 $('lift').textContent=on?'Reset shadows':'Lift shadows'
 $('liftTip').hidden=!on
 $('image').style.filter=on?'brightness(2.5)':'none'
}
function seek(f){v.pause();v.currentTime=(Math.min(end,Math.max(0,f))+.15)/rate}
function tick(){draw();if(!v.paused)raf=requestAnimationFrame(tick)}
v.onplaying=()=>{cancelAnimationFrame(raf);$('play').textContent='Pause';tick()}
v.onpause=()=>{$('play').textContent='Play';draw()}
v.onseeked=draw
v.onerror=()=>fail(Error('Could not play VP9 review proxy.'))
$('play').onclick=()=>v.paused?v.play().catch(fail):v.pause()
$('slow').onclick=()=>{v.playbackRate=v.playbackRate===1?0.25:1;$('slow').setAttribute('aria-pressed',v.playbackRate!==1)}
$('prev').onclick=()=>seek(+$('seek').value-1)
$('next').onclick=()=>seek(+$('seek').value+1)
$('seek').oninput=e=>seek(+e.target.value)
$('wipe').oninput=draw
const modes=trial?['locked','night','protected','split']:['locked','split','night']
for(const k of modes)$(k).onclick=()=>{
 mode=k
 for(const b of modes)$(b).setAttribute('aria-pressed',k===b)
 $('mode').textContent=k==='split'?(trial?'NIGHT / PROTECTED':'LOCKED / NIGHT'):k.toUpperCase()
 $('wipe').hidden=k!=='split'
 draw()
}
function fail(e){
 $('error').textContent=e.message
 if(waiting){
  $('job').textContent='Review interrupted'
  $('meter').hidden=true
  $('outcome').textContent='Check the error above. No version was approved.'
 }
}
async function request(url,body){
 const res=await fetch(url,body?{method:'POST',body:JSON.stringify(body)}:{})
 if(!res.ok)throw Error('Shot unavailable. Return to the version comparison.')
 const z=await res.json()
 if(z.error)throw Error(z.error)
 return z
}
$('build').onclick=async()=>{
 $('build').disabled=true;$('error').textContent=''
 try{
  const a=linked?{}:await request('folder',{})
  if(a.cancelled)return
  $('phase').textContent='Checking original files…'
  await request(stage,{id,batch:a.batch,cache:$('cache').checked})
  $('build').dataset.running='true'
  $('build').hidden=true
  schedule(600)
 }catch(e){fail(e);linked=false;$('build').textContent='Choose original folder & render'}finally{$('build').disabled=false}
}
async function display(z){
 if(!trial&&z.baselineOnly)$('back').hidden=true
 const r=z.report,m=r.means,p=r.peak_dark_increase
 const [a,b]=r.fps.split('/')
 rate=a/(b||1);end=r.frames[1]
 $('spec').textContent='VERSION '+r.look.toUpperCase()+'   /   '+(end+1)+' FRAMES   /   '+rate.toFixed(3)+' FPS'
 $('levels').textContent='Average subject brightness went from '+m.locked.toFixed(1)+' to '+m.night.toFixed(1)+' out of 255. Near-black pixels went from '+m.locked_dark.toFixed(2)+'% to '+m.night_dark.toFixed(2)+'%.'
 $('risk').textContent='Check near-black coverage at F'+p.frame+' ('+p.locked_dark.toFixed(2)+'% → '+p.night_dark.toFixed(2)+'%). Check dark detail and the matte edge.'
 $('dark').textContent='Shadows F'+p.frame;$('dark').onclick=()=>seek(p.frame)
 $('edge').textContent='Edge F'+r.review_frame;$('edge').onclick=()=>seek(r.review_frame)
 $('proof').textContent=r.background_checked.toLocaleString('en-US')+' fully transparent matte samples · '+r.background_changed+' changed. '+r.scope
 $('download').href=path+'night.mp4';$('measure').href=path+'frames.json'
 if(trial){
  $('subjectTag').textContent='02   /   SUBJECT'
  $('agentTag').textContent='01   /   PERPLEXITY LOCAL'
  $('subjectTag').before($('agentTag'),$('handoff'),$('review'),document.createElement('hr'))
  $('instructions').textContent=z.live?'Waiting for the recommendation. Reload to resume if the chat stopped.':'Drag the mint button into Local chat and press Send.'
  $('protected').hidden=$('metrics').hidden=false
  for(const k of ['locked','night','protected']){
   const row=$('values').insertRow()
   for(const val of [k[0].toUpperCase()+k.slice(1),m[k].toFixed(2),m[k+'_dark'].toFixed(3)+'%'])row.insertCell().textContent=val
  }
  $('levels').textContent='Protected has fewer near-black pixels than Night in '+r.improved_frames+' of '+r.measured_frames+' measured frames. Subject only · before compression.'
  $('risk').textContent='F'+p.frame+' · Night '+p.night_dark.toFixed(2)+'% → Protected '+p.protected_dark.toFixed(2)+'% near black. Check texture with Lift shadows.'
  $('download').href=path+'protected.mp4'
  $('download').textContent='Download Protected MP4 ↓'
 }
 $('send').onclick=()=>{$('tip').textContent='Hold and drag this button to the chat input, then press Send.'}
 $('send').ondragstart=e=>e.dataTransfer.setData('text/plain',z.task+' Execute directly. Do not read the launcher or inspect files. Use only the supplied metrics. The edge frame is not necessarily a shadow peak. Do not assume a person is present.')
 $('seek').max=end
 v.loop=v.muted=v.playsInline=true
 v.onloadeddata=()=>{$('desk').hidden=false;$('load').hidden=true;$('split').click();seek((trial||z.review)?r.peak_dark_increase.frame:r.review_frame)}
 const res=await fetch(path+'pair.webm')
 if(!res.ok)throw Error('Review proxy unavailable.')
 v.src=URL.createObjectURL(await res.blob())
}
function plan(z){
 const r=z.baseline,p=r.peak_dark_increase
 if(!waiting){
  waiting=true
  $('desk').hidden=$('load').hidden=true
  $('plan').hidden=false
  $('slot').append($('handoff'))
  $('headline').textContent='Should we protect the shadows?'
  $('description').textContent=(z.sample?'This exercise starts with a generated Night grade. ':'The first review favored '+z.previous+'. ')+'Perplexity can request one separate render, check it against both versions and return a recommendation here.'
  $('spec').textContent='VERSION '+r.look.toUpperCase()+'   /   '+(r.frames[1]+1)+' FRAMES   /   '+id
  $('job').textContent='Shadow check · F'+p.frame
  $('evidence').textContent='Near-black coverage rose from '+p.locked_dark.toFixed(2)+'% to '+p.night_dark.toFixed(2)+'% on the subject. Check the outline at F'+r.review_frame+'.'
  $('question').textContent='Ask for a second pass'
  $('instructions').textContent='Drag once into Perplexity Local and press Send. The three sources are saved in this case.'
  $('send').ondragstart=e=>e.dataTransfer.setData('text/plain',z.task)
  $('send').onclick=()=>{$('tip').textContent='Drag this button to the chat input.'}
  const clip=$('baseline')
  let showNight=false
  $('swap').onclick=()=>{
   showNight=!showNight
   clip.style.transform=showNight?'translateY(-50%)':'none'
   $('prior').textContent=showNight?'NIGHT  /  FIRST PASS':'LOCKED  /  ORIGINAL SUBJECT'
   $('swap').textContent=showNight?'Show Locked':'Show Night'
  }
  $('swap').click()
  fetch(id+'/night/pair.webm').then(res=>res.blob()).then(blob=>{
   clip.src=URL.createObjectURL(blob)
   if(!$('plan').hidden)clip.play().catch(()=>{clip.controls=true})
  }).catch(fail)
 }
 if(z.skipped){
  $('handoff').hidden=true
  $('job').textContent='Previous review retained'
  $('outcome').textContent=z.skipped.reason
  return
 }
 schedule(1500)
}
async function poll(){
 try{
  if(!/^tk-[a-f0-9]{10}$/.test(id))throw Error('Invalid shot.')
  const z=await request(path+'status')
  if(z.phase==='New'){
   if(trial&&(z.cached||z.skipped)){plan(z);return}
   linked=!!z.linked
   $('cacheLabel').hidden=trial
   if(linked)$('build').textContent='Render from imported files'
   if($('build').hidden&&$('build').dataset.running){schedule(1000);return}
   $('phase').textContent=z.requested?'Perplexity requested a shadow trial. Confirm the original source folder.':'Use the same folder as your original import.'
   if(linked)$('phase').textContent='Original folder connected.'
   $('build').hidden=false
   if(trial&&!z.requested){
    $('load').append($('handoff'))
    $('question').textContent='Ask for a second pass'
    $('instructions').textContent='Drag into Local chat to assess whether shadow protection is warranted, or render directly above.'
    $('send').ondragstart=e=>e.dataTransfer.setData('text/plain',z.task)
    schedule(2000)
   }else if(trial)$('handoff').hidden=true
   return
  }
  if(waiting){
   $('handoff').hidden=true
   $('job').textContent=z.phase+' · '+z.frame+' / '+z.total
   $('meter').hidden=false
   $('meter').max=z.total
   $('meter').value=z.frame
   $('outcome').textContent='Studio is checking a separate copy. Keep this page open.'
   if(z.phase!=='Ready'){schedule(1000);return}
   $('baseline').pause()
   $('plan').hidden=true
   $('headline').textContent='Protect the shadows'
   $('description').textContent='Compare Night and Protected in the wipe. Switch to Locked to see the original subject.'
   $('review').before($('handoff'))
   $('question').textContent='Checking the new render'
   $('handoff').hidden=false
   $('send').hidden=true
   $('tip').textContent=''
   waiting=false
   z.live=true
  }
  if(trial&&$('handoff').parentNode===$('load')){
   $('review').before($('handoff'));$('handoff').hidden=false
   $('question').textContent='Compare three looks'
   $('instructions').textContent='Drag into Perplexity Local and press Send to compare all three looks.'
  }
  if(z.phase==='Ready'){
   if(!started){await display(z);started=true}
   if(z.review){
    $('trial').hidden=trial||!z.relightAvailable
    $('trial').href='night.html?relight#'+id
    $('review').hidden=false;$('handoff').hidden=true
    $('choice').textContent={night:'Preview Night',locked:'Preview Locked',hold:'Hold for review',protected:'Preview Protected'}[z.review.choice] || 'Review required'
    const r=z.report
    $('cue').textContent='Start at F'+r.peak_dark_increase.frame+' for shadow detail. Use Lift shadows to compare both sides. Check the outline at F'+r.review_frame+' in motion.'
    $('result').textContent=z.review.reason
    return
   }
  }else $('phase').textContent=z.phase+' · '+z.frame+' / '+z.total
  schedule(1600)
 }catch(e){fail(e)}
}
poll()
