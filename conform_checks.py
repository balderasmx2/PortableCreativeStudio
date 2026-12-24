"""Reproducible, maskless fixtures for automatic conform."""
import unittest,tempfile
from pathlib import Path
import numpy as np
import cv2 as cv
import conform as c
from remix import put,load
import performance


class Conform(unittest.TestCase):
    def test_cuts_and_rates(self):
        self.assertEqual(c.cuts([0,1,1,65,2,1]),[0,3,6])
        thumb=np.random.default_rng(4).integers(0,255,(8,72,128),dtype='uint8')
        indices,_=c.temporal(np.repeat(thumb,2,axis=0),thumb,.5)
        self.assertEqual(indices, np.repeat(np.arange(8),2).tolist())

    def test_steady_and_drift(self):
        meta=dict(w=960,h=540,tc=None,fps='24')
        t=np.linspace(0,1,48)
        src=np.float32([[100,30],[840,60],[110,450],[660,470],[200,220],[400,260]])
        fits=[]
        for time in t:
            p=[time*11,2.,1.,1.018]
            M=c.matrix(p,960,540)
            fits.append(dict(src=src,ref=src@M[:,:2].T+M[:,2],params=p,matches=6))
        rows=c.plan([meta,meta],list(range(48)),[dict(shot=1,start=0,end=48,score=.8)],fits)
        self.assertEqual(rows[24]['method'],'drift')
        self.assertGreater(rows[-1]['dx'],rows[0]['dx']+7)
        self.assertEqual(len(set(r['zoom'] for r in rows)),1)
        for r in rows:
            A=c.crop_mat(r,960,540)@np.vstack((r['affine'],[0,0,1]))
            pts=[np.linalg.inv(A)@[x,y,1] for x in [0,959] for y in [0,539]]
            self.assertTrue(all(1<=x<=958 and 1<=y<=538 for x,y,_ in pts))

    def test_no_evidence(self):
        self.assertEqual(c.measure(None,None,None,None),(None,None,0))
        self.assertGreater(c.crop_needed(c.matrix([110,0,0,1],960,540),960,540),1.1)

    def test_video(self):
        with tempfile.TemporaryDirectory() as t:
            d=Path(t)/'cf-1234567890';d.mkdir()
            paths={k:str(d/(k+'.mp4')) for k in ('plate','a')}
            put(d,'inputs.json',paths)
            rng=np.random.default_rng(22)
            img=cv.GaussianBlur(rng.integers(0,255,(360,640,3),dtype='uint8'),(7,7),1.6)
            frames=[]
            for i in range(18):
                a=img.copy()
                cv.rectangle(a,(40+25*i,80),(160+25*i,200),(255,240,180),-1)
                frames.append(a)
            for k,seq in [('plate',frames),('a',[frames[0]]*2+frames)]:
                enc=cv.VideoWriter(paths[k],cv.VideoWriter_fourcc(*'mp4v'),24,(640,360))
                for frame in seq:enc.write(np.roll(frame,8,axis=1) if k=='a' else frame)
                enc.release()
            c.run(d)
            report=load(d,'results.json')
            self.assertEqual(report['frames'],18)
            self.assertEqual(len(report['outputs']),2)
            self.assertGreater(report['corrected'],12)
            self.assertEqual(report['unused'][:2],[0,1])
            def call(*args):return performance.command(d,list(args),lambda *a:None)
            self.assertFalse(call('brief')['results']['clearance'])
            call('inspect','2')
            self.assertEqual(call('choose','aligned','Review F2')['decision'],'needs_review')
