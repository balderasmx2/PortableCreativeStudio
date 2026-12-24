const $=id=>document.getElementById(id)
const spec=row=>[row.angle,row.frames,row.move].join(':')
const labels={wide:'Establishing',master:'Master',medium:'Medium',close:'Close-up',ots:'Over shoulder',reverse:'Reverse',insert:'Insert',hero:'Hero'}
const pad=f=>'F'+String(f).padStart(3,'0')
function save(name,type,content){
 const link=document.createElement('a')
 link.href=URL.createObjectURL(new Blob([content],{type}))
 link.download=name
 link.click()
 setTimeout(()=>URL.revokeObjectURL(link.href),5000)
}

export function installBoard({api,read,stop,tell,restore,load,paint}){
 const panel=$('board'),grid=$('boardGrid'),status=$('boardStatus')
 let id,cut,task,timer,anim,generation=0,edited=false,review=null,agent=false,previous=''
 function pause(){cancelAnimationFrame(anim);anim=null;$('boardPlay').textContent='▶ Play cut'}
 function show(f){
  const i=cut.rows.findIndex(r=>f<r.end),row=cut.rows[i]
  $('screen').hidden=false
  paint($('boardMonitor'),row.path[f-row.start])
  $('boardTime').value=f;$('boardTC').textContent=pad(f)
  Array.from(grid.children).forEach((el,j)=>el.classList.toggle('current',j===i))
 }
 function cards(){
  grid.replaceChildren()
  cut.rows.forEach((row,i)=>{
   const el=document.createElement('article')
   el.innerHTML='<div class="between"><strong></strong><small></small></div><canvas width="480" height="270"></canvas><div class="between"><small></small><select aria-label="Camera movement"><option>hold</option><option>follow</option><option>slide</option><option>push</option></select></div><div class="row"></div><details><summary>Shot prompt</summary><p></p></details>'
   grid.append(el)
   el.querySelector('strong').textContent=String(i+1).padStart(2,'0')+'   '+labels[row.angle]
   el.querySelector('p').textContent=row.prompt
   const [mm,range]=el.querySelectorAll('small')
   mm.textContent=row.lens+' mm'
   range.textContent=pad(row.start)+'–'+pad(row.end-1)+' · '+row.frames+'f'
   const canvas=el.querySelector('canvas'),mid=row.path[Math.floor(row.frames/2)]
   paint(canvas,mid)
   canvas.onclick=()=>{pause();show(mid.frame);$('screen').scrollIntoView({block:'nearest'})}
   const move=el.querySelector('select')
   move.value=row.move
   move.onchange=()=>edit(i,0,0,move.value)
   for(const [text,step,delta] of [['←',-1,0],['→',1,0],['−',0,-1],['+',0,1]]){
    const btn=document.createElement('button')
    btn.textContent=text
    btn.disabled=step?!cut.rows[i+step]:!cut.rows[i+1]||row.frames+delta<6||cut.rows[i+1].frames-delta<6
    btn.onclick=()=>edit(i,step,delta)
    el.querySelector('.row').append(btn)
   }
  })
  restore()
 }
 async function render(specs,local=false){
  const rev=++generation
  pause()
  const data=await api('board-preview',{plan:read(),specs})
  if(rev!==generation||!panel.open)return
  cut=data;edited=local
  $('screen').hidden=true;$('boardTime').value=0;$('boardTC').textContent='F000'
  cards()
  for(const btn of panel.querySelectorAll(':scope > .row button,:scope > .row input,#boardDrag'))btn.disabled=false
  status.textContent=edited?'Editor draft · Export to keep your changes. Reload to see the saved cut.':
   agent?(review?'Perplexity cut · Needs human review':'Cut received · Waiting for review…'):
   'Example cut · Drag the green button into Perplexity Local and send. Your director’s cut will appear here.'
  $('boardNotes').textContent=edited?'Edited cut has no review.':review?.notes||cut.scope
 }
 function edit(i,step,delta,move){
  edited=true
  const rows=cut.rows.map(r=>({...r}))
  if(step)[rows[i],rows[i+step]]=[rows[i+step],rows[i]]
  if(delta){rows[i].frames+=delta;rows[i+1].frames-=delta}
  if(move)rows[i].move=move
  render(rows.map(spec),true).catch(e=>status.textContent=e.message)
 }
 async function refresh(first=false){
  clearTimeout(timer)
  const current=id
  try{
   const r=await fetch(current+'/board')
   if(!r.ok)throw Error('Saved stage unavailable.')
   const z=await r.json()
   if(current!==id||(!first&&!panel.open))return
   if(first){
    pause()
    grid.replaceChildren()
    status.textContent='Preparing the stage…'
    $('screen').hidden=true
    for(const btn of panel.querySelectorAll('button:not(#boardClose),input'))btn.disabled=true
    load(z.plan);task=z.task;agent=false;review=null;edited=false
    $('boardTag').textContent=z.plan.shot+'   /   '+id+'   /   144 FRAMES   •   24 FPS'
    if(!panel.open)panel.showModal()
   }
   if(edited&&!first)return
   if(first||(!agent&&z.data.plan)||(!review&&z.data.review)){
    agent=!!z.data.plan;review=z.data.review
    await render(z.data.plan?.rows.map(spec)||z.example)
   }
   if(!review&&panel.open&&id===current)timer=setTimeout(()=>refresh(),2200)
  }catch(e){if(panel.open){status.textContent=e.message;$('boardReset').disabled=false}else tell(e.message)}
 }
 $('openBoard').onclick=async()=>{
  stop()
  try{
   const z=await api('save',read())
   previous=location.hash;id=z.id
   history.replaceState(null,'','#board-'+id)
   await refresh(true)
  }catch(e){tell(e.message)}
 }
 $('boardDrag').ondragstart=e=>e.dataTransfer.setData('text/plain',task)
 $('boardClose').onclick=()=>panel.close()
 panel.onclose=()=>{pause();clearTimeout(timer);generation++;restore();history.replaceState(null,'',location.pathname+previous)}
 $('boardReset').onclick=()=>refresh(true)
 $('boardTime').oninput=e=>{pause();show(+e.target.value)}
 $('boardPlay').onclick=()=>{
  if(anim)return pause()
  const start=performance.now()
  $('boardPlay').textContent='Ⅱ Pause'
  function tick(){
   const f=Math.min(143,Math.floor((performance.now()-start)*.024))
   show(f)
   if(f===143)return pause()
   anim=requestAnimationFrame(tick)
  }
  tick();$('screen').scrollIntoView({block:'nearest'})
 }
 $('boardJSON').onclick=()=>save(id+'.json','application/json',JSON.stringify({id,...cut,stage:read(),origin:edited?'editor':agent?'agent':'example',review:edited?null:review},null,2))
 $('boardCSV').onclick=()=>save(id+'.csv','text/csv',['case,shot,in,out_exclusive,frames,fps,lens_mm,move,prompt',...cut.rows.map(r=>[id,r.angle,r.start,r.end,r.frames,24,r.lens,r.move,'"'+r.prompt.replaceAll('"','""')+'"'].join(','))].join('\r\n'))
 $('boardSheet').onclick=()=>{
  const c=document.createElement('canvas')
  c.width=1600;c.height=92+490*Math.ceil(cut.rows.length/2)
  const ctx=c.getContext('2d')
  ctx.fillStyle='#11161c';ctx.fillRect(0,0,c.width,c.height)
  ctx.font='bold 28px sans-serif';ctx.fillStyle='#ffbc68'
  ctx.fillText(cut.shot+'   /   '+id+'   •   PREVIS    24 FPS    /    REVIEW REQUIRED',24,52)
  grid.querySelectorAll('canvas').forEach((canvas,i)=>{
   const r=cut.rows[i],x=24+i%2*790,y=90+490*Math.floor(i/2)
   ctx.drawImage(canvas,x,y,760,427)
   ctx.font='22px sans-serif';ctx.fillStyle='white'
   ctx.fillText((i+1)+'   '+labels[r.angle]+'   /   '+r.lens+' mm   /   '+r.move+'   /   '+pad(r.start)+'–'+pad(r.end-1),x,y+461)
  })
  c.toBlob(blob=>save(id+'.png','image/png',blob))
 }
 if(/^#board-st-[a-f0-9]{10}$/.test(location.hash)){id=location.hash.slice(7);refresh(true)}
}
