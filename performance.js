'use strict'
const $=id=>document.getElementById(id),video=document.createElement('video'),ctx=$('monitor').getContext('2d')
let shots=[],cf=false,batch,id,rate,count,mode=0,loaded=false
const labels=['Original','AI version','RGB lock','Protected']
const fail=e=>{$('error').textContent=e.message;$('working').hidden=true}
async function request(url,data){
 const res=await fetch(url,data?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)}:{})
 if(!res.ok)throw Error('Case unavailable. Start a new transfer.')
 const z=await res.json()
 if(z.error)throw Error(z.error)
 return z
}
function setWorkflow(){
 const two=$('workflow').value!=='lock'
 $('matte').required=!two;$('maskLabel').hidden=two
 $('hint').textContent=$('workflow').value==='warp'?'Start with Adaptive conform. Correct small local shifts near facial features, gestures and matching detail. Use the same two clips as a previous Adaptive case for a paired comparison.':$('workflow').value==='adaptive'?'Test several transforms per shot. Prioritize eyes, lips, hands and body with local MediaPipe. Export two ProRes HQ versions.':two?'Match timing and framing across cuts. Export aligned and auto-cropped ProRes HQ versions.':'Use equal frame counts, size and fps. Export a lossless RGB lock and a separate relight.'
}
$('workflow').onchange=setWorkflow
$('workflow').value=location.search==='?warp'?'warp':location.search==='?adaptive'?'adaptive':location.search==='?conform'?'conform':'lock'
setWorkflow()
if($('workflow').value==='warp')$('intro').textContent='Refine small performance shifts after global alignment. Two videos, no matte.'
$('pick').onclick=async()=>{
 try{
 const z=await request('folder',{})
 if(z.cancelled)return
 batch=z.batch
 for(const [key,re] of [['plate',/plate|cars day/i],['a',/NIGHT_v2|^ai[._ ]/i],['matte',/matte|masssk/i]]){
  const el=$(key);el.replaceChildren(new Option('Choose clip',''))
  for(const [token,name] of Object.entries(z.files))el.add(new Option(name,token))
  const hits=Object.keys(z.files).filter(k=>re.test(z.files[k]))
  if(hits.length===1)el.value=hits[0]
 }
 $('inputs').hidden=false
 }catch(e){fail(e)}
}
async function start(data){
 $('error').textContent='';$('setup').hidden=true;$('working').hidden=false
 try{
 id=(await request('performance',data)).id
 history.replaceState(null,'',location.pathname+'#'+id)
 poll()
 }catch(e){fail(e);$('setup').hidden=false}
}
$('sample').onclick=()=>start({demo:true})
$('inputs').onsubmit=e=>{e.preventDefault();start({batch,mode:$('workflow').value,roles:{plate:$('plate').value,a:$('a').value,matte:$('matte').value}})}
function draw(){
 if(video.readyState<2)return
 const n=Math.min(count-1,Math.floor(video.currentTime*rate+.001))
 if(cf)$('shot').selectedIndex=shots.findIndex(s=>n>=s.start&&n<s.end)
 $('frame').value=n;$('counter').textContent='F'+String(n).padStart(3,'0')
 function tag(label,x,y){
  ctx.fillStyle='#071017dd';ctx.fillRect(x,y,285,58)
  ctx.fillStyle='#adffe6';ctx.font='bold 28px system-ui';ctx.fillText(label,x+16,y+39)
 }
 if(!mode){
  ctx.drawImage(video,0,0,1920,1080)
  labels.forEach((label,i)=>tag(label,18+960*(i%2),18+540*Math.floor(i/2)))
 }else if(mode===5){
  const edge=1920*Number($('wipe').value)/100
  ctx.drawImage(video,0,video.videoHeight/2,video.videoWidth/2,video.videoHeight/2,0,0,1920,1080)
  ctx.save();ctx.beginPath();ctx.rect(0,0,edge,1080);ctx.clip()
  ctx.drawImage(video,0,0,video.videoWidth/2,video.videoHeight/2,0,0,1920,1080)
  ctx.restore();ctx.fillStyle='#91efd2';ctx.fillRect(edge,0,4,1080)
  tag('Original',18,18);tag('Aligned',1617,18)
 }else{
  const i=mode-1
  ctx.drawImage(video,(i%2)*video.videoWidth/2,Math.floor(i/2)*video.videoHeight/2,video.videoWidth/2,video.videoHeight/2,0,0,1920,1080)
  tag(labels[i],18,18)
 }
}
$('wipe').oninput=draw
function seek(n){video.pause();video.currentTime=(Math.max(0,Math.min(count-1,n))+.1)/rate}
function tick(){draw();if(!video.paused)requestAnimationFrame(tick)}
video.onplay=()=>{$('play').textContent='Ⅱ Pause';tick()}
video.onpause=()=>$('play').textContent='▶ Play'
video.onseeked=draw;video.onloadeddata=draw
video.onerror=()=>fail(Error('Could not decode the review video. Try Firefox.'))
$('play').onclick=()=>video.paused?video.play().catch(fail):video.pause()
$('frame').oninput=e=>seek(+e.target.value)
$('next').onclick=()=>seek(+$('frame').value+1)
$('back').onclick=()=>seek(+$('frame').value-1)
function priority(a,warp){
 $('compare').hidden=false
 $('headline').textContent=warp?'Review local warp':'Review adaptive alignment'
 $('method').textContent=warp?'Warp':'Adaptive'
 $('reference').textContent=a.reference.startsWith('cf-')?(warp?'Adaptive':'Auto'):'AI'
 if(/^cf-[a-f0-9]{10}$/.test(a.reference)){
  $('previous').href='performance.html#'+a.reference
  $('previous').target='_blank'
  $('previous').style.display='inline-block'
 }
 const names={native:'Native detail',eyes:'Eyes',lips:'Lips',face:'Face',hands:'Hands',fingers:'Fingers',contact:'Near fingers',body:'Body',context:'Context'}
 for(const [key,r] of Object.entries(a.regions)){
  const tr=document.createElement('tr')
  const value=r.before?100*(r.after-r.before)/r.before:null
  const delta=value===null?'—':(value>0?'+':'')+value.toFixed(1)+'%'
  for(const x of [names[key],r.frames,r.before.toFixed(3),r.after.toFixed(3),delta]){
   const cell=document.createElement('td');cell.textContent=x;tr.append(cell)
  }
  tr.lastChild.className=r.before>=r.after?'good':'warn'
  $('pairedTable').append(tr)
 }
 const r=a.regions.native
 $('compareTitle').textContent=r?'Median error · '+r.before+' → '+r.after+' px':'Insufficient matching detail'
 $('comparison').textContent=(r?'Compared with '+a.reference+' on '+r.frames+' frames. '+r.better+' improved. '+r.worse_025+' worsened by over 0.25 px. ':'')+a.frames_with_priority+' frames with matched priority regions. '+Object.entries(a.actions).map(([k,n])=>k+' × '+n).join(' · ')
}
function loupe(r){
 $('loupe').hidden=false
 const screen=$('monitor')
 screen.style.cursor='crosshair'
 let request=0
 screen.onclick=e=>{
  video.pause()
  const rect=screen.getBoundingClientRect(),scale=mode===0?2:1
  const x=Math.floor(((e.clientX-rect.left)*scale/rect.width%1)*r.width)
  const y=Math.floor(((e.clientY-rect.top)*scale/rect.height%1)*r.height)
  const frame=Number($('frame').value),seq=++request,img=new Image()
  $('patch').hidden=true
  $('pickPoint').textContent='Reading both ProRes renders…'
  img.onload=()=>{
   if(seq!==request)return
   $('detail').src=img.src
   $('patch').hidden=false
   $('pickPoint').textContent='Pinned F'+frame+' · x '+x+' / y '+y+' · Click again to update. Use Aligned for uncropped coordinates.'
  }
  img.onerror=()=>{if(seq===request)$('pickPoint').textContent='Cannot read the two local renders.'}
  img.src=id+'/detail/'+frame+'/'+x+'/'+y
 }
}
function display(z){
 const r=z.results
 cf=id.startsWith('cf-')
 if(cf){
  labels[2]='Aligned';labels[3]='Auto crop'
  $('headline').textContent='Review the conform'
  $('intro').textContent=r.sources[0].name+' → '+r.sources[1].name+'   •   '+r.width+' × '+r.height+'   •   '+r.rate+' fps   •   '+r.shots.length+' shots   •   No matte'
 }
 $('working').hidden=true;$('layout').hidden=false
 if(!cf)$('intro').textContent=r.sources.plate+'   →   '+r.sources.a+'   •   '+r.width+' × '+r.height+'   •   '+r.rate+' fps'
 rate=r.rate.split('/').reduce((a,b)=>a/b);count=r.frames;$('frame').max=count-1
 ;['Compare all',...labels,...(cf?['Wipe']:[])].forEach((title,i)=>{
  const b=document.createElement('button');b.textContent=title
  b.onclick=()=>{mode=i;$('wipeBar').hidden=i!==5;for(const el of $('views').children)el.classList.toggle('active',el===b);draw()}
  $('views').append(b)
 })
 $('views').firstChild.click()
 for(const [value,name] of cf?[[r.verified+' / '+count,'Frames with native matches'],[(r.before??'—')+' → '+(r.after??'—'),'Raw AI → aligned · median px'],[((r.crop_max-1)*100).toFixed(2)+'%','Maximum crop zoom']]:[[r.verified+' / '+count,'Frames verified'],[r.opaque.toLocaleString('en-US'),'Opaque pixels checked'],[r.changed,'RGB changes inside lock']]){
  const div=document.createElement('div'),val=document.createElement('strong')
  val.textContent=value;div.append(val,name);$('facts').append(div)
 }
 if(cf){
  $('flags').textContent=r.holds.length+' holds · '+r.unused.length+' unused AI frames. '+r.unverified.length+' frames without enough matches. '+r.worse.length+' worsened by over 0.25 px vs raw AI.'
  shots=r.shots
  $('shot').hidden=false
  for(const s of r.shots)$('shot').add(new Option('Shot '+s.shot+' · F'+s.start+'–'+(s.end-1)+(s.action?' · '+s.action:'')+' · '+s.unverified+' unverified',s.start))
  $('shot').onchange=()=>seek(+$('shot').value)
  if(r.warp&&r.adaptive.reference.startsWith('cf-'))loupe(r)
  if(r.adaptive){priority(r.adaptive,r.warp);$('intro').textContent=(r.warp?'Local Performance Warp · ':'Adaptive conform · ')+$('intro').textContent}
  $('info').textContent=r.corrected+' frames adjusted. Aligned keeps plate framing and extends exposed edges. Auto crop zooms each shot to hide borders. Check faces, gestures and cut points.'
 }
 if(!cf)$('flags').textContent=(r.global_fit.error?'Full-frame match inconclusive. ':'')+(r.shifted.length?r.shifted.length+' frames shifted. ':'No consistent subject shift. ')+r.repaired.length+' AI frames rebuilt. '+r.after_dips.length+' remaining AI cadence alerts.'
 if(r.warp)$('info').textContent=r.warp.applied+' frames locally refined. '+r.warp.unchanged+' kept at Adaptive. Peak correction '+r.warp.peak_px.toFixed(2)+' px. Region buttons show the largest increases above 0.25 px. One site is weak evidence. Check motion and edge bending.'
 const risks=cf?[[r.adaptive?.reference.startsWith('cf-')?(r.warp?'Worse vs Adaptive':'Worse vs Auto'):'Paired regression',z.regressions||[]],['Residual',r.residual],['Worse vs AI',r.worse],['Unverified',r.unverified.filter((f,i,a)=>!i||f>a[i-1]+1)],['Hold',r.holds],['Skip',r.skips]]:[['Plate dip',r.plate_dips],['AI dip',r.ai_dips],['Plate cut?',r.plate_cuts],['AI cut?',r.ai_cuts],['Weak fit',r.weak],['Rebuilt',r.repaired]]
 for(const [region,peak] of Object.entries(z.local_risks||{})){
  const b=document.createElement('button')
  b.textContent=region+' F'+peak.frame+' · '+peak.sites+' site'+(peak.sites===1?'':'s')
  b.title='Largest regional increase vs '+r.adaptive.reference+' · +'+peak.delta_px+' px. Check by eye.'
  b.onclick=()=>seek(peak.frame);$('marks').append(b)
 }
 for(const [label,frames] of risks)for(const f of frames.slice(0,4)){
  const b=document.createElement('button');b.textContent=label+' F'+f;b.onclick=()=>seek(f);$('marks').append(b)
 }
 if(!cf)$('info').textContent='1:1 timing  /  F0–'+(count-1)+'\nRGB lock preserves opaque plate pixels. Protected adjusts lighting and shadows. Compare both in motion.'
 $('scope').textContent=r.scope+(r.adaptive?' '+r.adaptive.scope:'')
 for(const [file,name] of cf?[['matched.mov','Aligned ProRes HQ'],['framed.mov','Auto crop ProRes HQ'],['map.csv','Frame map'],['results.json','QC report']]:[['locked.mov','RGB lock MOV'],['protected.mp4','Protected MP4'],['map.csv','Frame map'],['results.json','QC report']]){
  const a=document.createElement('a');a.href=id+'/'+file;a.download=id+'-'+file;a.textContent=name+' ↓';$('downloads').append(a)
 }
 if(z.resume){
  $('drag').textContent='Drag to resume in Perplexity ↗'
  $('notes').textContent='Inspection saved. Resume the recommendation without rendering again.'
 }
 $('drag').ondragstart=e=>e.dataTransfer.setData('text/plain',z.task)
 video.loop=video.muted=true
 fetch(id+'/review.webm').then(r=>r.blob()).then(blob=>video.src=URL.createObjectURL(blob)).catch(fail)
}
async function poll(){
 try{
 if(!loaded&&id.startsWith('cf-'))$('intro').textContent='Auto conform · picture only · no matte'
 $('case').textContent=id+'  /  LOCAL'
 const z=await request(id+'/status')
 if(!z.results){
  if(id.startsWith('cf-'))$('working').querySelector('p').textContent='Detect cuts → Match real frames → Stabilize drift → Render ProRes HQ → Verify native details'
  $('phase').textContent=z.phase+' · '+z.frame+' / '+z.total
  $('progress').value=z.frame/z.total
 }else if(!loaded){display(z);loaded=true}
 if(z.decision){
  $('headline').textContent='Recommendation · '+z.decision.choice
  $('notes').textContent=z.decision.reason
  $('drag').hidden=true;return
 }
 setTimeout(poll,loaded?2500:900)
 }catch(e){fail(e)}
}
if(/^#(?:cf|pt)-[a-f0-9]{10}$/.test(location.hash)){
 id=location.hash.slice(1);$('setup').hidden=true;$('working').hidden=false;poll()
}else if(location.search==='?demo')start({demo:true})
