"""Read-only local plate, background and optional matte intake."""
import subprocess as sp,json,hashlib,os,statistics,secrets,fcntl
from pathlib import Path
from fractions import Fraction
from contextlib import ExitStack
from remix import put,load

def check(value,message):
    if not value:raise ValueError(message)

def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def probe(p):
    stream=json.loads(sp.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_streams','-show_entries','packet=pts_time','-of','json',str(p)]))
    v=stream['streams'][0]
    pts=sorted(float(z['pts_time']) for z in stream['packets'])
    fps=Fraction(v['avg_frame_rate'])
    check(pts and fps>0,'Missing timing')
    return dict(name=p.name,width=v['width'],height=v['height'],rate=str(fps),frames=len(pts),start=pts[0],
        cfr=all(abs(t-pts[0]-i/float(fps))<.0001 for i,t in enumerate(pts)),transfer=v.get('color_transfer','unknown'),
        rotated=any(s.get('rotation') for s in v.get('side_data_list',[])),sar=v.get('sample_aspect_ratio','1:1'))

def validate(m):
    v=m['plate']
    check('a' in m and set(m)<=set(['plate','a','b','matte']),'Choose original and version A')
    for role,x in m.items():
        check(x['frames']==v['frames'] and x['rate']==v['rate'],role+' timing differs. Match frame count and exact frame rate first.')
        check(x['cfr'] and abs(x['start'])<.0001,role+' requires constant frame rate and zero start.')
        check(not x['rotated'] and x['sar'] in ('1:1','N/A'),'Use square pixels without rotation.')
        check(x['width']*v['height']==x['height']*v['width'],'Aspect ratios differ. Confirm framing before use.')
        check(x['width']<=4096 and x['height']<=2160 and x['transfer'] not in ('smpte2084','arib-std-b67'),'Use SDR footage up to 4096 × 2160.')
    check(v['width']*9==v['height']*16 and v['width']%2==v['height']%2==0,'Choose an even 16:9 plate.')
    check(2<=v['frames']<=2400 and 1<=Fraction(v['rate'])<=120,'Use 2–2400 frames at 1–120 fps.')
    check('matte' not in m or v['width']*v['height']*v['frames']<=1500000000,'Use a shorter shot for full-size matte compositing.')

def read_frames(stack,p,w,h,mask=False):
    args=['ffmpeg','-v','error','-nostdin','-threads','3','-i',str(p),'-map','0:v:0','-filter_threads','2','-vf',f'scale={w}:{h}:flags=bicubic','-fps_mode','passthrough','-pix_fmt','gray' if mask else 'rgb24','-f','rawvideo','-']
    return stack.enter_context(sp.Popen(args,stdout=sp.PIPE))

def encoder(stack,p,w,h,rate,preview=False):
    opts=['-c:v','libvpx-vp9','-deadline','realtime','-cpu-used','7','-row-mt','1','-b:v','0','-crf','22','-g','12'] if preview else ['-c:v','libx264','-preset','veryfast','-crf','14','-movflags','+faststart']
    return stack.enter_context(sp.Popen(['ffmpeg','-v','error','-nostdin','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-r',rate,'-i','-',*opts,'-pix_fmt','yuv420p','-threads','4',str(p)],stdin=sp.PIPE))

def run(d,paths,event):
    from PIL import Image,ImageChops,ImageStat
    check(len(set(paths.values()))==len(paths),'Select distinct files.')
    m={k:probe(p) for k,p in paths.items()}
    validate(m)
    for k,p in paths.items():m[k]['sha256']=digest(p)
    event(d,'intake',m)
    put(d,'sources.json',m)
    v=m['plate'];n=v['frames'];rate=v['rate']
    mask='matte' in m
    w,h=(v['width'],v['height']) if mask else (960,540)
    looks=[k for k in ('a','b') if k in m]
    stats={k:[] for k in looks}
    total=0;areas=[];empty=[];borders=[]
    tracks=['plate']+looks+(['matte']+['comp-'+k for k in looks] if mask else [])
    strip=Image.new('RGB',(960,540*len(tracks)))
    with ExitStack() as stack:
        readers={k:read_frames(stack,p,w,h,k=='matte') for k,p in paths.items()}
        writers={k:encoder(stack,d/(k+'.mp4'),w,h,rate) for k in looks} if mask else {}
        preview=encoder(stack,d/'takes.webm',960,strip.height,rate,True)
        for i in range(n):
            if i%4==0:put(d,'progress.json',dict(phase='Compositing' if mask else 'Comparing',frame=i,total=n))
            images={}
            for k,r in readers.items():
                fmt='L' if k=='matte' else 'RGB'
                images[k]=Image.frombytes(fmt,(w,h),r.stdout.read(w*h*len(fmt)))
            def small(im):return im.resize((960,540),Image.Resampling.BILINEAR)
            smalls={k:small(im) for k,im in images.items()}
            if mask:
                alpha=images['matte']
                solid=alpha.point(lambda z:255 if z==255 else 0)
                core=solid.histogram()[255];total+=core
                areas.append(round(core*100/(w*h),3))
                if not core:empty.append(i)
                proxy=smalls['matte'].point(lambda z:255 if z>=128 else 0)
                box=proxy.getbbox()
                if box and (0 in box[:2] or box[2]==960 or box[3]==540):borders.append(i)
                edge=ImageChops.subtract(proxy,ImageChops.offset(proxy,3,0))
                edge.paste(0,(0,0,3,540))
            for k in looks:
                if mask:
                    out=Image.composite(images['plate'],images[k],alpha)
                    if core:
                        diff=ImageChops.difference(out,images['plate'])
                        diff.paste((0,0,0),mask=ImageChops.invert(solid))
                        check(not diff.getbbox(),'Opaque pixel mismatch at F'+str(i))
                    writers[k].stdin.write(out.tobytes())
                    smalls['comp-'+k]=small(out)
                    lum=smalls['comp-'+k].convert('L')
                    delta=ImageChops.difference(lum,ImageChops.offset(lum,3,0))
                    value=ImageStat.Stat(delta,edge).mean[0] if edge.getbbox() else None
                else:
                    value=ImageStat.Stat(ImageChops.difference(smalls['plate'].convert('L'),smalls[k].convert('L'))).mean[0]
                if value is not None:stats[k].append((round(value,3),i))
            for j,k in enumerate(tracks):strip.paste(smalls[k],(0,j*540))
            preview.stdin.write(strip.tobytes())
        for r in readers.values():check(not r.stdout.read(1) and r.wait()==0,'Decoded frame count differs.')
        for r in [*writers.values(),preview]:r.stdin.close();check(r.wait()==0,'Encode failed.')
    put(d,'progress.json',dict(phase='Verifying',frame=n,total=n))
    for k,p in paths.items():check(digest(p)==m[k]['sha256'],'Source changed during render')
    exports={}
    for k in writers:
        path=d/(k+'.mp4')
        out=probe(path)
        check(all(out[z]==v[z] for z in ('frames','rate','width','height','start','cfr')),'Output timing failed.')
        exports[k]=dict(**out,sha256=digest(path))
    count=sp.check_output(['ffprobe','-v','error','-count_frames','-select_streams','v:0','-show_entries','stream=nb_read_frames','-of','csv=p=0',str(d/'takes.webm')])
    check(int(count)==n,'Incomplete review proxy')
    evidence=dict(sources=m,exports=exports,tracks=tracks,frames=[0,n-1],fps=rate,clearance=False,
        metric='Mean luma contrast 3 pixels across left-facing matte edges on 960x540 preview. Check low frames. Strong contrast may also mean a halo.' if mask else 'Mean absolute luma change versus the original at 960x540. Check high frames. Does not measure alignment or performance.',
        looks={},scope='Frame index pairing only. Check alignment, edges, lighting, shadows and color manually. Silent SDR previews. No automatic approval.')
    if mask:
        check(total>0,'No fully opaque foreground in matte.')
        evidence['lock']=dict(checked_per_look=total,changed=0,scope='RGB before encoding, matte 255 only',opaque_percent=[min(areas),max(areas)],empty_frames=empty,border_frames=borders)
    for k,a in stats.items():
        check(a,'No measurable boundary. Check matte.')
        val,f=(min if mask else max)(a)
        evidence['looks'][k]=dict(mean=round(statistics.mean(t[0] for t in a),3),review_frame=f,value=val,sampled_frames=len(a))
    put(d,'evidence.json',evidence)
    event(d,'verified',evidence)
    put(d,'progress.json',dict(phase='Ready',total=n))
    return evidence

def command(d,args,event):
    with (d/'take.lock').open('a') as f:
        fcntl.flock(f,fcntl.LOCK_EX)
        x=load(d,'evidence.json')
        if (d/'choice.json').exists():return load(d,'choice.json')
        op,*rest=args or ['brief']
        if op=='brief' and not rest:
            out=dict(frames=x['frames'],options=list(x['looks']),tools=['sources','compare','choose LOOK "English reason and visual review cues"'],goal='Choose a version for human audition. Read sources and compare in either order. Use an available lowercase look ID. Cite frames, limitations and next checks. No visual claims.')
        elif op=='sources' and not rest:out=dict(sources=x['sources'],exports=x['exports'])
        elif op=='compare' and not rest:out={k:v for k,v in x.items() if k not in ('sources','exports','tracks')}
        elif op=='choose' and len(rest)==2 and rest[0] in x['looks'] and 20<=len(rest[1].strip())<=2000:
            check({'sources','compare'}<={json.loads(line)['action'] for line in (d/'events.jsonl').read_text().splitlines()},'Read sources and compare first')
            out=dict(look=rest[0],reason=rest[1],decision='needs_review',clearance=False)
            put(d,'choice.json',out)
        else:raise ValueError('Use brief, sources, compare or choose LOOK "reason"')
        event(d,op,out);return out
