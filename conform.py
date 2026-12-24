"""Shot-aware maskless picture conform."""
from pathlib import Path
import json,sys,subprocess as sp, math,csv
from fractions import Fraction
import numpy as np
import cv2 as cv
import framealign as fa
from remix import put,load
from takes import check,probe
from concurrent.futures import ThreadPoolExecutor
from collections import deque

def bounded(fn,items,workers=6):
    with ThreadPoolExecutor(workers) as pool:
        q=deque()
        for item in items:
            q.append(pool.submit(fn,item))
            if len(q)>=workers*2:yield q.popleft().result()
        while q:yield q.popleft().result()

def progress(d,label,i=0,n=1):
    put(d,'progress.json',dict(phase=label,frame=i,total=n,clearance=False))

def extract(img):
    k,desc=cv.SIFT_create(nfeatures=1000,contrastThreshold=.018).detectAndCompute(img,None)
    thumb=cv.resize(img,(128,72),interpolation=cv.INTER_AREA)
    return np.float32([p.pt for p in k]),desc,thumb

def scan(path,d):
    d.mkdir()
    prev=None
    delta=[]
    for i,(pts,desc,t) in enumerate(bounded(extract,fa.decode(path,960,540,True),9)):
        if i%25==0:progress(d.parent,'Reading '+d.name,i,meta_count(path))
        delta.append(0 if prev is None else round(float(cv.absdiff(t,prev).mean()),3))
        prev=t
        np.savez(d/f'{i}.npz',pts=pts,desc=np.empty((0,128),np.uint8) if desc is None else desc.astype(np.uint8),thumb=t)
    put(d,'delta.json',delta)
    return delta

from functools import lru_cache
@lru_cache(4)
def meta_count(path):return probe(path)['frames']

def features(d,i):
    with np.load(d/f'{i}.npz') as z:
        pts,des=z['pts'],z['desc'].astype('f')
    return pts,np.sqrt(des/(des.sum(axis=1,keepdims=True)+1.e-6))


def fit(pair):
    (p,a),(q,b)=pair
    if min(len(p),len(q))<6:return None
    matches=cv.BFMatcher().knnMatch(a,b,k=2)
    candidates=sorted((m.distance/n.distance,m.queryIdx,m.trainIdx) for m,n in matches if m.distance<.83*n.distance)
    unique={}
    for _,i,j in candidates:unique.setdefault(j,i)
    if len(unique)<6:return None
    x=p[list(unique.values())];y=q[list(unique)]
    M,mask=cv.estimateAffinePartial2D(x,y,ransacReprojThreshold=2,maxIters=1000,confidence=.995)
    if M is None or mask.sum()<max(6,len(unique)*.15):return None
    x=x[mask.ravel()>0];y=y[mask.ravel()>0]
    if np.linalg.norm(np.ptp(x,axis=0))<45 or len(np.unique(x.round(),axis=0))<5:return None
    c=np.array([480.,270.])
    shift=M[:,:2]@c+M[:,2]-c
    angle=math.degrees(math.atan2(M[1,0],M[0,0]))
    scale=np.linalg.norm(M[:,0])
    if abs(angle)>8 or not .84<=scale<=1.18 or max(abs(shift))>100:return None
    return dict(params=[*shift,float(angle),float(scale)],matches=len(x),src=x.tolist(),ref=y.tolist())


def fit_all(d,idx):
    def one(item):
        i,j=item
        return fit((features(d/'ai',j),features(d/'plate',i)))
    result=[]
    for i,m in enumerate(bounded(one,enumerate(idx),8)):
        if i%50==0:progress(d,'Estimating camera drift',i,len(idx))
        result.append(m)
    put(d,'fits.json',result)
    return result


def cuts(delta):
    return [0]+[i for i,x in enumerate(delta) if i and x>20 and
                x>3*max(1,np.median(delta[max(0,i-5):i]+delta[i+1:i+6] or [0]))]+[len(delta)]


def signals(thumbs):
    x=np.array([cv.resize(cv.GaussianBlur(t,(5,5),1),(48,27)).ravel() for t in thumbs],np.float32)
    x-=x.mean(axis=0)
    return x/np.maximum(1,np.linalg.norm(x,axis=1,keepdims=True))


def temporal(a,b,ratio):
    n,m=len(a),len(b)
    check(n*m<=18000000,'Split long takes before conform.')
    i=np.arange(n)
    ideal=np.clip(np.rint(i*ratio).astype(int),0,m-1)
    x,y=signals(a),signals(b)
    sim=x@y.T
    distance=np.abs(np.arange(m)[None,:]-ideal[:,None])
    cost=1-sim+.006*distance
    cost[distance>max(36,abs(m-n*ratio)+5)]=1e4
    # Keep real frames. Penalize unnecessary retimes and drift from the source clock.
    prev=cost[0]
    parent=np.zeros((n,m),np.uint8)
    for k in range(1,n):
        step=ideal[k]-ideal[k-1]
        opts=[prev+.065*abs(step)]
        for j in range(1,min(m,12)):
            row=np.roll(prev,j)+.065*abs(j-step)
            row[:j]=np.inf
            opts.append(row)
        parent[k]=np.argmin(opts,axis=0)
        prev=np.min(opts,axis=0)+cost[k]
    j=int(prev.argmin())
    out=[j]
    for k in range(n-1,0,-1):
        j-=int(parent[k,j]);out.append(j)
    idx=np.array(out[::-1])
    gain=sim[i,idx]-sim[i,ideal]
    # Reject low-evidence excursions, including ambiguous static scenes.
    for group in np.split(i,np.flatnonzero(np.diff(idx!=ideal))+1):
        if not len(group) or idx[group[0]]==ideal[group[0]]:continue
        if (len(group)<4 and np.mean(gain[group])<.20) or np.mean(gain[group])<.06 or np.mean(sim[group,idx[group]])<.40:idx[group]=ideal[group]
    if np.any(np.diff(idx)<0):idx=ideal
    return idx.tolist(),round(float(np.median(sim[i,idx])),4)


def timing(d,meta):
    a,b=[cuts(load(d/key,'delta.json')) for key in ('plate','ai')]
    check(len(a)==len(b),f'Cut count mismatch ({len(a)-2} vs {len(b)-2}). Split the unmatched edit before conform.')
    ratio=float(Fraction(meta[1]['fps'])/Fraction(meta[0]['fps']))
    index=[];shots=[]
    def read(role,s,e):
        return [np.load(d/role/f'{i}.npz')['thumb'] for i in range(s,e)]
    for k,(s,e,u,v) in enumerate(zip(a,a[1:],b,b[1:])):
        check(abs((v-u)/ratio-(e-s))<=max(48,.3*(e-s)),'Unmatched shot length. Check the edit.')
        idx,score=temporal(read('plate',s,e),read('ai',u,v),ratio)
        index.extend(j+u for j in idx)
        shots.append(dict(shot=k+1,start=s,end=e,take_in=u,take_out=v,score=score))
    return index,shots


def matrix(params,w,h):
    dx,dy,angle,scale=params
    m=cv.getRotationMatrix2D(((w-1)/2,(h-1)/2),-angle,scale)
    m[:,2]+=np.array([dx*w/960,dy*h/540])
    return m


def crop_needed(m,w,h):
    if np.allclose(m,np.eye(2,3)):return 1.
    # Solve inverse corner bounds for a centered crop inside the take.
    center=np.array([(w-1)/2,(h-1)/2])
    inv=cv.invertAffineTransform(m)
    origin=inv[:,:2]@center+inv[:,2]-center
    reach=np.abs(inv[:,:2])@center
    room=center-np.abs(origin)-2
    return float(np.max(reach/np.maximum(1,room)).clip(1))


def residual(fit,m):
    a=np.array(fit['src']);b=np.array(fit['ref'])
    return float(np.median(np.linalg.norm(a@m[:,:2].T+m[:,2]-b,axis=1)))


def plan(meta,idx,shots,fits):
    ref,src=meta
    w,h=ref['w'],ref['h']
    rows=[]
    for shot in shots:
        s,e=shot['start'],shot['end']
        part=fits[s:e]
        valid=[f for f in part if f]
        shot['fits']=len(valid)
        reliable=len(valid)>=max(3,.6*len(part))
        identity=[0.,0.,0.,1.]
        center=np.median([f['params'] for f in valid],axis=0) if reliable else np.array(identity)
        filtered=[]
        for f in part:
            if not reliable or not f:filtered.append(None);continue
            p=np.array(f['params'])
            filtered.append(p if np.all(abs(p-center)<[18,18,2,.035]) else None)
        params=[]
        for t in range(len(part)):
            group=[q for q in filtered[max(0,t-4):t+5] if q is not None]
            params.append(np.median(group,axis=0) if len(group)>=3 else center)
        # Choose a stable correction per shot, including a drift path only when it helps.
        def loss(ps):
            return np.median([residual(f,matrix(p,960,540)) for f,p in zip(part,ps) if f])
        raw=loss([identity]*len(part)) if valid else None
        method='identity'
        if reliable:
            fixed=loss([center]*len(part));moving=loss(params)
            if moving<fixed*.92 and moving<raw*.9:method='drift'
            elif fixed<raw*.9:method='constant';params=[center]*len(part)
        if method=='identity':params=[identity]*len(part)
        if method=='drift':
            params=[np.mean(params[max(0,k-2):k+3],axis=0) for k in range(len(part))]
        zoom=max(crop_needed(matrix(p,w,h),w,h) for p in params)
        if zoom>1.10:
            method='unsafe crop';params=[identity]*len(part);zoom=1.
        shot.update(method=method,zoom=round(zoom,6),weak=not reliable or method=='unsafe crop',
                    before_proxy=raw,after_proxy=loss(params) if valid else None)
        for i,p in enumerate(params,s):
            flags=[]
            if shot['weak']:flags.append('WEAK_SHOT')
            if not fits[i]:flags.append('NO_FIT')
            if i and idx[i]==idx[i-1]:flags.append('HOLD')
            if i and idx[i]>idx[i-1]+1:flags.append('SKIP')
            if shot['score']<.4:flags.append('TIMING_REVIEW')
            M=matrix(p,w,h)
            M[:,:2]*=[w/src['w'],h/src['h']]
            rows.append(dict(shot=shot['shot'],frame=i,tc=fa.tc(ref,i),ai_frame=idx[i],flags=' '.join(flags),
                 method=method,dx=float(p[0]*w/960),dy=float(p[1]*h/540),angle=float(p[2]),scale=float(p[3]),
                 zoom=zoom,affine=M.tolist(),matches=fits[i]['matches'] if fits[i] else 0))
    return rows


def crop_mat(row,w,h):
    z=row['zoom']
    return np.array([[z,0,(1-z)*(w-1)/2],[0,z,(1-z)*(h-1)/2],[0,0,1.]])


def warp(img,row,w,h):
    M=np.vstack((row['affine'],[0,0,1]))
    if np.allclose(M,np.eye(3)) and img.shape[:2]==(h,w):return img,img
    def apply(matrix):
        return cv.warpAffine(img,matrix[:2],(w,h),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
    direct=apply(M)
    return direct,apply(crop_mat(row,w,h)@M) if row['zoom']!=1 else direct


def encoder(path,ref):
    args=['ffmpeg','-v','error','-nostdin','-n','-f','rawvideo','-pix_fmt','bgr48le','-s',f"{ref['w']}x{ref['h']}",'-r',ref['fps'],'-i','-','-an','-vf','scale=out_color_matrix=bt709:out_range=tv','-c:v','prores_ks','-profile:v','3','-pix_fmt','yuv422p10le','-threads','5','-color_primaries','bt709','-colorspace','bt709','-color_trc','bt709']
    if ref['tc']:args.extend(['-timecode',ref['tc']])
    return sp.Popen(args+[str(path)],stdin=sp.PIPE)


def render(d,files,meta,rows):
    ref,src=meta;w,h=ref['w'],ref['h']
    reader=fa.decode(files[1],src['w'],src['h'])
    procs=[]
    def frames():
        cur=-1
        for row in rows:
            while cur<row['ai_frame']:
                take=next(reader);cur+=1
            yield take,row
    try:
        for name in ['matched.mov','framed.mov']:procs.append(encoder(d/name,ref))
        if (d/'warp.json').is_file():
            import localwarp
            transform=lambda pair:localwarp.render(*pair,w,h,d)
        else:transform=lambda pair:warp(*pair,w,h)
        for i,images in enumerate(bounded(transform,frames(),4)):
            for proc,img in zip(procs,images):proc.stdin.write(img.tobytes())
            if i%10==0:progress(d,'Rendering aligned and cropped ProRes HQ',i,len(rows))
        for proc in procs:proc.stdin.close()
        for proc in procs:check(proc.wait()==0,'ProRes encode failed')
    finally:
        reader.close()
        for proc in procs:
            if proc.poll() is None:proc.kill();proc.wait()


def correlate(template,region):
    r=cv.matchTemplate(region,template,cv.TM_CCOEFF_NORMED)
    _,score,_,(x,y)=cv.minMaxLoc(r)
    if score<.75 or min(x,y)<=0 or max(x,y)>=16:return None
    def sub(a,b,c):
        den=float(a)-2*float(b)+float(c)
        return 0 if den>=-1.e-6 else .5*(float(a)-float(c))/den
    dx=sub(*r[y,x-1:x+2]);dy=sub(*r[y-1:y+2,x])
    r[y-1:y+2,x-1:x+2]=-1
    if r.max()>score-.025:return None
    return math.hypot(x+dx-8,y+dy-8)


def measure(plate,raw,aligned,fit):
    if not fit:return None,None,0
    h,w=plate.shape[:2]
    before=[];after=[];used=[]
    # Same native patch sites for both measurements. Do not claim a dense error map.
    for a,b in fit['ref']:
        x,y=round((a+.5)*w/960-.5),round((b+.5)*h/540-.5)
        if min(x,y,w-x,h-y)<25 or any((x-u)**2+(y-v)**2<144 for u,v in used):continue
        patch=plate[y-15:y+16,x-15:x+16]
        if patch.std()<5:continue
        err=[correlate(patch,z[y-23:y+24,x-23:x+24]) for z in (raw,aligned)]
        if None in err:continue
        before.append(err[0]);after.append(err[1]);used.append((x,y))
        if len(used)>=32:break
    if len(used)<4:return None,None,len(used)
    return round(float(np.median(before)),4),round(float(np.median(after)),4),len(used)


def qc(d,files,ref,rows,fits):
    from contextlib import ExitStack
    from takes import encoder as preview
    w,h=ref['w'],ref['h']
    def compare(args):
        i,images=args
        plate,take,aligned,framed=images
        if take.shape!=plate.shape:take=cv.resize(take,(w,h))
        before,after,count=measure(*(cv.cvtColor(x,cv.COLOR_BGR2GRAY) for x in (plate,take,aligned)),fits[i])
        a,b,c,e=[cv.resize(x,(640,360),interpolation=cv.INTER_AREA) for x in [plate,take,aligned,framed]]
        return before,after,count,cv.cvtColor(np.vstack((np.hstack((a,b)),np.hstack((c,e)))),cv.COLOR_BGR2RGB)
    with ExitStack() as stack:
        caps=[]
        for path in [*files,d/'matched.mov',d/'framed.mov']:
            cap=cv.VideoCapture(str(path),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,3])
            stack.callback(cap.release)
            check(cap.isOpened(),'Cannot decode '+path.name)
            caps.append(cap)
        def read(c):
            ok,pic=c.read()
            check(ok,'Incomplete QC decode')
            return pic
        def source():
            j=-1
            for i,row in enumerate(rows):
                while j<row['ai_frame']:
                    take=read(caps[1]);j+=1
                yield i,(read(caps[0]),take,read(caps[2]),read(caps[3]))
        writer=preview(stack,d/'review.webm',1280,720,ref['fps'],True)
        for i,(before,after,count,img) in enumerate(bounded(compare,source(),4)):
            if i%20==0:progress(d,'Checking native frame pairs and building review',i,len(rows))
            row=rows[i]
            row.update(native_before=before,native_after=after,sites=count)
            flag='UNVERIFIED' if after is None else 'RESIDUAL' if after>2 else 'WORSE' if after>before+.25 else ''
            row['flags']=(row['flags']+' '+flag).strip()
            writer.stdin.write(img.tobytes())
        writer.stdin.close()
        check(writer.wait()==0,'Preview failed')
        for cap in (caps[0],*caps[2:]):check(not cap.grab(),'Extra QC frame')
    put(d,'checked.json',rows)


def evidence(d,meta,rows,shots):
    ref=meta[0]
    outputs={}
    for name in ['matched.mov','framed.mov']:
        path=d/name
        m=fa.probe(path);t=probe(path)
        check(t['cfr'] and abs(t['start'])<.0001 and t['frames']==len(rows),'Output PTS mismatch')
        check(all(m[k]==ref[k] for k in ('w','h','fps','tc')) and m['pixel']=='yuv422p10le','Conform metadata mismatch')
        codec=json.loads(fa.run(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=codec_tag_string','-of','json',path]))['streams'][0]
        check(codec['codec_tag_string']=='apch','Expected ProRes 422 HQ')
        outputs[name]=m['sha256']
    with (d/'map.csv').open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader();w.writerows(rows)
    usable=[r for r in rows if r['native_after'] is not None]
    def stat(k,q):
        return round(float(np.percentile([r[k] for r in usable],q)),4) if usable else None
    used={r['ai_frame'] for r in rows}
    def flags(k):return [r['frame'] for r in rows if k in r['flags'].split()]
    for s in shots:
        part=rows[s['start']:s['end']]
        s.update(unverified=sum(r['native_after'] is None for r in part),review=sum(bool(r['flags']) for r in part))
    report=dict(case=d.name,frames=len(rows),rate=ref['fps'],width=ref['w'],height=ref['h'],sources=meta,
                shots=shots,outputs=outputs,verified=len(usable),holds=flags('HOLD'),skips=flags('SKIP'),
                unused=sorted(set(range(meta[1]['frames']))-used),crop_max=max(r['zoom'] for r in rows),
                before=stat('native_before',50),after=stat('native_after',50),p95=stat('native_after',95),
                worse=flags('WORSE'),residual=flags('RESIDUAL'),unverified=flags('UNVERIFIED'),
                corrected=sum(r['method'] in ('drift','constant') for r in rows),
                clearance=False,scope='Picture only. No mask or pixel lock. Real AI frames only. Native median patch errors use shared high-correlation sites within an 8 px search on the uncropped output, minimum four per frame. Sparse and biased toward matching detail. Check faces, occlusions and failed fits. Full frame uses replicated edges. Auto crop changes framing per shot.')
    if (d/'adaptive.json').exists():
        report['adaptive']=load(d,'adaptive.json')
        report['corrected']=sum(not np.allclose(np.array(r['affine']),np.diag([ref['w']/meta[1]['w'],ref['h']/meta[1]['h'],1])[:2]) for r in rows)
    if (d/'warp.json').is_file():
        report['warp']=load(d,'warp.json')
        report['corrected']=sum(bool(r['local_max_px']) or not np.allclose(np.array(r['affine']),np.diag([ref['w']/meta[1]['w'],ref['h']/meta[1]['h'],1])[:2]) for r in rows)
    put(d,'results.json',report)
    progress(d,'Ready',len(rows),len(rows))


def inputs(files):
    check(len(set(files))==2,'Use two distinct videos.')
    meta=list(map(fa.probe,files))
    for m,p in zip(meta,files):
        t=probe(p)
        check(t['cfr'] and 5<=t['frames']<=6000 and 1<=Fraction(m['fps'])<=120,'Use progressive CFR, 5–6000 frames.')
        check(m['w']*9==m['h']*16 and 320<=m['w']<=3840,'Use 16:9 video from 320 pixels wide to UHD.')
        check(all(x in ('bt709','unknown','unspecified') for x in m['color']),'Convert to Rec.709 first.')
        m['frames']=t['frames']
    return meta


def run(d):
    paths=load(d,'inputs.json')
    files=[Path(paths[k]) for k in ('plate','a')]
    meta=inputs(files)
    put(d,'meta.json',meta)
    for path,role,m in zip(files,('plate','ai'),meta):
        check(len(scan(path,d/role))==m['frames'],'Source frame count mismatch')
    idx,shots=timing(d,meta)
    fits=fit_all(d,idx)
    rows=plan(meta,idx,shots,fits)
    priority=(d/'priority.json').is_file()
    if priority:
        import adaptive
        adaptive.refine_case(d,files,meta,rows,shots)
        if load(d,'priority.json').get('warp'):
            import localwarp
            localwarp.prepare(d,meta,rows,shots,localwarp.measure(d,files,meta,rows))
    put(d,'plan.json',dict(shots=shots,rows=rows))
    render(d,files,meta,rows)
    qc(d,files,meta[0],rows,fits)
    if priority:adaptive.compare(d,files,meta,rows,fits)
    for path,m in zip(files,meta):check(fa.sha(path)==m['sha256'],'Source changed')
    evidence(d,meta,rows,shots)


if __name__=='__main__':
    d=Path(sys.argv[1])
    try:run(d)
    except Exception as ex:
        put(d,'progress.json',dict(error=str(ex),clearance=False))
        raise
