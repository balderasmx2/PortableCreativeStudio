"""Reproducible night skyline with a protected foreground focus chart."""
import cv2 as cv
import numpy as np
import tempfile,subprocess
from pathlib import Path
from lens import ROOT,main
from types import SimpleNamespace

def build():
    (ROOT/'runs').mkdir(exist_ok=True)
    folder=Path(tempfile.mkdtemp(dir=ROOT/'runs',prefix='night-'))
    rng=np.random.default_rng(411)
    y,x=np.indices((540,1200),dtype='f')
    image=np.clip(np.array([58,15,15])+np.exp(-((y-335)/158)**2)[:,:,None]*[85,83,207],0,255).astype('uint8')
    cv.circle(image,(815,220),101,(147,224,255),-1,cv.LINE_AA)
    for layer in range(3):
        for col in range(0,1200,52):
            top=int(rng.integers(152,345))+layer*66
            if 690<col<890:top+=100
            cv.rectangle(image,(col,top),(col+50,540),(88-25*layer,49-15*layer,87-34*layer),-1)
            for yy in range(top+8,540,15):
                for xx in range(col+6,col+45,10):
                    if rng.random()>.55:cv.rectangle(image,(xx,yy),(xx+4,yy+6),(151,201,254),-1)
    for _ in range(65):
        cv.circle(image,(int(rng.integers(1200)),int(rng.integers(390,540))),int(rng.integers(1,6)),(90,187,255),-1,cv.LINE_AA)
    chart=np.zeros((540,960,3),dtype='uint8')
    matte=np.full((540,960),255,dtype='uint8')
    center=(346,273)
    for img,color in [(matte,0),(chart,(23,16,22))]:
        cv.rectangle(img,(329,384),(363,539),color,-1)
        cv.circle(img,center,141,color,-1,cv.LINE_AA)
    for i in range(120):
        angle=i*3
        cv.ellipse(chart,center,(110,110),0,angle,angle+1.5,(131,210,245),-1,cv.LINE_AA)
    for r in (114,130,135):cv.circle(chart,center,r,(144,207,244),1,cv.LINE_AA)
    cv.circle(chart,center,52,(23,16,22),-1)
    cv.putText(chart,'L / L',(310,283),cv.FONT_HERSHEY_DUPLEX,.9,(161,226,252),2,cv.LINE_AA)
    def writer(path,fmt):
        return subprocess.Popen(['ffmpeg','-v','error','-f','rawvideo','-pix_fmt',fmt,'-s','960x540','-r','24','-i','pipe:0','-c:v','libx264','-crf','12','-pix_fmt','yuv420p',str(path)],stdin=subprocess.PIPE)
    src=folder/'Night.mp4';mask=folder/'mask.mp4'
    a=writer(src,'bgr24');b=writer(mask,'gray')
    for i in range(72):
        img=image[:,i*2:i*2+960].copy()
        img[matte<128]=chart[matte<128]
        a.stdin.write(img.tobytes());b.stdin.write(matte.tobytes())
    a.stdin.close();b.stdin.close()
    if a.wait() or b.wait():raise RuntimeError('Demo encode failed')
    return main(SimpleNamespace(video=src,matte=mask,focus=[.36,.5],aperture=3.2,grain=.7,shake=.35,vignette=.085))
if __name__=='__main__':build()
