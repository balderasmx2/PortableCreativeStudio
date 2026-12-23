import math,re

def validate(p):
    def check(ok):
        if not ok:raise ValueError("Invalid blocking plan. Check shot, depths and controls.")
    def limits(obj,spec):
        check(isinstance(obj,dict) and obj.keys()==spec.keys())
        for key,(lo,hi) in spec.items():
            v=obj[key]
            check(type(v) in (float,int) and lo<=v<=hi)
    check(isinstance(p,dict) and set(p)-{'motion'}==set('schema shot meters objects camera light'.split()) and p['schema']=='portable-stage/1')
    check(re.fullmatch('[A-Za-z0-9 _-]{1,60}',p['shot']) and p['shot'].strip())
    m=p['meters']
    check(type(m)==list and len(m)==4 and all(type(v) in (float,int) and .5<=v<=9 for v in m) and all(a<b for a,b in zip(m,m[1:])))
    limits(p['camera'],dict(lens=(16,100),height=(.3,3),travel=(-2,2),dolly=(-1,1),target=(.3,2)))
    check(p['light']['source'] in ('Softbox','Window','Hard sun'))
    limits({k:v for k,v in p['light'].items() if k!='source'},dict(direction=(-180,180),elevation=(5,90),kelvin=(2700,8500),stops=(-3,3)))
    check(type(p['objects'])==list and len(p['objects'])==4)
    for o,l in zip(p['objects'],['Actor','Bench','Plant','Crate']):
        check(set(o)=={'label','a','b'} and o['label']==l)
        for pos in [o['a'],o['b']]:
            check(type(pos)==list and len(pos)==3)
            limits(dict(enumerate(pos)),{0:(-4,4),1:(.6,9),2:(-180,180)})
    if 'motion' in p:
        state=p['motion']
        check(type(state)==dict and set(state)=={'mode','held'})
        check(state['mode'] in ('lock','performance','tracking'))
        held=state['held']
        check(type(held)==dict and set(held)<={'Actor','Bench','Plant','Crate'})
        check(('Actor' in held)==(state['mode']=='lock'))
        for o in p['objects']:
            if o['label'] in held:
                b=held[o['label']]
                check(o['a']==o['b'] and type(b)==list and len(b)==3)
                limits(dict(enumerate(b)),{0:(-4,4),1:(.6,9),2:(-180,180)})
    return p

def mode(p):
    return p.get('motion',{}).get('mode','performance')

def motion_note(p):
    return {'lock':'Hold the actor fixed at pose A in world space. Camera movement can change framing.',
            'performance':'Preserve the planned A to B action. Aim at the second depth mark.',
            'tracking':'Track the actor laterally and in depth at the specified aim height. Preserve A to B timing.'}[mode(p)]

def coverage(p):
    c=p['camera'];a=p['objects'][0]
    warnings=[]
    for i in range(144):
        t=i/143
        x,d,_=[u+(v-u)*t for u,v in zip(a['a'],a['b'])]
        if d<=c['dolly']*t:warnings.append(i)
    return dict(motion=mode(p),direction=motion_note(p),locked_objects=list(p.get('motion',{}).get('held',{})),horizontal_fov=round(math.degrees(2*math.atan(18/c['lens'])),2),actor_at_or_behind_camera_z=warnings,objects=[dict(label=o['label'],**{k:dict(zip(('lateral_m','depth_m','yaw_degrees'),o[k])) for k in ('a','b')}) for o in p['objects']],camera=c,meters=p['meters'],frames=[0,143],note='A = F0, B = F143. Yaw is rotation. Planned positions only. Check framing and occlusion by eye.')

def report(p):
    return '\n'.join(['# '+p['shot'],'Planning only · 36 mm gate · 16:9 · F0–143 @ 24 fps',motion_note(p),'Camera '+str(p['camera']),'Key '+str(p['light']),'Paired floor marks from camera origin in metres']+[f'- {l} · {d} m' for l,d in zip(['Red foreground','Yellow performance','Green midground','Blue background'],p['meters'])]+['A → B · lateral metres, depth metres, yaw degrees']+[o['label']+' '+str(o['a'])+' → '+str(o['b']) for o in p['objects']]+['Confirm measured distances, lens, white balance and exposure. Use a neutral textured set. Capture the performance and a clean plate without marks, same light and repeatable camera path. Record contact shadows and a lighting reference.'])
