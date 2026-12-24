"""Private preview and intake helpers for the loopback desk."""
from pathlib import Path
from functools import lru_cache
import json,subprocess,re,secrets,shutil
from fractions import Fraction
from urllib.parse import unquote
from takes import check

EXT={'.mp4','.mov','.mxf','.mkv','.webm'}
def accept(p):
    return p.is_file() and not p.is_symlink() and p.suffix.lower() in EXT

def local_copy(root,stream,name,size):
    name=unquote(name)
    check(0<len(name.encode())<=240 and Path(name).name==name and not any(ord(c)<32 for c in name) and Path(name).suffix.lower() in EXT,'Choose an MP4, MOV, MKV, WebM or MXF file.')
    check(0<size<=min(32*1024**3,shutil.disk_usage(root).free//2),'File too large for staging. Use Browse in place instead.')
    folder=root/'runs'/('intake-'+secrets.token_hex(10))
    folder.mkdir(mode=0o700,parents=True)
    dest=folder/name
    try:
        with dest.open('xb') as f:
            while size:
                block=stream.read(min(size,1024**2))
                check(block,'Incomplete file copy')
                f.write(block);size-=len(block)
        return dest
    except Exception:
        dest.unlink(missing_ok=True)
        raise

def clip(p):
    check(accept(p),'Clip unavailable. Reconnect the source drive.')
    args=['/usr/bin/ffprobe','-v','error','-protocol_whitelist','file','-select_streams','v:0','-show_entries','stream=width,height,avg_frame_rate,codec_name:format=duration','-of','json',str(p)]
    j=json.loads(subprocess.check_output(args,timeout=20))
    check(j.get('streams'),'No readable picture stream.')
    z=j['streams'][0]
    fps=z.get('avg_frame_rate','0/0')
    return dict(name=p.name,width=z['width'],height=z['height'],fps=float(Fraction(fps)) if fps!='0/0' else 0,codec=z.get('codec_name',''),seconds=float(j.get('format',{}).get('duration',0)))

def history(root):
    cases=[]
    for d in (root/'runs').glob('??-*'):
        if not re.fullmatch(r'(cf|pt)-[a-f0-9]{10}',d.name) or d.is_symlink():continue
        try:
            state=json.loads((d/'progress.json').read_text())
            if state.get('phase')!='Ready':continue
            info=json.loads((d/'results.json').read_text())
            src=info['sources']
            name=(src[0] if isinstance(src,list) else src['plate'])['name']
            kind='Local Warp' if info.get('warp') else 'Adaptive' if info.get('adaptive') else 'Auto conform' if d.name.startswith('cf-') else 'Performance lock'
            cases.append(dict(id=d.name,name=name,kind=kind,frames=info['frames'],reviewed=(d/'decision.json').is_file(),stamp=(d/'results.json').stat().st_mtime))
        except (ValueError,KeyError,IndexError,TypeError,OSError):continue
    return sorted(cases,key=lambda x:x['stamp'],reverse=True)[:24]

@lru_cache(maxsize=36)
def jpeg(path,stamp,filtergraph):
    return subprocess.check_output(['/usr/bin/ffmpeg','-nostdin','-v','error','-protocol_whitelist','file','-threads','2','-i',str(path),'-an','-vf',filtergraph,'-frames:v','1','-f','image2pipe','-c:v','mjpeg','-q:v','3','-'],timeout=18)

def preview(root,key):
    # Only previews of locally generated outputs are available here.
    spec={
        'stage':('runs/st-*/strip.jpg','scale=680:-2'),
        'world':('runs/st-*/strip.webm','scale=680:-2'),
        'matte':('runs/tk-*/a.mp4','scale=680:-2'),
        'day':('runs/tk-*/night/night.mp4','scale=680:-2'),
        'relight':('runs/tk-*/relight/protected.mp4','scale=680:-2'),
        'motion':('modules/motion/runs/pm-*/before.webm','scale=680:-2'),
        'lens':('modules/lens/runs/lens-*/review.webm','scale=680:-2'),
        'stop':('modules/stop/runs/*/0.jpg','scale=680:-2')}
    if key=='latest':
        recent=history(root)
        if not recent:return b''
        paths=[root/'runs'/recent[0]['id']/'review.webm']
        vf="select=eq(n\\,%d),crop=iw:ih/2:0:0,scale=1600:450"%min(int(recent[0]['frames']*.37),75)
    else:
        pattern,vf=spec[key]
        paths=sorted(root.glob(pattern),key=lambda p:p.stat().st_mtime,reverse=True)
    for p in paths:
        if p.is_file() and p.resolve()==p.absolute():
            return jpeg(p,p.stat().st_mtime_ns,vf)
    return b''
