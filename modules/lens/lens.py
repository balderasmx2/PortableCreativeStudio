"""Portable Lens Lab • local SDR look development. All output in a new run."""
import shlex
import argparse,hashlib,json,subprocess,tempfile,math,sys
from pathlib import Path
from fractions import Fraction
from policy import validate,LIMITS,LOCKS
import numpy as np
import cv2 as cv
ROOT=Path(__file__).resolve().parent
def sha(p):return hashlib.file_digest(open(p,'rb'),'sha256').hexdigest()
def settings(audit=None):
    if audit is None:
        return [dict(name=name,edges=e,blur=b,shake=s,grain=.17,opacity=.58,
                     distortion=LOCKS['distortion'],red=LOCKS['red'])
                for name,e,b,s in [('Template',.09,2.8,.46),('Shot median',.11,1.8,.34)]]
    def median(blocks,k):
        return float(np.median([b['numeric'][k] for b in blocks]))
    result=[]
    for name,item in zip(['Template','Shot median'],audit,strict=True):
        b=item['blocks']
        result.append(dict(name=name,edges=median(b,'HStrength'),blur=median(b,'BlurStrength'),shake=median(b,'MotionScale'),grain=median(b,'GrainStrength'),opacity=median(b,'Opacity'),distortion=LOCKS['distortion'],red=LOCKS['red']))
    return result
def encode(path,w,h,fps):
    return subprocess.Popen(['ffmpeg','-loglevel','error','-nostdin','-f','rawvideo','-pix_fmt','bgr24','-s',f'{w}x{h}','-r',fps,'-i','pipe:0','-an','-c:v','libvpx-vp9','-row-mt','1','-threads','6','-deadline','realtime','-cpu-used','5','-crf','15','-b:v','0','-pix_fmt','yuv420p',str(path)],stdin=subprocess.PIPE)
def octagon(radius):
    r=max(1,int(math.ceil(radius)))
    y,x=np.mgrid[-r:r+1,-r:r+1]
    k=np.clip(radius+.5-np.maximum(np.maximum(abs(x),abs(y)),(abs(x)+abs(y))/np.sqrt(2)),0,1).astype('f')
    return k/k.sum()
def warp(im,x,y):
    return cv.remap(im,x.astype('f'),y.astype('f'),cv.INTER_LINEAR,borderMode=cv.BORDER_REFLECT_101)
def process(src,flow,x,y,mask,noise,p,frame,fps,args,before_grain=None):
    h,w=src.shape[:2];scale=w/960
    l=cv.cvtColor(src,cv.COLOR_BGR2GRAY)
    edges=cv.magnitude(cv.Sobel(l,cv.CV_32F,1,0),cv.Sobel(l,cv.CV_32F,0,1))
    edge=cv.GaussianBlur(np.clip(edges/(230*getattr(args,'threshold',1)),0,1),(0,0),.85)
    im=(src.astype('f')/255)**LOCKS['gamma']
    softened=cv.GaussianBlur(im,(0,0),max(.5,scale*1.05))
    im+=(softened-im)*edge[:,:,None]*min(.92,p['edges']*4*getattr(args,'edges',1))
    radius=p['blur']*scale*4.5/args.aperture
    if radius>.5:
        k=octagon(radius)
        bg=mask[:,:,None]
        # Normalized masked convolution limits bright foreground bleed.
        filtered=cv.filter2D(im*bg,-1,k)/np.maximum(.001,cv.filter2D(mask,-1,k)[:,:,None])
        im+=(filtered-im)*bg
    if flow is not None and args.shutter:
        dx,dy=cv.split(flow*(args.shutter/360))
        im=sum(warp(im,x+t*dx,y+t*dy) for t in (-.5,-.25,0,.25,.5))*.2
    t=frame/fps
    jitter=p['shake']*args.shake*scale
    u=(x-w/2)/(w/2);v=(y-h/2)/(w/2);r=u*u+v*v
    mx=x-(x-w/2)*r*p['distortion']*.038
    my=y-(y-h/2)*r*p['distortion']*.038+jitter*(np.sin(11*t)+.4*np.sin(23*t))
    out=warp(im,mx,my)
    diff=(p['red']-p['distortion'])*.18*r
    out[:,:,2]=warp(im[:,:,2],mx-(x-w/2)*diff,my-(y-h/2)*diff)
    out*=np.clip(1-args.vignette*r*r,.3,1)[:,:,None]
    out=np.maximum(0,out)**(1/LOCKS['gamma'])
    if before_grain is not None:before_grain.append(metrics(np.clip(out*255+.5,0,255).astype("uint8"))[-1])
    out+=noise[:,:,None]*p['grain']*p['opacity']*.115*args.grain
    return np.clip(out*255+.5,0,255).astype('uint8')
def metrics(frame):
    g=cv.cvtColor(frame,cv.COLOR_BGR2GRAY)
    return [round(float(x),4) for x in (g.mean(),100*(g>=250).mean(),100*(g<=5).mean(),cv.Laplacian(g,cv.CV_32F).std())]

def main(a,pair=None,parent=None):
    if set(vars(a))-{'focus','video','matte'}-(LIMITS.keys()-{'x','y'}):raise ValueError('Unknown or locked setting')
    values=validate(dict({k:v for k,v in vars(a).items() if k in LIMITS},x=a.focus[0],y=a.focus[1]))
    a.shutter=LOCKS['shutter']
    if pair is not None:
        if not parent or len(pair)!=2:raise ValueError('Two looks required')
        options=[]
        for cfg in pair:
            c=validate(cfg)
            if any(c[k]!=values[k] for k in ('x','y','threshold')):raise ValueError('Focus and matte are fixed for the pair')
            options.append(argparse.Namespace(**c,shutter=LOCKS['shutter']))
    else:options=[a,a]
    src=a.video.resolve(strict=True)
    if not (1<=a.aperture<=22 and 0<=a.shutter<=360 and 0<=a.grain<=3 and 0<=a.shake<=3 and 0<=a.vignette<=.5 and 0<=a.focus[0]<=1 and 0<=a.focus[1]<=1):raise ValueError('Settings out of range')
    meta=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_streams','-of','json',str(src)]))['streams'][0]
    fps=meta['avg_frame_rate']
    if fps!=meta['r_frame_rate'] or meta.get('color_transfer') in ('smpte2084','arib-std-b67'):raise ValueError('Use a CFR SDR proxy')
    cap=cv.VideoCapture(str(src));depth=cv.VideoCapture(str(a.matte)) if a.matte else None
    if depth and (not depth.isOpened() or abs(depth.get(cv.CAP_PROP_FPS)-float(Fraction(fps)))>.001):raise ValueError('Provide a synchronized white-background matte')
    w=960;h=2*round(meta['height']*w/meta['width']/2)
    if not 100<=h<=1920:raise ValueError('Unsupported aspect')
    y,x=np.indices((h,w),dtype='f')
    mask=np.clip((np.hypot((x/w-a.focus[0])/.2,(y/h-a.focus[1])/.38)-.64)*1.5,0,1)
    private=ROOT/'audit.json'
    recipes=settings(json.loads(private.read_text()) if private.is_file() else None)
    (ROOT/'runs').mkdir(exist_ok=True)
    out=Path(tempfile.mkdtemp(dir=ROOT/'runs',prefix='lens-'));
    if not pair:print(out,flush=True)
    samples=[]
    trace=dict(launcher=shlex.quote(str(ROOT/"go")),case=out.name,studio=LOCKS,controls=values,source=sha(src),matte=sha(a.matte) if a.matte else 'manual ellipse',recipes=recipes,fps=fps,parameters={k:v for k,v in vars(a).items() if k not in ('video','matte')},status='incomplete',clearance=False)
    if pair:
        trace.update(pair=pair,parent=parent)
        for recipe,name in zip(recipes,['Finish A','Finish B']):recipe['name']=name
    def save(): (out/'trace.json').write_text(json.dumps(trace,indent=2))
    save()
    enc=encode(out/'review.webm',w,3*h,fps);prev=None;cuts=[];i=0
    try:
        while True:
            ok,full=cap.read()
            if not ok:break
            frame=cv.resize(full,(w,h),interpolation=cv.INTER_AREA)
            if depth:
                ok,m=depth.read()
                if not ok:raise ValueError('Short matte')
                mask=cv.resize(cv.cvtColor(m,cv.COLOR_BGR2GRAY),(w,h)).astype('f')/255
            g=cv.cvtColor(frame,cv.COLOR_BGR2GRAY);flow=None
            if prev is not None:
                if cv.absdiff(g,prev).mean()>32:cuts.append(i)
                elif a.shutter:
                    flow=cv.calcOpticalFlowFarneback(g,prev,None,.5,3,17,3,5,1.2,0)
                    flow[np.linalg.norm(flow,axis=2)>32]=0
            noise=np.random.default_rng(i).standard_normal((h,w),dtype=np.float32)
            clean=[]
            versions=[process(frame,flow,x,y,mask,noise,p,i,float(Fraction(fps)),opt,clean) for p,opt in zip(recipes,options)]
            base=metrics(frame)
            samples.append([base+[base[-1]]]+[metrics(img)+[value] for img,value in zip(versions,clean)])
            enc.stdin.write(np.vstack([frame]+versions).tobytes())
            prev=g;i+=1
    finally:
        enc.stdin.close();status=enc.wait()
    if status or not i or i!=int(meta.get('nb_frames',i)) or (depth and depth.read()[0]):raise ValueError('Incomplete preview or mismatched matte')
    if a.matte and sha(a.matte)!=trace['matte']:raise ValueError('Matte changed')
    if sha(src)!=trace['source']:raise ValueError('Source changed')
    (out/'samples.json').write_text(json.dumps(samples))
    (out/'input.json').write_text(json.dumps(dict(video=str(src),matte=str(a.matte.resolve()) if a.matte else None)))
    trace.update(status='preview',frames=i,cut_guards=cuts,output=sha(out/'review.webm'));save()
    (out/'index.html').write_text((ROOT/'desk.html').read_text().replace('__DATA__',json.dumps(trace).replace('<',r'\u003c')))
    return out
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('video',type=Path);p.add_argument('--matte',type=Path)
    p.add_argument('--focus',type=float,nargs=2,default=[.5,.48])
    for k,(_,_,v) in LIMITS.items():
        if k not in ('x','y'):p.add_argument('--'+k,type=float,default=v)
    main(p.parse_args())
