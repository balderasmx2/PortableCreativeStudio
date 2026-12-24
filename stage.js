import * as T from './vendor/build/three.module.min.js'
const $=x=>document.getElementById(x),tell=m=>$('msg').textContent=m
const defaults={schema:'portable-stage/1',shot:'ATRIUM_010',meters:[1.5,3,5,8],objects:[
 {label:'Actor',a:[-.28,3,15],b:[.55,3.6,-35]}, {label:'Bench',a:[-1.15,5,10],b:[-1.15,5,10]},
 {label:'Plant',a:[1.6,5.9,-20],b:[1.6,5.9,-20]}, {label:'Crate',a:[.92,1.5,20],b:[.92,1.5,20]}],
 camera:{lens:28,height:1.38,travel:.25,dolly:.3,target:.9},light:{direction:-35,elevation:42,kelvin:5000,stops:0,source:'Softbox'}}
function setLocked(p,i,on){
 const o=p.objects[i]
 const held=p.motion.held
 if(on&&!Object.hasOwn(held,o.label)){
  held[o.label]=[...o.b]
  o.b=[...o.a]
 }else if(!on&&Object.hasOwn(held,o.label)){
  o.b=held[o.label]
  delete held[o.label]
 }
}
defaults.motion={mode:'lock',held:{}}
setLocked(defaults,0,true)
function locked(i){return Object.hasOwn(plan.motion?.held||{},plan.objects[i].label)}
function motionMode(){return plan.motion?.mode||'performance'}
let plan=structuredClone(defaults),frame=0,sel=0,pose='a',mode='stage',playing=false,marker=true,clean=false,theta=.61,elev=.65,radius=13,drag=null,task='',dirty=true
const cols=['#fa625a','#ffce4e','#4ade91','#59aaff'],labels=['Foreground','Performance','Midground','Background']
const render=id=>{let r=new T.WebGLRenderer({canvas:$(id),antialias:true,preserveDrawingBuffer:true});r.shadowMap.enabled=true;r.shadowMap.type=T.PCFShadowMap;r.setPixelRatio(1);return r}
let main,preview
try{main=render('view');preview=render('cam')}catch(e){tell('Enable WebGL 2 in a browser with graphics acceleration.');throw e}
const scene=new T.Scene(),cam=new T.PerspectiveCamera(38,16/9,.05,80),eye=new T.PerspectiveCamera(36,1,.05,80),top=new T.OrthographicCamera(-6,6,6,-6,.1,80)
scene.background=new T.Color(0x202730)
scene.add(new T.HemisphereLight(0xf0f6ff,0xb8cadb,1.38))
const sun=new T.DirectionalLight(0xffefde,2.4);sun.castShadow=true;sun.shadow.mapSize.set(1536,1536);Object.assign(sun.shadow.camera,{left:-8,right:8,top:8,bottom:-8});sun.shadow.bias=-.0004;sun.target.position.set(0,0,-4);scene.add(sun,sun.target)
const group=(p=scene)=>{let g=new T.Group();p.add(g);return g}
function mesh(p,geo,c,x,y,z){const m=new T.Mesh(geo,new T.MeshStandardMaterial({color:c,roughness:.76}));m.position.set(x,y,z);m.castShadow=m.receiveShadow=true;p.add(m);return m}
const box=(p,w,h,d,c,...v)=>mesh(p,new T.BoxGeometry(w,h,d),c,...v)
const sphere=(p,r,c,...v)=>mesh(p,new T.SphereGeometry(r,24,16),c,...v)
const cyl=(p,a,b,h,c,...v)=>mesh(p,new T.CylinderGeometry(a,b,h,20),c,...v)
const floor=box(scene,10,.12,10.5,0x61656a,0,-.06,-4.25)
const grid=new T.GridHelper(10,20,0x8a9099,0x767b82);grid.position.set(0,.004,-4.25);scene.add(grid)
box(scene,10,4,.14,0x555a61,0,2,-9.5)
for(let i=0;i<25;i++){
 let x=4.5*Math.sin(i*239.15),y=.4+3.2*(.5+.48*Math.sin(i*71.32))
 for(let a of [-1,1])box(scene,.18,.028,.01,0x89929b,x,y,-9.42).rotation.z=a*.78
}
for(let i of [-1,1]){box(scene,.11,4,4.6,0x4f545e,5*i,2,-7.15);for(let k=0;k<4;k++)box(scene,.15,3.6,.11,0x383e47,4.9*i,1.8,-5.4-k*1.2)}
const zones=group(),bands=cols.map((c,i)=>{
 const g=group(zones)
 for(let side of [-1,1]){
 const x=side*(.43+i*.52)
 box(g,.22,.014,.075,c,x,.017,0);box(g,.075,.014,.22,c,x,.017,0)
 }
 const line=box(g,9.8,.005,.01,c,0,.01,0);line.material.transparent=true;line.material.opacity=.46
 return g})
const objects=plan.objects.map(()=>group()),[actor,bench,plant,crate]=objects
const ivory=0xffedd6,ochre=0xf3a137,ink=0x202831
function limb(p,a,b,r,c){
 let start=new T.Vector3(...a),end=new T.Vector3(...b),d=end.clone().sub(start)
 const m=cyl(p,r*.86,r,d.length(),c,...start.add(end).multiplyScalar(.5).toArray());m.quaternion.setFromUnitVectors(new T.Vector3(0,1,0),d.normalize())
}
cyl(actor,.215,.143,.45,ochre,0,1.19,0).scale.z=.69
sphere(actor,.166,ink,0,.938,0).scale.z=.7
cyl(actor,.069,.076,.13,ivory,0,1.45,0);sphere(actor,.137,ivory,0,1.61,0).scale.set(.9,1.18,.94)
sphere(actor,.039,ivory,0,1.59,.119)
for(let sign of [-1,1]){
 let a=[.205*sign,1.36,0],b=[.265*sign,1.103,.03],c=[.26*sign,.925,.193],d=[.095*sign,.93,0],e=[.125*sign,.51,.05+.105*sign],f=[.15*sign,.105,.09*sign]
 for(let [u,v,r,col] of [[a,b,.071,ochre],[b,c,.054,ivory],[d,e,.099,ink],[e,f,.077,ink]]){limb(actor,u,v,r,col);sphere(actor,r,col,...u)}
 sphere(actor,.059,ivory,...c).scale.y=1.4;box(actor,.149,.103,.273,0x17191e,f[0],.055,f[2]+.05)
}
box(bench,2.25,.16,.7,0xab7352,0,.47,0);box(bench,2.25,.48,.095,0x986144,0,.78,-.31)
for(let x of [-.88,.88])box(bench,.12,.43,.57,0x333238,x,.215,0)
cyl(plant,.31,.21,.57,0xac7869,0,.285,0)
for(let j=0;j<14;j++){
 const h=.85+j%6*.13,angle=j*2.4
 let leaf=sphere(plant,1,[0x63875a,0x537954,0x729067][j%3],.22*Math.sin(angle),h-.1,.22*Math.cos(angle))
 leaf.scale.set(.124,.57,.058);leaf.rotation.order='YXZ';leaf.rotation.y=angle;leaf.rotation.x=.35+j%3*.27
}
box(crate,.62,.59,.6,0x953e38,0,.3,0)
for(let y of [.055,.535])box(crate,.66,.061,.63,0xbe6556,0,y,0)
const rig=group(),lines=group()
box(rig,.34,.215,.24,0x0e171e,0,0,.1);cyl(rig,.092,.112,.2,0x22282c,0,0,-.075).rotation.x=Math.PI/2
const rays=new T.LineSegments(new T.BufferGeometry(),new T.LineBasicMaterial({color:0xffc17c,transparent:true,opacity:.64}));lines.add(rays)
const helper=new T.BoxHelper(actor,0xffcb85);scene.add(helper)
let controls=[]
function control(id,title,key,min,max,step,unit,get){
 const el=document.createElement('label')
 el.innerHTML=title+'<input type="range" min="'+min+'" max="'+max+'" step="'+step+'"><output></output>';$(id).appendChild(el)
 let input=el.querySelector('input'),out=el.querySelector('output')
 const sync=()=>{input.value=get()[key];out.textContent=(+input.value).toFixed(step<1?2:0)+unit}
 input.oninput=()=>{if(id==='objectControls'&&locked(sel))return;get()[key]=+input.value;sync();change()};controls.push(sync)
}
const coords=()=>plan.objects[sel][pose]
for(const row of [['Across',0,-4,4,.01,'m'],['Depth',1,.6,9,.01,'m'],['Turn',2,-180,180,1,'°']])control('objectControls',...row,coords)
for(const row of [['Lens','lens',16,100,1,'mm'],['Height','height',.3,3,.01,'m'],['Track X','travel',-2,2,.01,'m'],['Dolly Z','dolly',-1,1,.01,'m'],['Aim height','target',.3,2,.01,'m']])control('cameraControls',...row,()=>plan.camera)
for(const row of [['Azimuth','direction',-180,180,1,'°'],['Elevation','elevation',5,90,1,'°'],['White point','kelvin',2700,8500,100,'K'],['Exposure','stops',-3,3,.25,'']] )control('lightControls',...row,()=>plan.light)
function change(keepCine=false){if(!keepCine)resetCine();dirty=true;task='';$('agent').draggable=false;$('state').textContent='Edited · verify distances on set'}
function switchMotion(next){
 plan.motion??={mode:'performance',held:{}}
 plan.motion.mode=next
 setLocked(plan,0,next==='lock')
 drag=null;stop();sync();change()
}
$('motionMode').onchange=e=>switchMotion(e.target.value)
$('lockObject').onclick=()=>{
 if(sel===0)return switchMotion(locked(0)?'performance':'lock')
 plan.motion??={mode:'performance',held:{}}
 setLocked(plan,sel,!locked(sel))
 drag=null;stop();sync();change()
}
function sync(){
 $('direction').value=plan.direction||''
 const c=plan.camera
 $('pathNote').textContent=c.arc===undefined?'':cameraLabel(c)
 const motion=motionMode()
 $('motionMode').value=motion
 $('motionHelp').textContent={
 lock:'Actor stays at A. Camera movement can still change framing. Unlock to edit the actor.',
 performance:'Actor moves and turns from A to B. The camera aims at the second depth mark.',
 tracking:'Camera follows the actor at the selected aim height. Distance and apparent size can change.'
 }[motion]
 $('lockObject').textContent=locked(sel)?'Unlock':'Lock at A'
 $('lockObject').setAttribute('aria-pressed',locked(sel))
 $('lockStatus').textContent=plan.objects[sel].label+(locked(sel)?' · Fixed at A':' · Editable')
 for(const input of $('objectControls').querySelectorAll('input'))input.disabled=locked(sel)

 $('name').value=plan.shot;$('soft').value=plan.light.source
 $('objects').innerHTML=plan.objects.map((x,i)=>'<button class="'+(i===sel?'active':'')+'"><i style="background:'+cols[[1,2,2,0][i]]+'"></i>'+(locked(i)?'🔒 ':'')+defaults.objects[i].label+'</button>').join('')
 ;[...$('objects').children].forEach((el,i)=>el.onclick=()=>{sel=i;setPose(pose)})
 $('zones').innerHTML=labels.map((l,i)=>'<div class="zone" style="border-color:'+cols[i]+'"><b>'+l+'</b><input aria-label="'+l+'" type="number" min=".5" max="9" step=".1" value="'+plan.meters[i]+'"> m</div>').join('')
 ;[...$('zones').querySelectorAll('input')].forEach((el,i)=>el.onchange=()=>{let n=+el.value;if(n<(plan.meters[i-1]??.4)+.01||n>(plan.meters[i+1]??9.1)-.01){el.value=plan.meters[i];return tell('Keep planes in near-to-far order between 0.5 and 9 m.')}plan.meters[i]=n;change()})
 for(const fn of controls)fn()
 $('from').classList.toggle('active',pose==='a');$('to').classList.toggle('active',pose==='b');dirty=true
}
function stop(){playing=false;$('play').textContent='▶'}
function setPose(k){stop();pose=k;frame=k==='a'?0:143;sync()}
$('from').onclick=()=>setPose('a');$('to').onclick=()=>setPose('b')
$('soft').onchange=()=>{plan.light.source=$('soft').value;change()}
$('name').oninput=()=>{plan.shot=$('name').value;change()}
$('reset').onclick=()=>{plan=structuredClone(defaults);setPose('a');change()}
$('scrub').oninput=e=>{stop();frame=+e.target.value;dirty=true}
let begin
$('play').onclick=()=>{pauseCompare();if(playing)stop();else{playing=true;begin=performance.now()-frame*1000/24;$('play').textContent='Ⅱ'}}
function view(v){mode=v;document.querySelectorAll('[data-view]').forEach(b=>b.classList.toggle('active',v===b.dataset.view));$('monitor').hidden=v==='camera';$('angle').textContent=v.toUpperCase();dirty=true}
document.querySelectorAll('[data-view]').forEach(b=>b.onclick=()=>view(b.dataset.view))
$('monitor').onclick=()=>view('camera')
$('marks').onclick=()=>{marker=!marker;$('marks').classList.toggle('active',marker);dirty=true}
$('clean').onclick=()=>{clean=!clean;$('clean').classList.toggle('active',clean);dirty=true}
const ray=new T.Raycaster(),ground=new T.Plane(new T.Vector3(0,1,0),0)
function pick(e){
 const r=$('view').getBoundingClientRect()
 ray.setFromCamera(new T.Vector2(2*(e.clientX-r.left)/r.width-1,1-2*(e.clientY-r.top)/r.height),mode==='top'?top:eye)
 return ray.ray.intersectPlane(ground,new T.Vector3())
}
$('view').onpointerdown=e=>{
 if(mode==='camera')return
 const pt=pick(e),hit=ray.intersectObjects(objects.filter(o=>o.visible),true)[0]
 $('view').setPointerCapture(e.pointerId)
 if(hit&&pt){let o=hit.object;while(o.parent!==scene)o=o.parent;sel=objects.indexOf(o);if(locked(sel)){drag=null;sync();tell(plan.objects[sel].label+' is locked at A.');return}setPose(frame<72?'a':'b');drag={pt,base:[...coords()]}}
 else drag={x:e.clientX,y:e.clientY,theta,elev}
}
$('view').onpointermove=e=>{
 if(!drag)return
 if(drag.pt){
 if(locked(sel)){drag=null;return}
 let pt=pick(e);if(!pt)return
 coords()[0]=T.MathUtils.clamp(drag.base[0]+pt.x-drag.pt.x,-4,4)
 coords()[1]=T.MathUtils.clamp(drag.base[1]+drag.pt.z-pt.z,.6,9)
 controls.forEach(fn=>fn());change()
 }else{theta=drag.theta-(e.clientX-drag.x)*.008;elev=T.MathUtils.clamp(drag.elev+(e.clientY-drag.y)*.006,.1,1.5);dirty=true}
}
$('view').onpointerup=$('view').onpointercancel=()=>drag=null
$('view').onwheel=e=>{if(mode!=='camera'){e.preventDefault();radius=T.MathUtils.clamp(radius+e.deltaY*.01,5,24);dirty=true}}
function draw(override=null){
 const r=$('view').getBoundingClientRect(),aspect=r.width/r.height
 const W=Math.min(1700,Math.round(r.width*devicePixelRatio)),H=Math.round(W/aspect)
 if(main.domElement.width!==W||main.domElement.height!==H)main.setSize(W,H,false)
 if(preview.domElement.width!==960)preview.setSize(960,540,false)
 eye.aspect=aspect;eye.position.set(radius*Math.cos(elev)*Math.sin(theta),radius*Math.sin(elev),radius*Math.cos(elev)*Math.cos(theta)-4);eye.lookAt(0,.65,-4);eye.updateProjectionMatrix()
 const span=radius*.45
 Object.assign(top,{left:-span*aspect,right:span*aspect,top:span,bottom:-span});top.position.set(0,16,-4);top.up.set(0,0,-1);top.lookAt(0,0,-4);top.updateProjectionMatrix()
 const t=frame/143,c=plan.camera,l=plan.light
 objects.forEach((obj,i)=>{const o=plan.objects[i],xyz=o.a.map((k,j)=>k+(o.b[j]-k)*t);obj.position.set(xyz[0],0,-xyz[1]);obj.rotation.y=xyz[2]*Math.PI/180})
 bands.forEach((b,i)=>b.position.z=-plan.meters[i])
 actor.visible=!clean;zones.visible=marker&&!clean
 const a=l.direction*Math.PI/180,e=l.elevation*Math.PI/180
 sun.position.set(9*Math.sin(a)*Math.cos(e),9*Math.sin(e),-4+9*Math.cos(a)*Math.cos(e))
 sun.intensity=2.3*2**l.stops;sun.color.set(l.kelvin<6500?0xffbc82:0xffffff).lerp(new T.Color(l.kelvin<6500?0xffffff:0xaccfff),l.kelvin<6500?(l.kelvin-2700)/3800:(l.kelvin-6500)/2000)
 sun.shadow.radius=l.source==='Hard sun'?1:4
 const u=t+(c.ease||0)*(t*t*(3-2*t)-t)
 const arc=(c.arc||0)*u*Math.PI/180,[ox,oz]=plan.objects[0].a
 const cx=ox*(1-Math.cos(arc))+oz*Math.sin(arc)+u*c.travel
 const forward=oz*(1-Math.cos(arc))-ox*Math.sin(arc)+u*c.dolly
 cam.position.set(cx,c.height,-forward)
 cam.fov=360/Math.PI*Math.atan(10.125/c.lens)
 const track=motionMode()==='tracking'||c.center
 cam.lookAt(track?actor.position.x:0,c.target,track?actor.position.z:-plan.meters[1]);cam.updateProjectionMatrix();cam.updateMatrixWorld()
 if(override){
  cam.position.set(...override.position);cam.lookAt(...override.aim)
  cam.fov=360/Math.PI*Math.atan(10.125/override.lens);cam.updateProjectionMatrix()
  lines.visible=rig.visible=helper.visible=grid.visible=false
  preview.render(scene,cam)
  return
 }
 rig.position.copy(cam.position);rig.quaternion.copy(cam.quaternion)
 const pos=[]
 for(const side of [-1,1]){
 const end=new T.Vector3(side,-.4,.5).unproject(cam).sub(cam.position)
 end.multiplyScalar((-plan.meters[3]-cam.position.z)/end.z).add(cam.position)
 pos.push(...cam.position.toArray(),...end.toArray())
 }
 rays.geometry.dispose();rays.geometry=new T.BufferGeometry();rays.geometry.setAttribute('position',new T.Float32BufferAttribute(pos,3))
 helper.setFromObject(objects[sel])
 lines.visible=rig.visible=helper.visible=grid.visible=false
 preview.render(scene,cam)
 if(mode!=='camera'){lines.visible=rig.visible=grid.visible=true;helper.visible=objects[sel].visible}
 main.render(scene,mode==='camera'?cam:mode==='top'?top:eye)
 $('tc').textContent='F'+String(frame).padStart(3,'0');$('scrub').value=frame
 $('lens').textContent=c.lens+' mm · 36 mm gate · '+(Math.atan(18/c.lens)*360/Math.PI).toFixed(1)+'° horizontal'
 const z=-actor.position.z
 $('cue').textContent=(z<=forward?'Actor at or behind the camera plane. ':z<plan.meters[0]||z>plan.meters[2]?'Actor outside performance zone. ':'')+'Actor depth '+z.toFixed(2)+' m. Pair floor markers, record actual distances and shoot the same setup clean. Confirm eyelines and physical contact.'
 dirty=false
}
function loop(time){if(playing){frame=Math.floor((time-begin)*.024)%144;dirty=true}if(dirty)draw();requestAnimationFrame(loop)}
new ResizeObserver(()=>dirty=true).observe($('view'))
function download(href,ext){const a=document.createElement('a');a.href=href;a.download=plan.shot+ext;a.click()}
$('save').onclick=()=>download('data:application/json;charset=utf-8,'+encodeURIComponent(JSON.stringify(plan,null,2)),'.json')
$('still').onclick=()=>{draw();download($('cam').toDataURL(),'_F'+frame+'.png')}
$('load').onclick=()=>$('file').click()
$('file').onchange=async e=>{try{let data=JSON.parse(await e.target.files[0].text());await api('validate',data);plan=data;setPose('a');change()}catch(error){tell(error.message)}}
async function api(url,data){let r=await fetch(url,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});let z=await r.json();if(z.error)throw Error(z.error);return z}
$('report').onclick=async()=>{try{let z=await api('save',plan);task=z.task;$('agent').draggable=true;$('state').textContent=z.id;tell('Saved '+z.id+' · '+z.path+' · '+z.notes.join(' '))}catch(e){tell(e.message)}}
$('agent').ondragstart=e=>{if(!task){e.preventDefault();return}e.dataTransfer.setData('text/plain',task)}
$('agent').onclick=()=>tell(task?'Drag this task into Perplexity Local.':'Save your plan first.')
$('agent').draggable=false;sync();requestAnimationFrame(loop)
$('remix').onclick=async()=>{
 $('remix').disabled=true
 try{let z=await api('render',plan);location.href='passage.html#'+z.id}
 catch(e){tell(e.message);$('remix').disabled=false}
}
if(location.hash==='#passage'){
 plan=await (await fetch('traveler.json')).json()
 setPose('a');change()
}

// Each camera session belongs to a single saved plan. Edits detach it.
let cineID='',cinePlan=null,cineTask='',cineTimer,cineOptions=null,cineDraw,revision=0
function cameraLabel(c){
 const turn=c.arc?Math.abs(c.arc)+'° arc '+(c.arc>0?'right':'left'):'Straight path'
 return turn+' · '+Math.round(c.ease*100)+'% easing · '+(c.center||motionMode()==='tracking'?'Actor aim':'Stage aim')
}
function setDirection(text){
 $('direction').value=text
 if(text.trim())plan.direction=text
 else delete plan.direction
 change()
}
$('direction').oninput=e=>setDirection(e.target.value)
$('arcIdea').onclick=()=>setDirection('Slow cinematic dolly in with a subtle left-to-right arc. Keep the actor centered, preserve full-body framing and ease into the final position.')
$('pushIdea').onclick=()=>setDirection('Move straight in slowly. Keep the full body centered, leave space around the feet and settle gently at the end.')
$('revealIdea').onclick=()=>setDirection('Pull back and arc to the left to reveal the set. Keep the subject readable and avoid foreground obstructions.')
$('clearIdea').onclick=()=>setDirection('')
let compareTimer=0
function pauseCompare(){
 cancelAnimationFrame(compareTimer);compareTimer=0
 $('cinePlay').textContent='▶ Compare motion'
}
$('cinePlay').onclick=()=>{
 if(compareTimer)return pauseCompare()
 stop()
 const start=performance.now()
 $('cinePlay').textContent='Ⅱ Pause'
 function tick(now){
  const f=Math.min(143,Math.floor(Math.max(0,now-start)*.024))
  if(+$('cineFrame').value!==f){$('cineFrame').value=f;previewCameras()}
  if(f<143)compareTimer=requestAnimationFrame(tick)
  else pauseCompare()
 }
 compareTimer=requestAnimationFrame(tick)
}
function resetCine(){
 pauseCompare()
 revision++
 clearTimeout(cineTimer);cancelAnimationFrame(cineDraw)
 if(cineID&&location.hash==='#'+cineID)history.replaceState(null,'',location.pathname)
 cineID='';cineTask='';cinePlan=null;cineOptions=null
 $('cineDrag').hidden=$('cineCompare').hidden=$('cineRestore').hidden=true
 $('cineStart').disabled=false;$('cineStart').textContent='Plan three cameras';$('cineText').textContent=''
}
function previewCameras(){
 if(!cineOptions)return
 const saved={plan,frame,clean,marker}
 try{
  frame=+$('cineFrame').value
  $('cineLabel').textContent='F'+frame+' / 143'
  clean=false;marker=false
  for(const [key,option] of Object.entries(cineOptions)){
   plan={...cinePlan,camera:option.camera}
   draw()
   $('cine'+key).getContext('2d').drawImage($('cam'),0,0,640,360)
  }
 }finally{
  plan=saved.plan;frame=saved.frame;clean=saved.clean;marker=saved.marker;draw()
 }
}
$('cineFrame').oninput=()=>{pauseCompare();cancelAnimationFrame(cineDraw);cineDraw=requestAnimationFrame(previewCameras)}
function useCamera(key){
 pauseCompare()
 plan=structuredClone(cinePlan)
 if(key)plan.camera=structuredClone(cineOptions[key].camera)
 stop();frame=+$('cineFrame').value;clean=false;marker=false
 $('clean').classList.remove('active');$('marks').classList.remove('active')
 sync();change(true);view('camera')
 $('cineRestore').hidden=!key
 $('state').textContent=key?'Camera '+key+' applied · Export plan to keep it':'Original camera restored'
 $('view').scrollIntoView({block:'center'})
}
$('cineRestore').onclick=()=>useCamera(null)
function showOptions(data){
 stop()
 cineOptions=data.options
 $('cineCompare').hidden=false;$('cineCards').replaceChildren()
 for(const [key,{camera:c,metrics:m,prompt,conflicts=[],derived_from}] of Object.entries(cineOptions)){
  const card=document.createElement('article')
  $('cineCards').append(card)
  const add=(tag,str)=>{const el=document.createElement(tag);el.textContent=str;card.append(el);return el}
  if(key===data.choice&&!conflicts.length)card.className='pick'
  add('b',key+' · '+c.lens+' mm'+(key===data.choice?(conflicts.length?' · Agent pick':' · Suggested'):''))
  if(derived_from)add('p','Studio variant · Reversed the arc of '+derived_from+'.').className='metric'
  if(conflicts.length)add('p',conflicts.join(' ')).style.color='#ffbc68'
  if(m.path_x_forward_m){
   const dx=m.path_x_forward_m['143'][0]
   add('p',dx===0?'No net lateral shift':Math.abs(dx*100).toFixed(1)+' cm '+(dx>0?'right':'left')+' at F143')
  }
  const canvas=add('canvas','');canvas.width=640;canvas.height=360;canvas.id='cine'+key
  add('small','Height '+c.height+' m · Aim '+c.target+' m')
  add('p','Track '+c.travel+' m · Dolly '+c.dolly+' m')
  if(c.arc!==undefined)add('p',cameraLabel(c))
  if(m.path_length_m!==undefined)add('p',m.path_length_m+' m path · '+m.max_actor_offset_pct+'% max horizontal offset').className='metric'
  const g=m.min_margin_pct
  add('p','Head '+g.head.value+'% · Feet '+g.feet.value+'% · Side '+g.side.value+'% · Look room '+g.look_room.value+'%')
  const risk=Object.entries(m.possible_occlusion)
  add('p',m.cropped_frames+' frames at crop risk · '+(risk.map(([label,x])=>label+' overlap risk from F'+x.first).join(', ')||'No proxy overlap detected'))
  const cue=m.first_crop??risk[0]?.[1].first??g.head.frame
  add('button','Inspect F'+cue).onclick=()=>{pauseCompare();$('cineFrame').value=cue;previewCameras()}
  const use=add('button','Apply '+key);use.className='gold';use.onclick=()=>useCamera(key)
  const details=add('details',''),summary=document.createElement('summary')
  summary.textContent='Production prompt';details.append(summary,document.createTextNode(prompt))
  add('button','Download prompt ↓').onclick=()=>download('data:text/plain;charset=utf-8,'+encodeURIComponent(prompt),'_camera_'+key+'.txt')
 }
 previewCameras()
}
async function watchCamera(id,restore=false){
 const rev=revision
 try{
  const response=await fetch(id+'/cine')
  if(!response.ok)throw Error('Camera plan unavailable.')
  const z=await response.json()
  if(rev!==revision)return
  if(restore){
   plan=z.plan;setPose('a')
   $('cineBox').scrollIntoView({block:'center'})
  }
  $('cineStart').textContent='New camera session'
  cinePlan=z.plan;cineTask=z.task
  const data=z.data
  $('cineDrag').hidden=!!data.decision
  $('cineText').textContent=data.decision?
    (data.choice==='hold'?'Hold for review':'Suggested camera '+data.choice)+' · '+data.reason:
    data.options?'Compare the camera previews while Perplexity reviews the measurements.':id+' · Drag the mint button into Perplexity Local and press Send. Keep this tab open.'
  const flagged=data.options?.[data.choice]?.conflicts
  if(flagged?.length){
   const alt=data.options[data.choice+'+']
   $('cineText').textContent='Review required · Perplexity chose '+data.choice+'. '+flagged.join(' ')+(alt?' Compare '+data.choice+'+ below. Only the arc sign changed.':'')
   const detail=document.createElement('details'),title=document.createElement('summary')
   title.textContent='Original agent reasoning'
   detail.append(title,document.createTextNode(data.reason))
   $('cineText').append(detail)
  }
  if(data.options&&(!cineOptions||data.decision))showOptions(data)
  if(!data.decision)cineTimer=setTimeout(()=>watchCamera(id),2000)
 }catch(err){if(rev===revision)$('cineText').textContent=err.message+' Reload to resume.'}
}
$('cineStart').onclick=async()=>{
 resetCine()
 const rev=revision
 $('cineStart').disabled=true
 try{
  const z=await api('save',plan)
  if(rev!==revision)return
  cineID=z.id;history.replaceState(null,'','#'+cineID)
  await watchCamera(cineID)
 }catch(err){if(rev===revision)$('cineText').textContent=err.message}
 finally{if(rev===revision)$('cineStart').disabled=false}
}
$('cineDrag').ondragstart=e=>e.dataTransfer.setData('text/plain',cineTask)
if(/^#st-[0-9a-f]{10}$/.test(location.hash)){
 cineID=location.hash.slice(1)
 watchCamera(cineID,true)
}

import {installBoard} from './board.js'
installBoard({api,read:()=>plan,stop,tell,restore:()=>draw(),
 load:p=>{plan=p;setPose('a');change()},
 paint:(canvas,shot)=>{
  const saved=[frame,marker,clean]
  try{
   frame=shot.frame;marker=clean=false;draw(shot)
   canvas.getContext('2d').drawImage($('cam'),0,0,canvas.width,canvas.height)
  }finally{[frame,marker,clean]=saved}
 }
})
