"""Shot-local performance-weighted refinement. Only the take is transformed."""
from pathlib import Path
import json,os,subprocess,sys
from collections import Counter
import numpy as np
import cv2 as cv
import conform as c
from remix import put,load

WEIGHT={'eyes':6.,'lips':6.,'face':4.,'fingers':4.,'hands':3.,'contact':2.,'body':2.,'context':.6}


def detect(d):
    python=os.environ.get('CREATIVE_LANDMARK_PYTHON')
    config=Path(__file__).with_name('priority-python.local')
    if not python:python=config.read_text().strip() if config.is_file() else sys.executable
    c.check(Path(python).is_absolute() and Path(python).is_file(),'Set CREATIVE_LANDMARK_PYTHON to an absolute interpreter path.')
    env=dict(os.environ,MPLCONFIGDIR=str(d/'mpl'))
    c.progress(d,'Finding face, hand and body landmarks')
    with (d/'model.log').open('w') as log:
        r=subprocess.run([python,'-IB',Path(__file__).with_name('landmarks.py'),d],env=env,stdout=log,stderr=log)
    if r.returncode:raise ValueError('Performance Priority requires local MediaPipe Solutions with bundled model files. See README or choose standard Auto conform.')


def sites(m,w,h):
    for face in m['faces']:
        for key in ('eyes','lips','face'):
            for x,y in face[key]:yield key,x*w,y*h
    for hand in m['hands']:
        for i,(x,y) in enumerate(hand):
            if i in (4,8,12,16,20):
                yield 'fingers',x*w,y*h
                u,v=hand[i-1]
                yield 'contact',(x+1.4*(x-u))*w,(y+1.4*(y-v))*h
            else:yield 'hands',x*w,y*h
    for x,y in m['body'].values():yield 'body',x*w,y*h


def displacement(a,b,x,y):
    tpl=a[y-15:y+16,x-15:x+16]
    if tpl.std()<5:return None
    result=cv.matchTemplate(b[y-23:y+24,x-23:x+24],tpl,cv.TM_CCOEFF_NORMED)
    _,score,_,(u,v)=cv.minMaxLoc(result)
    if score<.75 or min(u,v)<1 or max(u,v)>15:return None
    def sub(p,q,r):
        k=float(p)-2*float(q)+float(r)
        return 0 if k>=-1e-6 else .5*(float(p)-float(r))/k
    dx=sub(*result[v,u-1:u+2]);dy=sub(*result[v-1:v+2,u])
    result[v-1:v+2,u-1:u+2]=-1
    if result.max()>score-.02:return None
    return 8-u-dx,8-v-dy


def sample(args):
    a,b,marks,row=args
    h,w=a.shape
    b=cv.warpAffine(b,np.array(row['affine']),(w,h),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
    points=list(sites(marks,w,h))
    extra=cv.goodFeaturesToTrack(a,80,.012,28)
    if extra is not None:
        points.extend(('context',x,y) for x,y in extra[:,0])
    out=[];seen=set()
    for group,x,y in points:
        x,y=round(float(x)),round(float(y))
        if min(x,y,w-x,h-y)<24 or (x//10,y//10) in seen:continue
        seen.add((x//10,y//10))
        q=displacement(a,b,x,y)
        if q is not None:out.append([group,x,y,*q])
    return out


def observations(d,files,rows,meta):
    from contextlib import ExitStack,closing
    def pairs():
        # native grayscale samples, reusing the selected frame clock
        with ExitStack() as stack:
            a,b=[stack.enter_context(closing(c.fa.decode(p,m["w"],m["h"],True))) for p,m in zip(files,meta)]
            j=-1
            with (d/'landmarks.jsonl').open() as f:
                for i,row in enumerate(rows):
                    while j<row['ai_frame']:take=next(b);j+=1
                    m=json.loads(next(f))
                    c.check(m['frame']==i,'Landmark clock mismatch')
                    yield next(a),take,m,row
    samples=[]
    for i,data in enumerate(c.bounded(sample,pairs(),6)):
        if i%15==0:c.progress(d,'Testing priority regions',i,len(rows))
        samples.append(data)
    put(d,'samples.json',samples)
    return samples


def weights(data):
    return np.array([WEIGHT[r[0]] for r in data])


def solve(data,w,h,similarity):
    """Robust IRLS translation or regularized similarity around image center."""
    a=np.asarray([row[1:] for row in data])
    if len(a)<4:return None
    x=(a[:,0]-w/2)/w;y=(a[:,1]-h/2)/w
    z=np.zeros_like(x);o=z+1
    X=np.stack((np.stack((o,z,x,-y),axis=1),np.stack((z,o,y,x),axis=1)),axis=1)
    if not similarity:X[:,:,2:]=0
    Y=a[:,2:]
    p=np.zeros(4);wt=weights(data)
    for _ in range(4):
        error=np.linalg.norm(Y-X@p,axis=1)
        g=wt/np.maximum(.35,error)
        H=X.reshape(-1,4);B=H.T*np.repeat(g,2)
        p=np.linalg.solve(B@H+np.diag([.025,.025,.75,.75]), B@Y.flatten())
    if np.linalg.norm(p[:2])>5 or np.linalg.norm(p[2:])>12:return None
    return p


def correction(p,w,h):
    dx,dy,s,a=p
    return np.array([[1+s/w,-a/w,dx-.5*s+.5*h*a/w],[a/w,1+s/w,dy-.5*a-.5*h*s/w],[0,0,1]])


def smooth(raw):
    path=[]
    for i in range(len(raw)):
        q=[v for v in raw[max(0,i-2):i+3] if v is not None]
        if not q:path.append(np.zeros(4));continue
        median=np.median(q,axis=0)
        diff=raw[i]-median if raw[i] is not None else np.zeros(4)
        path.append(median+.65*diff*min(1,.8/max(.001,np.linalg.norm(diff[:2]))))
    return path


def assess(data,transform):
    if not data:return None
    a=np.asarray([r[1:] for r in data])
    # x = reference point; x - delta = location on baseline
    b=(a[:,:2]-a[:,2:])@transform[:2,:2].T+transform[:2,2]
    return float(np.average(np.minimum(4,np.linalg.norm(a[:,:2]-b,axis=1)),weights=weights(data)))


def refine(meta,rows,shots,samples):
    w,h=meta[0]['w'],meta[0]['h']
    counts=Counter()
    for shot in shots:
        s,e=shot['start'],shot['end']
        segment=samples[s:e];n=e-s
        base=[np.vstack((r['affine'],[0,0,1])) for r in rows[s:e]]
        identity=np.diag([w/meta[1]['w'],h/meta[1]['h'],1.])
        audit=[v[2::3] for v in segment]
        train=[[x for j,x in enumerate(v) if j%3!=2] for v in segment]
        paths={'baseline':[np.eye(3)]*n,'original':[identity@np.linalg.inv(m) for m in base]}
        for name,sim in [('translate',False),('similarity',True)]:
            track=smooth([solve(v,w,h,sim) for v in train])
            paths[name]=[correction(p,w,h) for p in track]
        scores={}
        for name,path in paths.items():
            errs=[assess(v,M) for v,M in zip(audit,path) if len(v)>=2]
            if len(errs)<max(3,.5*n):continue
            scores[name]=round(float(np.mean(errs)+.20*np.percentile(errs,90)),5)
        choice='baseline'
        if scores:
            best=min(scores,key=scores.get)
            if scores[best]+.008<scores['baseline']:choice=best
        matrices=[P@M for P,M in zip(paths[choice],base)]
        zoom=max(c.crop_needed(m[:2],w,h) for m in matrices) if (w,h)==(meta[1]['w'],meta[1]['h']) else max(c.crop_needed(m[:2]@np.linalg.inv(identity),w,h) for m in matrices)
        if zoom>1.10:
            choice='baseline';matrices=base;zoom=shot['zoom']
        action={'baseline':'align' if shot['method'] in ('constant','drift') else 'keep','original':'rollback','translate':'retry translation','similarity':'retry similarity'}[choice]
        counts[action]+=1
        shot.update(action=action,scores=scores,zoom=round(zoom,6),priority_sites=sum(r[0]!='context' for v in segment for r in v))
        if not scores:shot['manual']=True
        for i,M in enumerate(matrices,s):
            r=rows[i]
            q=M@np.linalg.inv(identity)
            center=np.array([(w-1)/2,(h-1)/2,1])
            dx,dy,_=q@center-center
            r.update(action=action,affine=M[:2].tolist(),zoom=zoom,dx=float(dx),dy=float(dy),
                     scale=float(np.linalg.norm(q[:2,0])),angle=float(np.degrees(np.arctan2(q[1,0],q[0,0]))),
                     priority_sites=sum(v[0]!='context' for v in samples[i]))
            if not scores or not r['priority_sites']:r['flags']=(r['flags']+' MANUAL').strip()
    return dict(actions=dict(counts),sites=dict(Counter(v[0] for data in samples for v in data)),frames_with_priority=sum(bool(r['priority_sites']) for r in rows))


def refine_case(d,files,meta,rows,shots):
    detect(d)
    data=observations(d,files,rows,meta)
    put(d,'adaptive.json',refine(meta,rows,shots,data))


def baseline_for(d,meta,rows):
    for prior in sorted(d.parent.glob('cf-*')):
        if prior==d or prior.is_symlink() or not (prior/'results.json').is_file():continue
        info=load(prior,'results.json')
        if info.get('warp') or bool(info.get('adaptive'))!=(d/'warp.json').is_file() or info['sources']!=meta:continue
        path=prior/'matched.mov'
        if path.is_symlink() or not path.is_file():continue
        if [r['ai_frame'] for r in load(prior,'checked.json')]!=[r['ai_frame'] for r in rows]:continue
        if c.fa.sha(path)==info['outputs']['matched.mov']:return prior
    return None


def paired(pics,fit,marks):
    a,b,z=pics;h,w=a.shape;by={}
    def check(k,x,y):
        if min(x,y,w-x,h-y)<24:return
        p=a[y-15:y+16,x-15:x+16]
        if p.std()<5:return
        errs=[c.correlate(p,img[y-23:y+24,x-23:x+24]) for img in (b,z)]
        if None not in errs:by.setdefault(k,[]).append(errs)
    if fit:
        pts=[]
        for x,y in fit['ref']:
            u,v=round((x+.5)*w/960-.5),round((y+.5)*h/540-.5)
            if any((u-i)**2+(v-j)**2<144 for i,j in pts):continue
            n=len(by.get('native',[]))
            check('native',u,v)
            if len(by.get('native',[]))>n:pts.append((u,v))
            if len(pts)>=32:break
    # Region checks use exactly the same plate locations on both decodes.
    for k,x,y,*_ in marks[2::3]:check(k,x,y)
    return {k:[len(v),*np.median(v,axis=0).round(4).tolist()] for k,v in by.items() if k!='native' or len(v)>=4}


def compare(d,files,meta,rows,fits):
    from contextlib import ExitStack
    base=baseline_for(d,meta,rows)
    samples=load(d,'samples.json')
    w,h=meta[0]['w'],meta[0]['h']
    caps=[]
    with ExitStack() as stack:
        for path in (files[0],base/'matched.mov' if base else files[1],d/'matched.mov'):
            cap=cv.VideoCapture(str(path),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,3])
            stack.callback(cap.release)
            c.check(cap.isOpened(),'Missing comparison movie')
            caps.append(cap)
        def read(k):
            ok,bgr=caps[k].read()
            c.check(ok,'Incomplete comparison decode')
            if bgr.shape[:2]!=(h,w):bgr=cv.resize(bgr,(w,h))
            return cv.cvtColor(bgr,cv.COLOR_BGR2GRAY)
        def source():
            j=-1
            for i,r in enumerate(rows):
                while j<(i if base else r['ai_frame']):
                    b=read(1);j+=1
                yield (read(0),b,read(2)),fits[i],samples[i]
        evidence=[]
        for i,data in enumerate(c.bounded(lambda item:paired(*item),source(),6)):
            if i%40==0:c.progress(d,'Comparing the same native patches',i,len(rows))
            evidence.append(data)
            rows[i]['paired']=data.get('native')
    put(d,'paired.json',evidence)
    put(d,'checked.json',rows)
    stats=load(d,'adaptive.json')
    stats['comparison']='Adaptive conform' if base and (d/'warp.json').is_file() else 'Auto conform' if base else 'Raw AI'
    stats.update(reference=base.name if base else 'unconformed AI',regions={})
    for key in ['native',*WEIGHT]:
        table=np.array([v[key] for v in evidence if key in v])
        if not len(table):continue
        a=table[:,1];b=table[:,2]
        stats['regions'][key]=dict(frames=len(a),sites=int(sum(table[:,0])),before=round(float(np.median(a)),4),
            after=round(float(np.median(b)),4),p95_before=round(float(np.percentile(a,95)),4),
            p95_after=round(float(np.percentile(b,95)),4),better=int(sum(b<a)),worse_025=int(sum(b>a+.25)))
    stats['scope']='Shared plate patch locations, median across matched frames. Regions use validation sites, not an independent test set. Contact means near fingertips. Context is generic detail. No subject mask, prop identification or pixel lock.'
    put(d,'adaptive.json',stats)
