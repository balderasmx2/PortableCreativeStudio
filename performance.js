'use strict'
const $=id=>document.getElementById(id),video=document.createElement('video'),ctx=$('monitor').getContext('2d')
let batch,id,rate,count,mode=0,loaded=false
const labels=['Original','AI version','RGB lock','Protected']
const fail=e=>{$('error').textContent=e.message;$('working').hidden=true}
async function request(url,data){
 const res=await fetch(url,data?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)}:{})
 if(!res.ok)throw Error('Case unavailable. Start a new transfer.')
 const z=await res.json()
 if(z.error)throw Error(z.error)
 return z
}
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
$('inputs').onsubmit=e=>{e.preventDefault();start({batch,roles:{plate:$('plate').value,a:$('a').value,matte:$('matte').value}})}
function draw(){
 if(video.readyState<2)return
 const n=Math.min(count-1,Math.round(video.currentTime*rate))
 $('frame').value=n;$('counter').textContent='F'+String(n).padStart(3,'0')
 function tag(label,x,y){
  ctx.fillStyle='#071017dd';ctx.fillRect(x,y,285,58)
  ctx.fillStyle='#adffe6';ctx.font='bold 28px system-ui';ctx.fillText(label,x+16,y+39)
 }
 if(!mode){
  ctx.drawImage(video,0,0)
  labels.forEach((label,i)=>tag(label,18+960*(i%2),18+540*Math.floor(i/2)))
 }else{
  const i=mode-1
  ctx.drawImage(video,(i%2)*960,Math.floor(i/2)*540,960,540,0,0,1920,1080)
  tag(labels[i],18,18)
 }
}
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
function display(z){
 const r=z.results
 $('working').hidden=true;$('layout').hidden=false
 $('intro').textContent=r.sources.plate+'   →   '+r.sources.a+'   •   '+r.width+' × '+r.height+'   •   '+r.rate+' fps'
 rate=r.rate.split('/').reduce((a,b)=>a/b);count=r.frames;$('frame').max=count-1
 ;['Compare all',...labels].forEach((title,i)=>{
  const b=document.createElement('button');b.textContent=title
  b.onclick=()=>{mode=i;for(const el of $('views').children)el.classList.toggle('active',el===b);draw()}
  $('views').append(b)
 })
 $('views').firstChild.click()
 for(const [value,name] of [[r.verified+' / '+count,'Frames verified'],[r.opaque.toLocaleString('en-US'),'Opaque pixels checked'],[r.changed,'RGB changes inside lock']]){
  const div=document.createElement('div'),val=document.createElement('strong')
  val.textContent=value;div.append(val,name);$('facts').append(div)
 }
 $('flags').textContent=(r.global_fit.error?'Full-frame match inconclusive. ':'')+(r.shifted.length?r.shifted.length+' frames shifted. ':'No consistent subject shift. ')+r.repaired.length+' AI frames rebuilt. '+r.after_dips.length+' remaining AI cadence alerts.'
 const risks=[['Plate dip',r.plate_dips],['AI dip',r.ai_dips],['Plate cut?',r.plate_cuts],['AI cut?',r.ai_cuts],['Weak fit',r.weak],['Rebuilt',r.repaired]]
 for(const [label,frames] of risks)for(const f of frames.slice(0,4)){
  const b=document.createElement('button');b.textContent=label+' F'+f;b.onclick=()=>seek(f);$('marks').append(b)
 }
 $('info').textContent='1:1 timing  /  F0–'+(count-1)+'\nRGB lock preserves opaque plate pixels. Protected adjusts lighting and shadows. Compare both in motion.'
 $('scope').textContent=r.scope
 for(const [file,name] of [['locked.mov','RGB lock MOV'],['protected.mp4','Protected MP4'],['map.csv','Frame map'],['results.json','QC report']]){
  const a=document.createElement('a');a.href=id+'/'+file;a.download=id+'-'+file;a.textContent=name+' ↓';$('downloads').append(a)
 }
 $('drag').ondragstart=e=>e.dataTransfer.setData('text/plain',z.task)
 video.loop=video.muted=true
 fetch(id+'/review.webm').then(r=>r.blob()).then(blob=>video.src=URL.createObjectURL(blob)).catch(fail)
}
async function poll(){
 try{
 $('case').textContent=id+'  /  LOCAL'
 const z=await request(id+'/status')
 if(!z.results){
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
if(/^#pt-[a-f0-9]{10}$/.test(location.hash)){
 id=location.hash.slice(1);$('setup').hidden=true;$('working').hidden=false;poll()
}else if(location.search==='?demo')start({demo:true})
