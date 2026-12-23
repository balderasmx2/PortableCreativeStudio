"""Offline camera comparisons. Project proxy landmarks in the stage camera basis."""
import fcntl
import math
import re
from remix import load, put
from stageplan import validate, coverage, mode, motion_note, camera_position, follows, path_note

FIELDS = ('lens','height','target','travel','dolly')
SCOPE = ('F0 is the first frame. F143 is the last. Proxy landmarks only. '
         'Negative margins indicate cropped landmarks. Prop boxes can overstate occlusion. '
         'Look room uses body yaw, not eye tracking. No footage or clearance.')


def pose(obj,t):
    return [(1-t)*a+t*b for a,b in zip(obj['a'],obj['b'])]


def landmarks(yaw):
    cs,sn=math.cos(yaw),math.sin(yaw)
    yield 'head',0,1.772,0
    yield 'face',.12*sn,1.59,.12*cs
    for sign in (-1,1):
        for part,x,y,z in [('hand',sign*.317,.925,.193),('shoulder',sign*.28,1.36,0)]:
            yield part,x*cs+z*sn,y,z*cs-x*sn
        for x in (sign*.15-.075,sign*.15+.075):
            for z in (sign*.09-.087,sign*.09+.187):
                yield 'foot',x*cs+z*sn,.003,z*cs-x*sn


def hit(origin,point,box):
    # Intersect a camera-to-landmark segment with a yawed proxy volume.
    x,z,a,w,h,d=box
    cs,sn=math.cos(a),math.sin(a)
    def local(v):
        return ((v[0]-x)*cs-(v[2]+z)*sn,v[1],(v[0]-x)*sn+(v[2]+z)*cs)
    start,end=0,1
    for u,v,(lo,hi) in zip(local(origin),local(point),[(-w,w),(0,h),(-d,d)]):
        if abs(v-u)<1e-10:
            if not lo<=u<=hi:return False
            continue
        t1,t2=sorted(((lo-u)/(v-u),(hi-u)/(v-u)))
        start,end=max(start,t1),min(end,t2)
        if start>end:return False
    return True


def measure(p,c):
    validate(dict(p,camera=c))
    margins={k:(float('inf'),0) for k in ('head','feet','side','look_room')}
    hits={}
    cropped=[]
    path=[]
    drift=[]
    for frame in range(144):
        t=frame/143
        cx,forward=camera_position(p,c,t)
        path.append((cx,forward))
        origin=(cx,c['height'],-forward)
        x,z,turn=pose(p['objects'][0],t)
        ax,az=(x,z) if follows(p,c) else (0,p['meters'][1])
        a,b,d=ax-origin[0],c['target']-origin[1],-az-origin[2]
        r=math.hypot(a,d)
        if r<1e-6 or d>=0:raise ValueError('Keep the dolly behind the camera target.')
        a,b,d=[v/math.hypot(a,b,d) for v in (a,b,d)]
        rx,rz=-d/math.hypot(a,d),a/math.hypot(a,d)
        depth=a*(x-cx)+b*(c['target']-c['height'])+d*(-z+forward)
        if depth<=.05:raise ValueError('Actor crosses the near plane. Reduce dolly travel.')
        drift.append(abs((rx*(x-cx)+rz*(-z+forward))*c['lens']/depth/36))
        angle=math.radians(turn)
        props=[]
        for obj,dims in zip(p['objects'][1:],[(1.125,1.02,.36),(.42,2,.42),(.33,.60,.315)]):
            px,pz,pa=pose(obj,t)
            props.append((obj['label'],(px,pz,math.radians(pa),*dims)))
        def record(key,value):
            margins[key]=min(margins[key],(value,frame))
        for part,dx,y,dz in landmarks(angle):
            point=(x+dx,y,-z+dz)
            u,v,w=[k-m for k,m in zip(point,origin)]
            depth=a*u+b*v+d*w
            if depth<=.05:raise ValueError('Actor crosses the near plane. Reduce dolly travel.')
            scale=c['lens']/depth
            sx=.5+(rx*u+rz*w)*scale/36
            sy=.5-(-rz*b*u+(rz*a-rx*d)*v+rx*b*w)*scale/20.25
            if part=='head':record('head',sy)
            if part=='foot':record('feet',1-sy)
            if part=='face':
                facing=rx*math.sin(angle)+rz*math.cos(angle)
                record('look_room',1-sx if facing>=0 else sx)
            record('side',min(sx,1-sx))
            if not (0<=sx<=1 and 0<=sy<=1):
                if not cropped or cropped[-1]!=frame:cropped.append(frame)
                continue
            for name,box in props:
                if hit(origin,point,box):
                    info=hits.setdefault(name,dict(first=frame,last=-1,count=0))
                    if info['last']!=frame:info.update(last=frame,count=info['count']+1)
    return dict(path_x_forward_m={str(f):[round(v,3) for v in path[f]] for f in (0,72,143)},
                path_length_m=round(sum(math.dist(a,b) for a,b in zip(path,path[1:])),3),
                max_actor_offset_pct=round(max(drift)*100,2),
                min_margin_pct={k:dict(value=round(v*100,2),frame=f) for k,(v,f) in margins.items()},
                cropped_frames=len(cropped),first_crop=cropped[0] if cropped else None,possible_occlusion=hits)


def prompt(p,c):
    obj=p['objects'][0]
    def mark(x):
        return f'X {x[0]} m, depth {x[1]} m, yaw {x[2]} degrees'
    light=p['light']
    return (f"One continuous 6-second 16:9 shot at 24 fps. Preserve the original performance from "
            f"{mark(obj['a'])} to {mark(obj['b'])}. Keep all props and timing consistent. "
            f"Use a {c['lens']} mm lens on a 36 mm gate at {c['height']} m height. "
            f"Track X {c['travel']} m (positive right), dolly {c['dolly']} m (positive forward), "
            f"aim height {c['target']} m. {motion_note(p)} {path_note(p,c)} "
            f"{light['source']} key at {light['direction']} degrees azimuth, {light['elevation']} degrees elevation, "
            f"{light['kelvin']} K, {light['stops']} stops. Keep the head and feet visible. No cuts or retiming.")


def state(d):
    return load(d,'cine.json') if (d/'cine.json').exists() else {}


DESIGN = ('Use the director note only for cinematography. Propose three distinct, feasible moves. '
          'Run cine design with three space-separated groups A B C. Each group is eight comma-separated numbers '
          'lens_mm,height_m,aim_height_m,track_x_m,dolly_forward_m,arc_degrees,ease,center '
          'within 16..100,0.3..3,0.3..2,-2..2,-1..1,-35..35,0..1,0 or 1. '
          'Positive arc or track moves right. Dolly adds forward distance to the orbit. '
          'Ease 1 gives smooth starts and stops. Center 1 follows the actor without changing its pose. '
          'Tracking mode always follows. Compare max_actor_offset_pct (horizontal subject center), '
          'path, margins and obstructions against the note. Then run cine choose A|B|C|hold "English reason with frames and a visual check". '
          'Hold if none fits. No clearance.')

def design(values):
    rows=[row.split(',') for row in values]
    if len(rows)!=3 or any(len(row)!=8 for row in rows):
        raise ValueError('Use cine design with three groups of eight comma-separated numbers.')
    return [dict(zip(FIELDS+('arc','ease','center'),map(float,row))) for row in rows]

def constraints(p):
    """Recognize explicit, positive camera cues only. Other direction remains editorial."""
    text=re.sub(r'[-‐‑–—]+',' ',p.get('direction','').lower())
    text=' '.join(text.split())
    if re.search(r"\b(no|not|never|avoid|without|except|don't|instead)\b",text):
        return {}
    sides=[]
    for sign,word,other in [(1,'right','left'),(-1,'left','right')]:
        if re.search(rf'\b(?:{other} to {word} arc|arc (?:to (?:the )?)?{word}|arc (?:from )?{other} to {word})\b',text):
            sides.append(sign)
    rules={}
    if len(sides)==1:rules['arc_sign']=sides[0]
    if re.search(r'\bfull body\b',text):rules['full_body']=True
    if re.search(r'\b(?:actor|subject|body) (?:centered|centred)\b',text):
        rules['centered']=True
    if 'dolly in' in text and 'dolly out' not in text:rules['dolly_in']=True
    if 'ease into' in text:rules['ease']=True
    return rules


def conflicts(rules,p,c,m):
    issues=[]
    sign=rules.get('arc_sign')
    if sign:
        points=[camera_position(p,c,f/143)[0] for f in range(144)]
        if sign*c.get('arc',0)<=0 or sign*(points[-1]-points[0])<=0 or any(
                sign*(b-a)<-1e-8 for a,b in zip(points,points[1:])):
            issues.append('Expected a '+('rightward' if sign>0 else 'leftward')+' arc throughout the shot.')
    if rules.get('full_body') and m['cropped_frames']:issues.append('Full-body crop risk.')
    if rules.get('centered') and m.get('max_actor_offset_pct',0)>1:issues.append('Actor drifts more than 1% from center.')
    if rules.get('dolly_in') and c['dolly']<=0:issues.append('Expected a forward dolly.')
    if rules.get('ease') and not c.get('ease'):issues.append('Missing ease into the final position.')
    return issues


def checked_options(p,data):
    # Derive checks for earlier sessions without rewriting the original decision.
    rules=constraints(p)
    if not rules or not data.get('options'):return data
    options={}
    extras={}
    for key,source in data['options'].items():
        if key.endswith('+'):continue
        c=source['camera']
        issues=conflicts(rules,p,c,source['metrics'])
        options[key]=dict(source,conflicts=issues)
        if len(issues)==1 and rules.get('arc_sign',0)*c.get('arc',0)<0:
            alt=dict(c,arc=-c['arc'])
            try:m=measure(p,alt)
            except ValueError:continue
            if not conflicts(rules,p,alt,m) and not m['possible_occlusion'] and not any(
                    r['camera']==alt for r in data['options'].values() if not r.get('derived_from')):
                extras[key+'+']=dict(camera=alt,metrics=m,prompt=prompt(p,alt),derived_from=key,conflicts=[])
    return dict(data,options={**options,**extras},checks=rules)


def command(d,p,args,event):
    op,*values=args or ['brief']
    with (d/'cine.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        data=state(d)
        if data.get('decision'):return data
        data=checked_options(p,data)
        if op=='brief' and not values:
            result=dict(case=d.name,plan=coverage(p),original=measure(p,p['camera']),scope=SCOPE,
                goal='Keep full body in frame with breathing room. Avoid foreground overlap. Preserve the performance.',
                instructions='Choose three distinct camera moves or framings. Run cine propose followed by 15 space-separated numbers, A then B then C. Each group is lens_mm (16..100), height_m (0.3..3), aim_height_m (0.3..2), travel_x_m (-2..2), dolly_forward_m (-1..1). Compare the returned evidence. Run cine choose A|B|C|hold "English reason citing frames, risks and a visual check". Hold if none is suitable. Stop on needs_review.',
                existing=data)
            if p.get('direction'):
                result.update(director_note=p['direction'],checks=constraints(p),
                              instructions=DESIGN+' Arc sign +1 requires positive degrees and rightward travel, -1 negative degrees and leftward travel. Do not choose options with conflicts. You may select an available Studio correction such as C+ by exact ID. Hold if all conflict.',
                              goal='Match the requested camera direction. Preserve the performance.')
        elif op=='design' or (op=='propose' and len(values)==15):
            if op=='propose' and p.get('direction'):raise ValueError(DESIGN)
            cameras=design(values) if op=='design' else [dict(zip(FIELDS,map(float,values[i:i+5]))) for i in (0,5,10)]
            def signature(c):
                return tuple(c[k] for k in FIELDS)+(c.get('arc',0),c.get('ease',0) if any(c.get(k) for k in ('travel','dolly','arc')) else 0,follows(p,c))
            if len({signature(c) for c in [p['camera'],*cameras]})!=4:
                raise ValueError('Provide three different alternatives to the original.')
            if data:
                if cameras==[data['options'][k]['camera'] for k in 'ABC']:return data
                raise ValueError('Use the recorded proposals or start a new plan.')
            options={k:dict(camera=c,metrics=measure(p,c),prompt=prompt(p,c)) for k,c in zip('ABC',cameras)}
            result=dict(case=d.name,frames=[0,143],scope=SCOPE,options=options,clearance=False)
            result=checked_options(p,result)
            put(d,'cine.json',result)
        elif op=='choose' and len(values)==2 and values[0] in ('A','B','C','A+','B+','C+','hold') and 20<=len(values[1].strip())<=1800:
            if not data:raise ValueError('Propose three cameras first.')
            key,reason=values
            if key!='hold':
                if key not in data['options']:raise ValueError('Unknown camera. Use an available ID or hold.')
                issues=data['options'][key].get('conflicts',[])
                if issues:
                    reason='Camera '+key+' conflicts with the brief. '+' '.join(issues)
                    data=dict(data,agent_choice=key,agent_reason=values[1])
                    key='hold'
            result=dict(data,choice=key,reason=reason,decision='needs_review',clearance=False)
            put(d,'cine.json',result)
        else:raise ValueError('Use cine brief, cine propose with 15 numbers, or cine choose A|B|C|hold "reason".')
        event(d,'cine-'+op,result)
        return result
