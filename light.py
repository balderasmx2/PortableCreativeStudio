"""Optional SDR night treatment. Never changes the locked version."""
import fcntl,json,statistics,shutil,tempfile
from pathlib import Path
from contextlib import ExitStack
from PIL import Image, ImageChops, ImageFilter
from takes import check, digest, read_frames, encoder, probe
from remix import load, put

def shade(plate,world,alpha,protect=False):
    base=Image.composite(plate,world,alpha)
    box=alpha.getbbox()
    if not box:return (base,base.copy(),base.copy()) if protect else (base,base.copy())
    # Low-frequency ambient cue only. Preserve bright speculars and suppress daylight mids.
    field=world.resize((96,54),Image.Resampling.BOX).filter(ImageFilter.GaussianBlur(3))
    tint=field.point([round(min(255,g+0.37*x)) for g in (133,145,167) for x in range(256)])
    tint=tint.resize(plate.size,Image.Resampling.BILINEAR).crop(box)
    src=plate.crop(box)
    mid=ImageChops.multiply(src,tint)
    spec=src.convert('L').point(lambda x:round(195*(max(0,x-185)/70)**3))
    graded=Image.composite(src,mid,spec)
    out=world.copy()
    out.paste(graded,box,alpha.crop(box))
    if not protect:return base,out
    # Retain original shadows through code 10. Smooth transition to Night at 64.
    def weight(y):
        t=min(1,max(0,(y-10)/54))
        return round(255*(1-t*t*(3-2*t)))
    protected=Image.composite(src,graded,src.convert('L').point(weight))
    variant=world.copy()
    variant.paste(protected,box,alpha.crop(box))
    return base,out,variant

def verify(base,out,alpha):
    outside=alpha.point(lambda x:255 if x==0 else 0)
    diff=ImageChops.difference(base,out)
    check(not diff.getbbox() or not Image.composite(diff,Image.new('RGB',base.size),outside).getbbox(),'Background changed')
    solid=alpha.point(lambda x:255 if x==255 else 0)
    n=solid.histogram()[255]
    row=dict(background=outside.histogram()[255],opaque=n)
    if n:
        for k,im in [('locked',base),('night',out)]:
            hist=im.convert('L').histogram(solid)
            row[k]=round(sum(i*v for i,v in enumerate(hist))/n,3)
            row[k+'_dark']=round(sum(hist[:6])*100/n,4)
    return row

def cache_sources(d,folder,event):
    """Copy just the selected triplet to a private case directory."""
    meta=load(d,'sources.json')
    choice=load(d,'choice.json')['look']
    check(choice in ('a','b'),'Unknown version')
    dest=d/'lighting-inputs'
    check(not dest.exists() and not dest.is_symlink(),'Inputs already staged')
    hashes={}
    with tempfile.TemporaryDirectory(dir=d) as scratch:
        files=Path(scratch)/'media'
        files.mkdir(mode=0o700)
        for k in ('plate',choice,'matte'):
            src=folder/meta[k]['name']
            check(src.parent==folder and src.is_file() and not src.is_symlink(),'Invalid source')
            dst=files/src.name
            with src.open('rb') as source,dst.open('xb') as target:
                shutil.copyfileobj(source,target,1024*1024)
            dst.chmod(0o400)
            hashes[k]=digest(dst)
            check(hashes[k]==meta[k]['sha256'],'Source mismatch: '+k)
        files.rename(dest)
    event(d,'lighting-cache',dict(hashes=hashes))

def baseline(d):
    folder=d/'night'
    if (folder/'decision.json').is_file():return load(folder,'decision.json')
    if (folder/'baseline.json').is_file():return load(folder,'baseline.json')
    return {}

def cached(d):
    folder=d/'lighting-inputs'
    return folder.is_dir() and not folder.is_symlink()

def render(d,folder,event,protect=False):
    choice=load(d,'choice.json')['look']
    meta=load(d,'sources.json')
    check('matte' in meta and choice in ('a','b'),'Choose a masked version first.')
    paths={k:folder/meta[k]['name'] for k in ('plate',choice,'matte')}
    check(all(p.parent==folder and not p.is_symlink() and p.is_file() for p in paths.values()),'Choose the original source folder.')
    stage='relight' if protect else 'night'
    name='protected.mp4' if protect else 'night.mp4'
    height=1620 if protect else 1080
    if protect:
        prior=load(d/'night','report.json')
        check(load(d/'night','state.json')['phase']=='Ready' and bool(baseline(d)),'Finish Night review first')
        check(prior['look']==choice and prior['hashes']=={k:meta[k]['sha256'] for k in paths},'Night source mismatch')
        previous=load(d/'night','frames.json')
    dest=d/stage
    dest.mkdir(exist_ok=False)
    def progress(i,phase='Rendering'):
        put(dest,'state.json',dict(frame=i,total=n,phase=phase))
    v=meta['plate']
    w,h,n,fps=v['width'],v['height'],v['frames'],v['rate']
    progress(0,'Checking sources')
    try:
        def confirm():
            for k,p in paths.items():check(digest(p)==meta[k]['sha256'],'Source mismatch: '+k)
        confirm()
        event(d,stage+'-start',dict(look=choice,frames=[0,n-1]))
        rows=[]
        with ExitStack() as stack:
            streams={k:read_frames(stack,p,w,h,k=='matte') for k,p in paths.items()}
            movie=encoder(stack,dest/name,w,h,fps)
            proxy=encoder(stack,dest/'pair.webm',960,height,fps,True)
            for i in range(n):
                imgs={}
                for k,stream in streams.items():
                    fmt='L' if k=='matte' else 'RGB'
                    imgs[k]=Image.frombytes(fmt,(w,h),stream.stdout.read(w*h*len(fmt)))
                frames=shade(imgs['plate'],imgs[choice],imgs['matte'],protect)
                row=dict(frame=i,**verify(frames[0],frames[1],imgs['matte']))
                if protect:
                    check(row==previous[i],'Night measurement drift at F'+str(i))
                    alt=verify(frames[0],frames[2],imgs['matte'])
                    if row['opaque']:
                        row.update(protected=alt['night'],protected_dark=alt['night_dark'])
                        check(row['protected_dark']<=row['night_dark'],'Increased near-black coverage')
                rows.append(row)
                movie.stdin.write(frames[-1].tobytes())
                for frame in frames:
                    proxy.stdin.write(frame.resize((960,540),Image.Resampling.BILINEAR).tobytes())
                progress(i+1)
            for reader in streams.values():check(not reader.stdout.read(1) and reader.wait()==0,'Decode failed')
            for proc in (movie,proxy):
                proc.stdin.close()
                check(proc.wait()==0,'Encoder failed')
        progress(n,'Verifying')
        confirm()
        for filename,size in [(name,(w,h)),('pair.webm',(960,height))]:
            info=probe(dest/filename)
            check((info['width'],info['height'])==size and info['frames']==n and info['rate']==fps,'Output timing mismatch')
            if filename.endswith('mp4'):check(info['cfr'] and info['start']==0,'Unexpected timing')
        valid=[r for r in rows if r['opaque']]
        check(bool(valid),'No opaque samples')
        worst=max(valid,key=lambda r:r['night_dark']-r['locked_dark'])
        report=dict(case=d.name,look=choice,frames=[0,n-1],fps=fps,measured_frames=len(valid),
                    hashes={k:meta[k]['sha256'] for k in paths},output=digest(dest/name),
                    background_checked=sum(r['background'] for r in rows),background_changed=0,
                    peak_dark_increase=worst,review_frame=load(d,'evidence.json')['looks'][choice]['review_frame'],
                    means={k:round(statistics.mean(r[k] for r in valid),3) for k in ('locked','night','locked_dark','night_dark')},
                    scope='SDR proxy grade in encoded RGB. Frame-average luma (0-255) and percent at or below 5 on matte 255. Matte 0 RGB verified before encoding. No retiming, warping, shadow or reflection synthesis. Inspect moving edges and dark detail. Silent. Human review required.',clearance=False)
        if protect:
            report['means'].update({k:round(statistics.mean(r[k] for r in valid),3) for k in ('protected','protected_dark')})
            report.update(parent=prior['output'],recipe='Restore plate through luma 10, smooth fade to Night at 64 before compositing. No changes to frame mapping.',improved_frames=sum(r['protected_dark']<r['night_dark'] for r in valid))
        put(dest,'frames.json',rows)
        put(dest,'report.json',report)
        event(d,stage+'-verified',report)
        progress(n,'Ready')
    except Exception as e:
        event(d,stage+'-failed',str(e))
        put(dest,'state.json',dict(error=str(e)))
        raise

def command(d,args,event):
    p=d/'night'
    with (d/'take.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        check(load(p,'state.json').get('phase')=='Ready','Night preview unavailable')
        if (p/'decision.json').exists():return load(p,'decision.json')
        op,*rest=args or ['brief']
        report=load(p,'report.json')
        if op=='brief' and not rest:
            out=dict(report=report,tools=['night inspect FRAME','night choose locked|night|hold "English rationale"'],
                     goal='Assess shadow loss and subject brightness. Inspect at least one frame before recommending a human audition. Metrics cannot prove realism. No visual claims or clearance.')
        elif op=='inspect' and len(rest)==1 and rest[0].isdigit():
            rows=load(p,'frames.json')
            f=int(rest[0])
            check(f<len(rows),'Frame outside shot')
            out=rows[max(0,f-2):f+3]
        elif op=='choose' and len(rest)==2 and rest[0] in ('locked','night','hold') and 20<=len(rest[1].strip())<=2000:
            check(any(json.loads(s)['action']=='night-inspect' for s in (d/'events.jsonl').read_text().splitlines()),'Inspect a frame first')
            out=dict(choice=rest[0],reason=rest[1],decision='needs_review',clearance=False)
            put(p,'decision.json',out)
        else:raise ValueError('Use night brief, night inspect FRAME or night choose locked|night|hold "reason"')
        event(d,'night-'+op,out)
        return out

def relight(d,args,event):
    """One serialized trial using verified local copies, or manual folder selection."""
    p=d/'relight'
    with (d/'take.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        check(bool(baseline(d)),'Complete the first night review.')
        check(not d.is_symlink() and not p.is_symlink(),'Invalid review folder')
        if (p/'decision.json').exists():return load(p,'decision.json')
        if (d/'relight-skip.json').exists():return load(d,'relight-skip.json')
        op,*rest=args or ['brief']
        state=load(p,'state.json') if (p/'state.json').exists() else {}
        check(not state.get('error'),'Render failed. Check Studio.')
        ready=state.get('phase')=='Ready'
        report=load(p if ready else d/'night','report.json')
        if not ready and report.get('case')!=d.name:
            report=dict(report,case=d.name,baseline_imported=True)
        if op=='brief' and not rest:
            out=dict(report=report,prepared=ready,local_inputs=cached(d),previous=baseline(d)['choice'],sample=baseline(d).get('fixture',False),
                     tools=['relight inspect FRAME','relight choose locked|night|protected|hold "English reason"'] if ready else ['relight protect','relight skip "reason for keeping the prior review"'],
                     goal='Compare near-black coverage and average brightness. Inspect the peak and edge cues. Lower near-black coverage alone cannot prove texture or realism. Recommend a human audition only.' if ready else 'If warranted use relight protect once. With local_inputs=true wait for verification, then inspect both cues. Otherwise stop for folder selection. If unwarranted use relight skip with a reason.')
        elif op=='skip' and not p.exists() and len(rest)==1 and 20<=len(rest[0].strip())<=2000:
            out=dict(choice='skip',reason=rest[0],decision='needs_review',clearance=False)
            put(d,'relight-skip.json',out)
        elif op=='protect' and not rest:
            if ready:out=dict(prepared=True,rendered_now=False,report=report)
            elif cached(d):
                check(not p.exists(),'Render already started. Check Studio.')
                event(d,'relight-request',dict(look=report['look'],frames=report['frames']))
                render(d,d/'lighting-inputs',event,protect=True)
                out=dict(prepared=True,rendered_now=True,report=load(p,'report.json'),
                         next='Use relight inspect for peak_dark_increase.frame and review_frame, then relight choose with a reason.')
            else:
                out=dict(requested=True,next='Return to Studio to confirm the source folder. Stop here.')
                put(d,'relight-request.json',out)
        elif not ready:raise ValueError('Use relight brief. Studio must prepare the trial first.')
        elif op=='inspect' and len(rest)==1 and rest[0].isdigit():
            rows=load(p,'frames.json')
            f=int(rest[0])
            check(f<len(rows),'Frame outside shot')
            out=dict(frame=f,rows=rows[max(0,f-2):f+3])
        elif op=='choose' and len(rest)==2 and rest[0] in ('locked','night','protected','hold') and 20<=len(rest[1].strip())<=2000:
            seen=set()
            for line in (d/'events.jsonl').read_text().splitlines():
                item=json.loads(line)
                if item['action']=='relight-inspect':seen.add(item['result']['frame'])
            check({report['peak_dark_increase']['frame'],report['review_frame']}<=seen,'Inspect both requested frames first')
            out=dict(choice=rest[0],reason=rest[1],decision='needs_review',clearance=False,output=report['output'])
            put(p,'decision.json',out)
        else:raise ValueError('Use relight brief, protect, inspect FRAME or choose LOOK "reason"')
        event(d,'relight-'+op,out)
        return out
