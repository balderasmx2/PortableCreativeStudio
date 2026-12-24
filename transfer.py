"""One-to-one SDR plate transfer. Invoked inside the project environment."""
import sys, json, subprocess as sp, hashlib, csv
from contextlib import ExitStack
from pathlib import Path
import cv2 as cv
import numpy as np
from PIL import Image
from modules.motion import engine
import framealign, light, takes
from takes import check
from remix import put, load


def progress(d,phase,n=0,total=1):
    put(d,'progress.json',dict(phase=phase,frame=n,total=total,clearance=False))


def edges(im):
    x=cv.Sobel(im,cv.CV_32F,1,0)
    y=cv.Sobel(im,cv.CV_32F,0,1)
    return cv.GaussianBlur(np.minimum(cv.magnitude(x,y),160),(3,3),.75)


def track(plate,world,alpha):
    # Search small translations on the subject. Do not match the replacement sky.
    h,w=plate.shape
    pad=max(4,round(w*.028))
    mask=cv.erode((alpha>160).astype('uint8'),np.ones((3,3),np.uint8))
    mask[:pad]=mask[-pad:]=0
    mask[:,:pad]=mask[:,-pad:]=0
    x,y,a,b=cv.boundingRect(mask)
    if mask.sum()<200 or edges(plate)[mask>0].std()<8:
        return [0,0,0.,0.]
    template=edges(plate)[y:y+b,x:x+a]
    region=edges(world)[y-pad:y+b+pad,x-pad:x+a+pad]
    scores=cv.matchTemplate(region,template,cv.TM_CCORR_NORMED,mask=mask[y:y+b,x:x+a])
    scores[~np.isfinite(scores)]=0
    _,peak,_,(u,v)=cv.minMaxLoc(scores)
    return [pad-u,pad-v,round(float(scores[pad,pad]),4),round(peak,4)]


def stable_shift(matches):
    # One shot, one correction. Avoid per-frame jitter from edge quantization.
    good=[(x,y) for x,y,base,peak in matches if peak>=.60 and peak-base>=.04 and max(abs(x),abs(y))<17]
    if len(good)<max(3,.70*len(matches)):
        return (0,0)
    dx,dy=[int(round(v)) if abs(v)>1 else 0 for v in np.median(good,axis=0)]
    votes=sum(abs(a-dx)<=1 and abs(b-dy)<=1 for a,b in good)
    return (dx,dy) if votes>=.70*len(matches) else (0,0)


def inspect(d,paths):
    check(len(set(paths.values()))==3,'Choose three distinct clips')
    progress(d,'Checking original timing and source hashes')
    meta={k:dict(takes.probe(p),sha256=takes.digest(p)) for k,p in paths.items()}
    takes.validate(meta)
    v=meta['plate']
    n=v['frames']
    check(5<=n<=600 and all((m['width'],m['height'])==(v['width'],v['height']) for m in meta.values()),
          'Frame lock requires 5–600 frames at identical dimensions.')
    put(d,'sources.json',meta)
    files=[paths['plate'],paths['a']]
    progress(d,'Frame Aligner · checking full-frame features')
    try:
        result=framealign.solve(files,list(map(framealign.probe,files)),lambda msg,t:progress(d,msg,int(100*t),100),locked=True)
        put(d,'alignment.json',result)
        fits=[r['fit_p95_1080'] for r in result['rows'] if r['fit_p95_1080'] is not None]
        global_fit=dict(fitted=len(fits),median_fit_p95_1080=float(np.median(fits)) if fits else None)
    except ValueError as ex:
        if 'underconstrained' not in str(ex):raise
        global_fit=dict(error=str(ex),action='No global warp. Use the subject screen and inspect manually.')
    progress(d,'Frame Aligner · measuring the masked subject')
    matches=[track(*frames) for frames in zip(*(framealign.decode(p,640,360,True) for p in files+[paths['matte']]),strict=True)]
    check(len(matches)==n,'Proxy length mismatch')
    progress(d,'Frame Fixer · checking both clips for repeats and cuts')
    cad=[engine.analyze(p) for p in files]
    check(all(len(rows)==n for rows in cad),'Cadence scan length mismatch')
    x,y=stable_shift(matches)
    rows=[]
    for i,m in enumerate(matches):
        src,alt=cad[0][i],cad[1][i]
        fix=alt['repair'] and not src['dip'] and not any(r['cut'] for clip in cad for r in clip[max(0,i-1):i+2])
        rows.append(dict(frame=i,source_frame=i,ai_frame=i,plate_dip=src['dip'],ai_dip=alt['dip'],
                         plate_cut=src['cut'],ai_cut=alt['cut'],repair=fix,
                         match_dx=m[0],match_dy=m[1],baseline=m[2],best=m[3],
                         dx=x*v['width']/640,dy=y*v['height']/360))
    put(d,'screen.json',dict(global_fit=global_fit,rows=rows))
    return v,rows,global_fit,meta


def aligned(im,row):
    if not (row['dx'] or row['dy']):return im
    return cv.warpAffine(im,np.float32([[1,0,row['dx']],[0,1,row['dy']]]),
                         (im.shape[1],im.shape[0]),borderMode=cv.BORDER_REPLICATE)


def read(proc,w,h,mask=False):
    data=proc.stdout.read(w*h*(1 if mask else 3))
    check(len(data)==w*h*(1 if mask else 3),'Incomplete source frame')
    return Image.frombytes('L' if mask else 'RGB',(w,h),data)


def lossless(stack,path,w,h,rate):
    return stack.enter_context(sp.Popen(['ffmpeg','-nostdin','-v','error','-f','rawvideo','-pix_fmt','rgb24',
        '-s',f'{w}x{h}','-r',rate,'-i','-','-c:v','libx264rgb','-preset','ultrafast','-crf','0',
        '-threads','5','-movflags','+faststart',str(path)],stdin=sp.PIPE))


def render(d,paths,v,rows):
    w,h,n,rate=[v[k] for k in ('width','height','frames','rate')]
    hashes=[]
    with ExitStack() as stack:
        plate,world,matte=[takes.read_frames(stack,paths[k],w,h,k=='matte') for k in ('plate','a','matte')]
        locked=lossless(stack,d/'locked.mov',w,h,rate)
        protected=takes.encoder(stack,d/'protected.mp4',w,h,rate)
        preview=takes.encoder(stack,d/'review.webm',1920,1080,rate,True)
        prev=previous=None
        steps=[]
        current=read(world,w,h)
        for i,row in enumerate(rows):
            progress(d,'Locking plate pixels and relighting a separate version',i,n)
            original=read(plate,w,h)
            alpha=read(matte,w,h,True)
            nxt=read(world,w,h) if i+1<n else None
            if row['repair']:
                a=aligned(np.asarray(prev),rows[i-1])
                b=aligned(np.asarray(nxt),rows[i+1])
                bg=Image.fromarray(engine.flow_mid(a[:,:,::-1],b[:,:,::-1])[:,:,::-1])
            else:
                bg=Image.fromarray(aligned(np.asarray(current),row))
            thumb=cv.cvtColor(cv.resize(np.asarray(bg),(min(w,640),min(h,360)),interpolation=cv.INTER_AREA),cv.COLOR_RGB2GRAY)
            steps.append(engine.step(previous,thumb,min(1,640/w)) if previous is not None else [0.,0.,0.,1.,0.,False])
            previous=thumb
            base,night,variant=light.shade(original,bg,alpha,True)
            opaque=alpha.point(lambda x:255 if x==255 else 0)
            diff=light.ImageChops.difference(base,original)
            check(not Image.composite(diff,Image.new('RGB',base.size),opaque).getbbox(),'Plate lock failed')
            stats=light.verify(base,variant,alpha)
            check(stats['opaque']>0 and stats['background']>0,'Missing opaque subject or clear background at F'+str(i))
            row.update(protected_dark=stats["night_dark"],locked_dark=stats["locked_dark"],opaque=stats['opaque'],background=stats['background'],locked_changed=0)
            data=base.tobytes()
            hashes.append(hashlib.sha256(data).hexdigest())
            locked.stdin.write(data)
            protected.stdin.write(variant.tobytes())
            sheet=Image.new('RGB',(1920,1080))
            for j,img in enumerate((original,current,base,variant)):
                sheet.paste(img.resize((960,540),Image.Resampling.BILINEAR),(j%2*960,j//2*540))
            preview.stdin.write(sheet.tobytes())
            prev,current=current,nxt
        for proc in (locked,protected,preview):
            proc.stdin.close()
            check(proc.wait()==0,'Encoder failed')
        for proc in (plate,world,matte):
            check(not proc.stdout.read(1) and proc.wait()==0,'Source decode failed')
    with ExitStack() as stack:
        decoder=takes.read_frames(stack,d/'locked.mov',w,h)
        for i,expected in enumerate(hashes):
            progress(d,'Verifying the decoded RGB master',i,n)
            check(hashlib.sha256(decoder.stdout.read(w*h*3)).hexdigest()==expected,'Encoded RGB differs at F'+str(i))
        check(not decoder.stdout.read(1) and decoder.wait()==0,'Master decode failed')
    for name in ['locked.mov','protected.mp4']:
        out=takes.probe(d/name)
        check(all(out[k]==v[k] for k in ['width','height','rate','frames','cfr']) and abs(out['start'])<.0001,'Output timing mismatch')
    for row,after in zip(rows,engine.plan(steps,w,h)):
        row['after_dip']=after['dip']
    put(d,'rgb.json',hashes)


def run(d,paths):
    v,rows,global_fit,meta=inspect(d,paths)
    render(d,paths,v,rows)
    put(d,'screen.json',dict(global_fit=global_fit,rows=rows))
    for key,path in paths.items():
        check(takes.digest(path)==meta[key]['sha256'],'Source changed during processing')
    with (d/'map.csv').open('x') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    def ids(k):return [r['frame'] for r in rows if r[k]]
    info=dict(case=d.name,frames=len(rows),rate=v['rate'],width=v['width'],height=v['height'],
        sources={k:z['name'] for k,z in meta.items()},global_fit=global_fit,
        shifted=[r['frame'] for r in rows if r['dx'] or r['dy']],repaired=ids('repair'),
        plate_dips=ids('plate_dip'),ai_dips=ids('ai_dip'),plate_cuts=ids('plate_cut'),ai_cuts=ids('ai_cut'),
        after_dips=ids('after_dip'),outputs={name:takes.digest(d/name) for name in ['protected.mp4','locked.mov']},
        weak=[r['frame'] for r in rows if r['best']<.60],
        opaque=sum(r['opaque'] for r in rows),changed=0,verified=len(rows),clearance=False,
        scope='Picture only. Original frame clock. Masked translations use 640x360 edges, 70% shot consensus and replicated borders. Only the locked MOV is RGB-exact inside alpha 255. Protected is a separate creative grade. Check moving edges, occlusion, framing and shadow texture.')
    put(d,'results.json',info)
    progress(d,'Ready',len(rows),len(rows))


if __name__=='__main__':
    d=Path(sys.argv[1])
    try:
        run(d,{k:Path(v) for k,v in load(d,'inputs.json').items()})
    except Exception as ex:
        put(d,'progress.json',dict(error=str(ex),clearance=False))
        raise
