"""Maskless local residual field on top of the adaptive plate transform."""
from pathlib import Path
import cv2 as cv
import numpy as np
import conform as c
from remix import load,put
from adaptive import displacement
from contextlib import ExitStack,closing


def controls(item):
    plate,take,row,sites=item
    h,w=plate.shape
    if 'MANUAL' in row['flags'].split():return []
    aligned=cv.warpAffine(take,np.array(row['affine']),(w,h),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
    # Offset sampling grid. Never fit using the exact evaluation sites.
    blocked={(x,y) for _,x,y,*_ in sites}
    pts={}
    for key,x,y,*_ in sites:
        if key=='context':continue
        for dx,dy in [(13,10),(-13,10),(13,-10),(-13,-10)]:
            pts[((x+dx)//12*12+6,(y+dy)//12*12+6)]=True
    for y in range(34,h-24,52):
        for x in range(34,w-24,52):
            pts.setdefault((x,y),False)
    out=[]
    for (x,y),priority in pts.items():
        if min(x,y,w-x,h-y)<24 or (x,y) in blocked:continue
        v=displacement(plate,aligned,x,y)
        if v and v[0]**2+v[1]**2<6.25:out.append([x,y,round(v[0],4),round(v[1],4),int(priority)])
    return out


def measure(d,files,meta,rows):
    h,w=meta[0]['h'],meta[0]['w']
    samples=load(d,'samples.json')
    def pairs():
        with ExitStack() as stack:
            a,b=[stack.enter_context(closing(c.fa.decode(p,m["w"],m["h"],True))) for p,m in zip(files,meta)]
            j=-1
            for i,r in enumerate(rows):
                while j<r['ai_frame']:take=next(b);j+=1
                yield next(a),take,r,samples[i]
    out=[]
    for i,data in enumerate(c.bounded(controls,pairs(),10)):
        if i%10==0:c.progress(d,'Measuring local performance drift',i,len(rows))
        out.append(data)
    with (d/'controls.json').open('x') as f:
        import json
        json.dump(out,f,separators=(',',':'))
    return out


def grid(points,w,h):
    # Gaussian splats on a coarse lattice. Require another agreeing measurement.
    gh,gw=round(h/12),round(w/12)
    field=np.zeros((gh,gw,2),np.float32)
    if len(points)<3:return field
    a=np.asarray(points,np.float32)
    x=np.clip((a[:,0]*gw/w).astype(int),0,gw-1)
    y=np.clip((a[:,1]*gh/h).astype(int),0,gh-1)
    v=a[:,2:4]
    def blur(weights):
        cells=np.zeros((gh,gw,3),np.float32)
        np.add.at(cells,(y,x),np.column_stack((v*weights[:,None],weights)))
        return cv.GaussianBlur(cells,(17,17),2.8,borderType=cv.BORDER_CONSTANT)*49
    spread=blur(np.ones(len(v),np.float32))[y,x]
    support=spread[:,2]-1
    others=(spread[:,:2]-v)/np.maximum(.01,support[:,None])
    distance=np.linalg.norm(v-others,axis=1)
    good=(support>.15)&(distance<1.05)
    if good.sum()<2:return field
    splat=blur(good*(1+1.2*a[:,4])*np.minimum(1,.45/np.maximum(.01,distance)))
    mass=splat[:,:,2]
    field=splat[:,:,:2]/(mass[:,:,None]+.24)
    edge=np.minimum(np.arange(gh),np.arange(gh)[::-1])[:,None]
    side=np.minimum(np.arange(gw),np.arange(gw)[::-1])[None,:]
    field*=np.minimum(1,np.minimum(edge,side)/3)[:,:,None]
    field*=np.minimum(1,1.5/np.maximum(.01,np.linalg.norm(field,axis=2)))[:,:,None]
    return field


def prepare(d,meta,rows,shots,points):
    w,h=meta[0]['w'],meta[0]['h']
    out=d/'fields';out.mkdir()
    total=0;peak=0.
    for shot in shots:
        start,end=shot['start'],shot['end']
        def at(i):return grid(points[i],w,h) if start<=i<end else None
        prev=None;cur=at(start)
        for i in range(start,end):
            nxt=at(i+1)
            z=.8*cur
            for adj in (prev,nxt):
                z+=.1*(cur if adj is None else adj)
            z[~cur.any(axis=2)]=0
            z=cv.GaussianBlur(z,(3,3),.65)
            if 'MANUAL' in rows[i]['flags'].split():z.fill(0)
            amp=float(np.max(np.linalg.norm(z,axis=2)))
            if amp<.04:amp=0.
            if amp:
                np.save(out/f'{i}.npy',z,allow_pickle=False)
                total+=1
            rows[i].update(local_max_px=round(amp,5),local_sites=len(points[i]))
            peak=max(peak,amp)
            prev,cur=cur,nxt
            if i%50==0:c.progress(d,'Smoothing local corrections within shots',i,len(rows))
    put(d,'warp.json',dict(applied=total,unchanged=len(rows)-total,peak_px=round(peak,5),
          scope='Local geometric estimates. Check edges, gestures and temporal stability. No matte, pixel lock or identity guarantee.'))


def render(img,row,w,h,d):
    if not row.get('local_max_px'):return c.warp(img,row,w,h)
    field=np.load(d/'fields'/f"{row['frame']}.npy",allow_pickle=False)
    inv=cv.invertAffineTransform(np.asarray(row['affine'],np.float64)).astype(np.float32)
    def apply(zoom):
        # Sample the original take once. Evaluate the inverse displacement in plate space.
        x=(np.arange(w,dtype=np.float32)-(w-1)/2)/zoom+(w-1)/2
        y=(np.arange(h,dtype=np.float32)-(h-1)/2)/zoom+(h-1)/2
        gh,gw=field.shape[:2]
        M=np.array([[gw/(w*zoom),0,(x[0]+.5)*gw/w-.5],[0,gh/(h*zoom),(y[0]+.5)*gh/h-.5]])
        uv=cv.warpAffine(field,M,(w,h),flags=cv.INTER_LINEAR|cv.WARP_INVERSE_MAP)
        uv[:,:,0]=x-uv[:,:,0];uv[:,:,1]=y[:,None]-uv[:,:,1]
        return cv.remap(img,cv.transform(uv,inv),None,cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
    direct=apply(1.)
    return direct,apply(row['zoom']) if row['zoom']!=1 else direct
