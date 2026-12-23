"""Local evidence, one optional pair of bounded renders, one human-facing review."""
import fcntl,json,re,sys,time
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def case_dir(name):
    p=ROOT/'runs'/name
    if not re.fullmatch('lens-[a-z0-9_-]{8}',name) or p.is_symlink() or not (p/'samples.json').is_file():raise ValueError('Unknown studio session')
    return p
def read(p):
    return json.loads(p.read_text())
def events(p):
    f=p/'events.jsonl'
    if not f.exists():return []
    with f.open() as stream:
        fcntl.flock(stream,fcntl.LOCK_SH)
        return [json.loads(line) for line in stream]
def record(p,tool,r):
    with (p/'events.jsonl').open('a') as f:
        fcntl.flock(f,fcntl.LOCK_EX)
        f.write(json.dumps(dict(time=time.time(),tool=tool,result=r))+'\n')
def look_pair(p,d,args):
    from lens import main,sha,LOCKS,validate
    from types import SimpleNamespace
    if d['studio']!=LOCKS:raise ValueError('Studio locks changed')
    if len(args)!=10:raise ValueError('Use pair APERTURE EDGES GRAIN SHAKE VIGNETTE twice (10 numbers)')
    keys=['aperture','edges','grain','shake','vignette']
    looks=[validate({**d['controls'],**dict(zip(keys,map(float,args[j:j+5])))}) for j in [0,5]]
    if looks[0]==looks[1]:raise ValueError('Choose different controls for A and B')
    inputs=read(p/'input.json')
    src=Path(inputs['video']);mask=Path(inputs['matte']) if inputs['matte'] else None
    if sha(src)!=d['source'] or (sha(mask) if mask else 'manual ellipse')!=d['matte']:raise ValueError('Source or matte changed')
    base=validate(d['controls'])
    a=SimpleNamespace(video=src,matte=mask,focus=[base.pop('x'),base.pop('y')],**base)
    record(p,'rendering',dict(controls=looks,clearance=False))
    out=main(a,pair=looks,parent=p.name)
    t=read(out/'trace.json')
    if any(t[k]!=d[k] for k in ['source','matte','fps','frames','studio']):raise ValueError('Render mismatch')
    return out,t
def labeled(values):
    return {k:(f'{v:.4f}%' if k.startswith('pct_') and isinstance(v,(int,float)) else v)
            for k,v in values.items()}

def inspect(p,n,fps,i,j,paired):
    if not 0<=i<=j<n:raise ValueError('Invalid range')
    rows=read(p/'samples.json')
    if len(rows)!=n:raise ValueError('Incomplete evidence')
    r=dict(preview=p.name,frames=[i,j],seconds=[round(i/fps,4),round((j+1)/fps,4)],end_exclusive=True)
    for k,label in enumerate(['source_metrics','A','B'] if paired else ['source_metrics','template','median']):
        cols=zip(*(row[k] for row in rows[i:j+1]))
        r[label]={key:round(sum(col)/len(col),4) for key,col in zip(['mean_luma','pct_250_plus','pct_5_or_less','laplacian_sd','before_added_grain_sd'],cols)}
        r[label]=labeled(r[label])
    return r
def run(name,args):
    p=case_dir(name)
    with (p/'lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        prior=events(p)
        if any(e['tool']=='review' for e in prior):raise ValueError('Review recorded. Use a new preview.')
        d=read(p/'trace.json')
        if d['status']!='preview' or d['case']!=name or d.get('parent'):raise ValueError('Use the original studio session')
        n=d['frames'];fps=float(Fraction(d['fps']))
        tool=args[0] if args else 'brief'
        r=dict(case=name,source=d['source'][:12],clearance=False)
        pair=next((e['result'] for e in prior if e['tool']=='pair'),None)
        active=case_dir(pair['preview']) if pair else p
        cmd=str(ROOT/'go')+' '+name
        try:
            if tool=='brief' and len(args)<=1:
                r.update(frames=n,fps=fps,locked=d['studio'],controls=d['controls'],looks=d['recipes'],matte=d['matte'],cut_guards=d['cut_guards'],pair=pair,
                task=f'Use this same case ID throughout. Choose ranges with {cmd} inspect FIRST LAST (inclusive 0 to {n-1}). For a requested photographic finish, inspect first, then choose two distinct recipes. Run {cmd} pair APERTURE EDGES GRAIN SHAKE VIGNETTE APERTURE EDGES GRAIN SHAKE VIGNETTE (10 numbers, A then B). Aperture 1–22; smaller increases background blur. Edge softness multiplier 0–2; higher softens. Grain and shake multipliers 0–3. Vignette 0–0.5. A uses Template, B uses Shot median. Focus and studio locks stay fixed. One pair only. Inspect again after rendering. Use before_added_grain_sd for detail before synthetic grain; final laplacian_sd includes grain. Percent values are already scaled. Copy verbatim. These are global proxy statistics. Do not infer subject sharpness, clipping, artifacts or exact grain contribution from them. No visual inference. Report evidence, source, seconds, failures, tradeoffs and human checks in English. Record once via {cmd} review A|B|neither "reason" after pair or template|median|neither for metrics-only requests. No clearance.')
            elif tool=='inspect' and len(args)==3:
                r.update(inspect(active,n,fps,int(args[1]),int(args[2]),bool(pair)))
            elif tool=='pair':
                if pair:raise ValueError('Pair already rendered. Inspect again.')
                if not any(e['tool']=='inspect' for e in prior):raise ValueError('Inspect source first')
                out,t=look_pair(p,d,args[1:])
                r.update(inspect(out,n,fps,0,n-1,True),controls=t['pair'],locked=t['studio'],output=t['output'],next_step=f'Use {cmd} inspect FIRST LAST before review A|B|neither')
            elif tool=='review' and len(args)==3 and 0<len(args[2].strip())<=5000:
                candidate=args[1].lower()
                if candidate not in (('a','b','neither') if pair else ('template','median','neither')):raise ValueError('Invalid candidate')
                if not any(e['tool']=='inspect' and e['result'].get('preview',name)==active.name for e in prior):raise ValueError('Inspect current evidence first')
                r.update(candidate=candidate,preview=active.name,reason=args[2],decision='needs_review')
            else:raise ValueError('Use brief, inspect, pair or review')
        except Exception as e:
            r.update(error=str(e),action=tool);tool='failed'
        record(p,tool,r)
        return r
if __name__=='__main__':
    try:
        r=run(sys.argv[1],sys.argv[2:]);print(json.dumps(r));sys.exit(int('error' in r))
    except (ValueError,IndexError,OSError) as exc:sys.exit(str(exc))
