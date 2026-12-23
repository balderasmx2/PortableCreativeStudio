import math
# Studio-defined values, never loaded from an operator payload.
LOCKS=dict(gamma=2.2,shutter=125,distortion=.224806,red=.228806)
LIMITS=dict(aperture=(1,22,4.5),edges=(0,2,1),threshold=(.5,2,1),grain=(0,3,1),shake=(0,3,1),vignette=(0,.5,.085),x=(0,1,.5),y=(0,1,.48))
def validate(changes):
    if type(changes)!=dict or changes.keys()-LIMITS.keys():raise ValueError('Unknown or locked studio setting')
    out={}
    for k,(low,high,default) in LIMITS.items():
        v=changes.get(k,default)
        if type(v) not in (float,int) or not math.isfinite(v) or not low<=v<=high:raise ValueError('Invalid '+k)
        out[k]=v
    return out
