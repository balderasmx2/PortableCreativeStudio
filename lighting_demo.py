"""Build a public, self-contained night baseline. No preselected agent verdict."""
from contextlib import ExitStack
from pathlib import Path
import tempfile
import light,remix,takes,worlds

def build(root,event,demo='relight'):
    takes.check(demo in ('matte','day','relight'),'Unknown exercise')
    runs=root/'runs'
    runs.mkdir(exist_ok=True)
    import secrets
    case=runs/('tk-'+secrets.token_hex(5))
    case.mkdir(mode=0o700)
    plan=remix.load(root,'traveler.json')
    with tempfile.TemporaryDirectory(dir=case) as tmp:
        folder=Path(tmp)
        paths={k:folder/(k+'.mp4') for k in ('plate','a','matte')}
        with ExitStack() as stack:
            encoders=[takes.encoder(stack,path,960,540,'24') for path in paths.values()]
            for i in range(48):
                layers,matte=worlds.frame(plan,i*3)
                for enc,im in zip(encoders,(layers[0],layers[2],matte.convert('RGB'))):
                    enc.stdin.write(im.tobytes())
            for enc in encoders:
                enc.stdin.close()
                takes.check(enc.wait()==0,'Failed to encode sample footage.')
        takes.run(case,paths,event)
        if demo=='matte':return case
        remix.put(case,'choice.json',dict(look='a',reason='Single sample background supplied by the fixture.',fixture=True,clearance=False))
        light.cache_sources(case,folder,event)
    light.render(case,case/'lighting-inputs',event)
    if demo=='day':return case
    data=dict(choice='night',reason='Starting grade for the built-in lighting exercise. No agent decision yet.',fixture=True,clearance=False)
    remix.put(case/'night','baseline.json',data)
    event(case,'sample-baseline',data)
    return case
