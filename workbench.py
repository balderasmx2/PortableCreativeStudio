"""Local desk routing. Module processes stay isolated and own their case traces."""
import atexit, hashlib, json, os, re, subprocess, threading, time
from pathlib import Path

ROOT=Path(__file__).resolve().parent
TOOLS={'lens':'Lens Lab','motion':'Motion','stop':'Stop Motion'}
children=[]
guard=threading.Lock()

def read(path):
    return json.loads(path.read_text())

def catalog(root=ROOT):
    outputs={}
    def add(path,label,digest):
        try:
            if not re.fullmatch('[0-9a-f]{64}',digest or '') or not path.is_file() or path.resolve()!=path:return
            rel=str(path.relative_to(root))
            key=hashlib.sha256((rel+digest).encode()).hexdigest()[:24]
            outputs[key]=(path,label,digest,path.stat().st_mtime)
        except (ValueError,OSError):return
    for case in (root/'runs').glob('??-*'):
        if case.is_symlink():continue
        try:
            if re.fullmatch('(?:pt|cf)-[a-f0-9]{10}',case.name) and (case/'results.json').is_file():
                for name,digest in read(case/'results.json')['outputs'].items():
                    if name in ('locked.mov','protected.mp4','matched.mov','framed.mov'):add(case/name,case.name+' · '+name,digest)
            if re.fullmatch('tk-[a-f0-9]{10}',case.name):
                for sub,file,label in [('relight','protected.mp4','Protected'),('night','night.mp4','Night')]:
                    folder=case/sub
                    if (folder/'state.json').exists() and read(folder/'state.json').get('phase')=='Ready':
                        r=read(folder/'report.json')
                        if r.get('case')==case.name:add(folder/file,label+' · '+case.name,r['output'])
                for k,r in read(case/'evidence.json').get('exports',{}).items():
                    if k in ('a','b'):add(case/(k+'.mp4'),'Composite '+k.upper()+' · '+case.name,r['sha256'])
            elif re.fullmatch('st-[a-f0-9]{10}',case.name):
                r=read(case/'evidence.json')
                for k in ('ember','tide','plate'):add(case/(k+'.mp4'),'Passage '+k.title()+' · '+case.name,r['sha256'][k])
        except (KeyError,OSError,ValueError,TypeError,AttributeError):continue
    for tool,pattern in [('lens','lens-*/export-*/trace.json'),('motion','pm-*/events.jsonl'),('stop','ot-*/state.json')]:
        for meta in (root/'modules'/tool/'runs').glob(pattern):
            try:
                folder=meta.parent
                if meta.resolve()!=meta:continue
                if tool=='lens':
                    r=read(meta)
                    if r['status']=='verified packets':add(folder/'finish.mp4','Lens Lab · '+folder.parent.name+' / '+folder.name,r['sha256'])
                elif tool=='stop':
                    for v in read(meta)['versions']:
                        if re.fullmatch('pass-[A-Za-z0-9_-]+',v['version']):
                            add(folder/v['version']/'timed.mov','Stop Motion · '+v['mode']+' / '+v['version'],v['output']['sha256'])
                else:
                    for line in meta.read_text().splitlines():
                        item=json.loads(line)
                        if item['tool']!='render':continue
                        r=item['result']
                        if r.get('validated') and re.fullmatch('[A-Za-z0-9_-]+',r['output']) and r['movie'] in ('motion.mov','motion.mp4'):
                            add(folder/r['output']/r['movie'],'Motion · '+r['output'],r['sha256'])
            except (KeyError,OSError,ValueError,TypeError,AttributeError):continue
    return outputs

def menu(root=ROOT):
    items=[]
    for key,(path,label,_,_) in sorted(catalog(root).items(),key=lambda it:-it[1][3]):
        case=path.parents[1]
        night=None
        if path.name=='night.mp4' and (case/'choice.json').is_file():
            if any((path.parent/file).is_file() for file in ('decision.json','baseline.json')):
                night=case.name
        items.append(dict(id=key,label=label,night=night,lighting=case.name if path.name=='protected.mp4' and case.name.startswith('tk-') else None))
    return items

def checked(key,root=ROOT):
    entry=catalog(root).get(key)
    if not entry:raise ValueError('Export unavailable. Refresh the list.')
    path,label,digest,_=entry
    with path.open('rb') as file:
        if hashlib.file_digest(file,'sha256').hexdigest()!=digest:raise ValueError('Export changed. Recheck the source.')
    return path

def shutdown():
    for child in children:
        if child.poll() is None:child.terminate()
atexit.register(shutdown)

def start(tool,source,mode=''):
    if mode and mode not in {'lens':('film','lens'),'motion':('smooth','steady','handheld','transfer'),'stop':('stop',)}.get(tool,()):
        raise ValueError('Unknown mode')
    if tool not in TOOLS:raise ValueError('Unknown tool')
    if not guard.acquire(False):raise ValueError('Another desk is opening.')
    try:
        if source=='pick':
            dialog=subprocess.run(['zenity','--file-selection','--title=Choose an SDR video for '+TOOLS[tool]],capture_output=True,text=True)
            if dialog.returncode:return dict(cancelled=True)
            path=Path(dialog.stdout.rstrip('\n'))
            if not path.is_file() or path.suffix.lower() not in ('.mov','.mp4','.mkv','.mxf','.webm','.avi','.m4v'):raise ValueError('Select a local video.')
            args=[str(path.resolve())]
        elif source=='demo':args=(['--lab'] if mode=='transfer' else []) if tool=='motion' else ['--demo']
        else:args=[str(checked(source))]
        python=Path('/usr/bin/python3') if tool=='stop' else ROOT/'.venv/bin/python'
        if not python.is_file():raise ValueError('Run ./setup.sh to enable Lens Lab and Motion.')
        module=ROOT/'modules'/tool
        children[:]=[p for p in children if p.poll() is None]
        logdir=ROOT/'runs'
        logdir.mkdir(exist_ok=True)
        with (logdir/'desk-errors.log').open('a') as errors:
            child=subprocess.Popen([str(python),'-B','studio.py',*args],cwd=module,env=dict(os.environ,HEADLESS='1'),stdout=subprocess.PIPE,stderr=errors,text=True)
        children.append(child)
        for line in child.stdout:
            url=line.strip()
            if re.fullmatch(r'http://127\.0\.0\.1:[0-9]+/[a-f0-9]{32,48}/(?:[a-z0-9_-]+/index\.html)?',url):
                with (logdir/'handoffs.jsonl').open('a') as log:
                    print(json.dumps(dict(at=time.time(),tool=tool,mode=mode,source=source,case=url.split('/')[-2] if url.endswith('html') else None,clearance=False)),file=log)
                return dict(url=url)
        raise ValueError('Could not open this clip. Check SDR timing, dependencies and runs/desk-errors.log.')
    finally:guard.release()
