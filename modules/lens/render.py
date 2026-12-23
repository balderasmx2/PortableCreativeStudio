"""Operator export from source. Refuse timing or audio drift."""
import json,subprocess,tempfile,sys
from fractions import Fraction
from types import SimpleNamespace
from pathlib import Path
import cv2 as cv
import numpy as np
from agent import read,case_dir
from lens import sha,process
from policy import LOCKS,validate

def signature(path):
    data=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_data_hash','sha256','-show_entries','stream=index,codec_type,time_base,width,height:packet=stream_index,pts,duration,data_hash','-of','json',str(path)]))
    v,=[s for s in data['streams'] if s['codec_type']=='video']
    def packets(s,audio=False):
        unit=Fraction(s['time_base'])
        return sorted((int(p['pts'])*unit,int(p['duration'])*unit,p['data_hash'] if audio else '') for p in data['packets'] if p['stream_index']==s['index'])
    return v['width'],v['height'],packets(v),[packets(s,True) for s in data['streams'] if s['codec_type']=='audio']

def export(folder,choice):
    if choice not in ('A','B'):raise ValueError('Choose A or B')
    d=read(folder/'trace.json');inputs=read(folder/'input.json')
    if d['studio']!=LOCKS or d['status']!='preview':raise ValueError('Incompatible preview')
    i=int(choice=='B');p=d['recipes'][i]
    if any(p[k]!=LOCKS[k] for k in ['distortion','red']):raise ValueError('Locked settings differ')
    a=SimpleNamespace(**validate(d['pair'][i] if 'pair' in d else d['controls']),shutter=LOCKS['shutter'])
    src=Path(inputs['video']);matte=Path(inputs['matte']) if inputs['matte'] else None
    def verify():
        if sha(src)!=d['source'] or (sha(matte) if matte else 'manual ellipse')!=d['matte']:raise ValueError('Source or matte changed')
    verify()
    w,h,video,audio=signature(src)
    fps=Fraction(d['fps']);offset=video[0][0]
    if w%2 or h%2 or w>4096 or h>4096 or len(video)!=d['frames'] or any(t!=offset+j/fps for j,(t,_,_) in enumerate(video)):raise ValueError('Requires even dimensions through 4096 and exact CFR')
    out=Path(tempfile.mkdtemp(dir=folder,prefix='export-'))
    trace=dict(case=folder.name,choice=choice,source=d['source'],controls=vars(a),recipe=p,studio=LOCKS,status='incomplete',clearance=False)
    def save():
        tmp=out/'trace.tmp';tmp.write_text(json.dumps(trace,indent=2));tmp.replace(out/'trace.json')
    save()
    cap=cv.VideoCapture(str(src));depth=cv.VideoCapture(str(matte)) if matte else None
    y,x=np.indices((h,w),dtype='f')
    mask=np.clip((np.hypot((x/w-a.x)/.2,(y/h-a.y)/.38)-.64)*1.5,0,1)
    raw=out/'video.mp4';dest=out/'finish.mp4'
    encoder=subprocess.Popen(['ffmpeg','-v','error','-nostdin','-f','rawvideo','-pix_fmt','bgr24','-s',f'{w}x{h}','-r',d['fps'],'-i','pipe:0','-an','-c:v','libx264','-crf','16','-preset','veryfast','-threads','6','-pix_fmt','yuv420p',str(raw)],stdin=subprocess.PIPE)
    prev=None
    try:
        for j in range(len(video)):
            ok,im=cap.read()
            if not ok or im.shape[:2]!=(h,w):raise ValueError('Decode or orientation mismatch')
            if depth:
                ok,m=depth.read()
                if not ok:raise ValueError('Short matte')
                mask=cv.resize(cv.cvtColor(m,cv.COLOR_BGR2GRAY),(w,h)).astype('f')/255
            small=cv.resize(im,(960,2*round(h*480/w)),interpolation=cv.INTER_AREA)
            g=cv.cvtColor(small,cv.COLOR_BGR2GRAY);flow=None
            if prev is not None and j not in d['cut_guards']:
                f=cv.calcOpticalFlowFarneback(g,prev,None,.5,3,17,3,5,1.2,0)
                f[np.linalg.norm(f,axis=2)>32]=0
                flow=cv.resize(f,(w,h))*(w/960)
            prev=g
            noise=np.random.default_rng(j).standard_normal((h,w),dtype=np.float32)
            result=process(im,flow,x,y,mask,noise,p,j,float(fps),a)
            encoder.stdin.write(result.tobytes())
            if j%12==0:trace.update(rendered=j+1);save()
    finally:
        encoder.stdin.close();status=encoder.wait();cap.release()
        if depth:depth.release()
    if status:raise ValueError('Video encode failed')
    subprocess.run(['ffmpeg','-v','error','-nostdin','-copyts','-itsoffset',str(float(offset)),'-i',str(raw),'-i',str(src),'-map','0:v:0','-map','1:a?','-map_metadata','-1','-c','copy','-movie_timescale','720000','-movflags','+faststart',str(dest)],check=True)
    if signature(dest)!=(w,h,video,audio):raise ValueError('Packet timing or audio differs. Do not deliver.')
    verify()
    trace.update(status='verified packets',width=w,height=h,rendered=len(video),audio_packets=sum(map(len,audio)),sha256=sha(dest))
    save();raw.unlink()
    return dest
if __name__=='__main__':print(export(case_dir(sys.argv[1]),sys.argv[2]))
