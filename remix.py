import json, subprocess, statistics, hashlib, time, fcntl
from pathlib import Path
from contextlib import ExitStack
from stageplan import coverage,motion_note,path_note

names=['plate','ember','tide']
def put(d,k,obj):
    tmp=d/(k+'.tmp')
    tmp.write_text(json.dumps(obj,indent=2))
    tmp.replace(d/k)

def load(d,k):
    return json.loads((d/k).read_text())

def prompt(p,look):
    c,l=p['camera'],p['light']
    mood={'ember':'Sunset, vermilion mountain ridges, gold haze and a low sun on the right','tide':'Blue hour, layered indigo ridges, turquoise mist and a crescent moon on the left'}[look]
    return (f"{p['shot']} | {mood}. Paper-cut silhouettes, drifting birds, layered parallax. "
            f"One unbroken 6 second shot, 24 fps, 16:9. Planned {c['lens']} mm lens on a 36 mm gate, camera height {c['height']} m, "
            f"{motion_note(p)} {path_note(p,c)} Lateral move {c['travel']} m, forward travel {c['dolly']} m. Key reference {l['kelvin']} K, {l['direction']} degrees azimuth. "
            "Generate the environment only. Keep the supplied subject matte, motion, silhouette, red scarf and staff unchanged. No new characters, text, cuts or retiming.")

def render(d,p,event):
    from PIL import Image,ImageChops,ImageStat,ImageFilter
    import worlds
    scores={n:[] for n in names[1:]}
    total=0
    with ExitStack() as stack:
        enc=[]
        for n in names+['strip','matte']:
            size='960x1620' if n=='strip' else '960x540'
            codec=['-c:v','libvpx-vp9','-deadline','realtime','-cpu-used','7','-b:v','0','-crf','21','-g','12','-row-mt','1'] if n=='strip' else ['-c:v','libx264','-preset','veryfast','-crf','15','-movflags','faststart']
            path=d/('strip.webm' if n=='strip' else n+'.mp4')
            enc.append(stack.enter_context(subprocess.Popen(['ffmpeg','-v','error','-f','rawvideo','-s',size,'-pix_fmt','rgb24','-r','24','-i','-',*codec,'-threads','3','-pix_fmt','yuv420p',str(path)],stdin=subprocess.PIPE)))
        strip=Image.new('RGB',(960,1620))
        for i in range(144):
            layers,alpha=worlds.frame(p,i)
            core=alpha.point(lambda v:255 if v==255 else 0)
            count=core.histogram()[255]
            if not count:raise ValueError('No opaque subject')
            total+=count
            # Neighbour contrast across the subject boundary at a 3-pixel baseline.
            inside=alpha.point(lambda v:255 if v>127 else 0)
            edge=ImageChops.subtract(inside,ImageChops.offset(inside,3,0))
            for j,(n,img) in enumerate(zip(names,layers)):
                if j:
                    delta=ImageChops.difference(img,layers[0])
                    if any(hi for _,hi in ImageStat.Stat(delta,core).extrema):
                        raise ValueError('Protected pixel changed at frame '+str(i))
                    luma=img.convert('L')
                    diff=ImageChops.difference(luma,ImageChops.offset(luma,3,0))
                    scores[n].append(round(ImageStat.Stat(diff,edge).mean[0],2))
                enc[j].stdin.write(img.tobytes())
                strip.paste(img,(0,j*540))
                if i==72:img.save(d/(n+'.jpg'),quality=94)
            enc[3].stdin.write(strip.tobytes())
            enc[4].stdin.write(alpha.convert('RGB').tobytes())
            if i%4==0:put(d,'progress.json',dict(frame=i,phase='Rendering'))
        for proc in enc:proc.stdin.close()
        if any(proc.wait() for proc in enc):raise ValueError('Video encode failed')
    checks={}
    for n in names+['strip','matte']:
        path=d/('strip.webm' if n=='strip' else n+'.mp4')
        cmd=['ffprobe','-v','error','-count_frames','-select_streams','v:0','-show_entries','stream=nb_read_frames,r_frame_rate','-of','json',str(path)]
        s=json.loads(subprocess.check_output(cmd))['streams'][0]
        if s['nb_read_frames']!='144' or s['r_frame_rate']!='24/1':raise ValueError('Timing mismatch')
        checks[n]=hashlib.sha256(path.read_bytes()).hexdigest()
    stats={}
    for k,a in scores.items():
        stats[k]=dict(mean=round(statistics.mean(a),2),minimum=min(a),weakest_frame=a.index(min(a)),prompt=prompt(p,k))
    result=dict(shot=p['shot'],frames=[0,143],fps=24,opaque_pixels_checked_per_look=total,changed_opaque_pixels=0,
        scope='Exact RGB check before compression, only alpha 255. Inspect edges, contact and encoded copies by eye.',
        metric='Mean absolute luma difference across the left-facing silhouette, horizontal 3 px step, 8-bit. Higher means stronger edge contrast, not better art.',
        looks=stats,sha256=checks,clearance=False)
    put(d,'evidence.json',result)
    event(d,'studio-render',result)
    put(d,'progress.json',dict(frame=143,phase='Ready'))

def command(d,p,args,event):
    with (d/'remix.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        data=load(d,'evidence.json')
        op,*rest=args or ['brief']
        if (d/'choice.json').exists():return load(d,'choice.json')
        if op=='brief' and not rest:
            result=dict(shot=p['shot'],frames=[0,143],goal='Keep the traveler easy to read against the landscape. Weigh edge contrast and mood. F0 is first, F1 second. Mean and minimum do not prove a trend or superiority at every frame. Do not claim visual observations.',
             tools=['camera','compare','choose ember "English reason and review cue"','choose tide "English reason and review cue"'],
             scope='Choose the order of camera and compare. Read both before choosing one. Cite the measured contrast and a frame for the editor. No visual claims or approval.')
        elif op=='camera' and not rest:result=coverage(p)
        elif op=='compare' and not rest:result={k:v for k,v in data.items() if k!='sha256'}
        elif op=='choose' and len(rest)==2 and rest[0] in names[1:] and 20<=len(rest[1].strip())<=2000:
            done={json.loads(e)['action'] for e in (d/'events.jsonl').read_text().splitlines()}
            if not {'camera','compare'}<=done:raise ValueError('Read camera and compare first')
            result=dict(look=rest[0],reason=rest[1],decision='needs_review',clearance=False)
            put(d,'choice.json',result)
        else:raise ValueError('Use brief, camera, compare or choose LOOK "English reason and review cue"')
        event(d,op,result)
        return result
