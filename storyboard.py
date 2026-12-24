"""Single-performer coverage. All angles sample the same source clock."""
import fcntl
import math
import re

import remix
from stageplan import coverage

# Lens, horizontal offset, camera height, distance, aim height
ANGLES = {
    'wide': (22, -1.8, 2.1, 4.5, .88),
    'master': (28, 0, 1.38, 3.25, .88),
    'medium': (45, -.55, 1.4, 2.6, 1.27),
    'close': (65, .27, 1.57, 1.8, 1.55),
    'ots': (28, 0, 1.75, .92, .32),
    'reverse': (36, 0, 1.22, .65, 1.22),
    'insert': (55, .5, .77, 2.52, .3),
    'hero': (32, -.68, .48, 3.48, .95),
}
EXAMPLE = 'wide:24 master:24 medium:18 close:12 ots:18 reverse:18 insert:12 hero:18'.split()


def point(obj, f):
    return [a+(b-a)*f/143 for a,b in zip(obj['a'],obj['b'])]


def camera(p, angle, f, move, u):
    x,d,_ = point(p['objects'][0], f)
    q,r,_ = point(p['objects'][3], f)
    lens,off,h,dist,aim = ANGLES[angle]
    if angle == 'insert':
        x,d = q,r
    start = [x+off,h,-d+dist]
    if angle in ('ots','reverse'):
        length = math.hypot(q-x,d-r)
        if length < .5:
            raise ValueError('Separate actor and crate by at least 0.5 m for shoulder coverage.')
        dx,dz = (q-x)/length,(d-r)/length
        if angle == 'ots':
            start = [x-dist*dx-.57*dz,h,-d-dist*dz+.57*dx]
            x,d = q,r
        else:
            start = [q+dist*dx-.55*dz,h,-r+dist*dz+.55*dx]
    target = [x,aim,-d]
    if move == 'push':
        start = [v+(w-v)*.10*u for v,w in zip(start,target)]
    if move == 'slide':
        start[0] += .32*(u-.5)
    return dict(frame=f,position=start,aim=target,lens=lens)


def build(p, specs):
    if not isinstance(specs,list) or not 3 <= len(specs) <= 8:
        raise ValueError('Use 3 to 8 shot entries.')
    rows = []
    first = 0
    for spec in specs:
        m = re.fullmatch(r'([a-z]+):([0-9]{1,3})(?::(follow|push|slide|hold))?',str(spec))
        if not m or m[1] not in ANGLES or not 6 <= int(m[2]) <= 144:
            raise ValueError('Use angle:frames:move, e.g. wide:48:hold. Minimum 6 frames. Moves: hold, follow, push, slide.')
        angle,n,move = m[1],int(m[2]),m[3] or 'follow'
        end = first+n
        if end > 144:
            raise ValueError('Total must be 144 frames.')
        if move == 'hold':
            tripod = camera(p,angle,first,move,0)
            path = [dict(tripod,frame=f) for f in range(first,end)]
        else:
            path = [camera(p,angle,f,move,(f-first)/(n-1)) for f in range(first,end)]
        motion = 'locked camera and aim, action continues' if move=='hold' else move+' relative to the subject'
        subject = {'ots':'over the actor’s shoulder toward the crate','insert':'crate detail',
                   'reverse':'from the crate toward the actor'}.get(angle,'actor')
        prompt = (f"{angle.upper()} • {subject}, {path[0]['lens']} mm, {motion}. "
                  f"Match {p['light']['source']} at {p['light']['kelvin']} K. "
                  f"Preserve blocking, pose and props from F{first} through F{end-1}.")
        rows.append(dict(angle=angle,start=first,end=end,frames=n,move=move,
                         lens=path[0]['lens'],path=path,prompt=prompt))
        first = end
    if first != 144:
        raise ValueError(f'Total must be 144 frames. Received {first}.')
    return dict(shot=p['shot'],fps=24,rows=rows,clearance=False,
                scope='Previs only. End exclusive. Camera XYZ in metres, negative Z into set. Verify sightlines, axis and occlusion.')


def state(d):
    return {k:remix.load(d,'board-'+k+'.json') for k in ('plan','review')
            if (d/('board-'+k+'.json')).is_file()}


def command(d,p,args,event):
    with (d/'board.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        data = state(d)
        if args == ['brief']:
            out = dict(case=d.name,stage=coverage(p),lenses_mm={k:v[0] for k,v in ANGLES.items()},
                       plan=data.get('plan'),review=data.get('review'),
                       workflow='Choose 3–8 shots for a readable six-second edit. Run board plan ANGLE:FRAMES:MOVE ... with total exactly 144 frames, each at least 6. Separate shots with spaces, e.g. board plan wide:60:push medium:48:hold close:36:follow. Use hold for a fixed tripod with ongoing action. Other moves are follow, push or slide relative to subject. OTS looks from actor to crate. Reverse looks back. One actor. Resume any saved plan. Then board review "English rationale, source frames and manual checks". Planning data only. Stop if reviewed.')
        elif args[:1] == ['plan'] and not data:
            # Split only received arguments. Never interpret shell syntax.
            shots = re.split(r'[\s,;]+', ' '.join(args[1:]).strip(' ,;'))
            out = build(p,shots)
            for row in out['rows']:
                path = row.pop('path')
                row.update(camera_in=path[0],camera_last=path[-1])
            remix.put(d,'board-plan.json',out)
        elif (len(args)==2 and args[0]=='review' and 1<=len(args[1].strip())<=3000
              and 'plan' in data and 'review' not in data):
            out = dict(decision='needs_review',clearance=False,notes=args[1])
            remix.put(d,'board-review.json',out)
        else:
            raise ValueError('Check board brief. A saved plan and review cannot be overwritten.')
        event(d,'board-'+args[0],out)
        return out
