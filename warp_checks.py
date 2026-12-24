"""Small reproducible maskless warps and baseline selection."""
import unittest,tempfile
from pathlib import Path
import numpy as np
import adaptive,localwarp as w
from remix import put

class WarpTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d=Path(tmp.name)
        self.pts=[[x,y,1.,0.,1] for y in range(75,115,12) for x in range(65,105,12)]
        self.meta=[dict(w=320,h=180)]

    def test_no_support(self):
        self.assertFalse(w.grid([],320,180).any())
        self.assertFalse(w.grid(self.pts[:1],320,180).any())

    def test_direction_and_bound(self):
        pts=self.pts+[[x+150,y,-1.,0.,1] for x,y,*_ in self.pts]
        a=w.grid(pts,320,180)
        self.assertGreater(a[7,7,0],.6)
        self.assertLess(a[7,19,0],-.6)
        self.assertLessEqual(np.max(np.linalg.norm(a,axis=2)),1.5)

    def test_no_leak(self):
        rows=[dict(flags=s) for s in ['','','MANUAL']]
        shots=[dict(start=0,end=1),dict(start=1,end=3)]
        w.prepare(self.d,self.meta,rows,shots,[self.pts,[],self.pts])
        self.assertGreater(rows[0]['local_max_px'],0)
        self.assertEqual([0,0],[r['local_max_px'] for r in rows[1:]])

    def test_inverse_render(self):
        row=dict(frame=0,flags='',affine=[[1,0,0],[0,1,0]],zoom=1)
        w.prepare(self.d,self.meta,[row],[dict(start=0,end=1)],[self.pts])
        img=np.zeros((180,320,3),np.uint16)
        img[92,84]=64000
        out,_=w.render(img,row,320,180,self.d)
        self.assertEqual(85,np.argmax(out[92,:,0]))

    def test_matching_adaptive_only(self):
        prior=self.d/'cf-aaa'
        d=self.d/'cf-bbb'
        d.mkdir();prior.mkdir()
        rows=[dict(ai_frame=0)]
        (prior/'matched.mov').write_bytes(b'fixture')
        put(prior,'checked.json',rows)
        put(prior,'results.json',dict(adaptive={'frames':1},sources=self.meta,outputs={'matched.mov':w.c.fa.sha(prior/'matched.mov')}))
        self.assertIsNone(adaptive.baseline_for(d,self.meta,rows))
        put(d,'warp.json',{})
        self.assertEqual(prior,adaptive.baseline_for(d,self.meta,rows))
        self.assertIsNone(adaptive.baseline_for(d,self.meta,[dict(ai_frame=1)]))
        (prior/'matched.mov').write_bytes(b'changed')
        self.assertIsNone(adaptive.baseline_for(d,self.meta,rows))
