"""Run with .venv/bin/python -B -m unittest transfer_checks."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import numpy as np
import cv2

import performance, transfer, remix


class TransferTests(unittest.TestCase):
    def test_displaced_subject(self):
        img=np.random.default_rng(42).integers(0,256,(360,640),dtype='uint8')
        mask=np.zeros_like(img)
        mask[55:215,90:460]=255
        # White noise saturates the edge proxy. The peak is too close to baseline.
        noisy=transfer.track(img,np.roll(img,8,axis=1),mask)
        self.assertEqual(transfer.stable_shift([noisy]*10),(0,0))
        img=cv2.GaussianBlur(img,(9,9),2)
        shifted=np.roll(img,8,axis=1)
        match=transfer.track(img,shifted,mask)
        self.assertEqual(transfer.stable_shift([match]*10),(-8,0))
        repaired=transfer.aligned(shifted,dict(dx=-8,dy=0))
        np.testing.assert_array_equal(repaired[mask>0],img[mask>0])

    def test_weak_stays_put(self):
        self.assertEqual(transfer.stable_shift([[4,1,.2,.9]]*6+[[0,0,0,0]]*4),(0,0))
        self.assertEqual(transfer.stable_shift([[4,1,.91,.92]]*10),(0,0))

    def test_repeats(self):
        steps=[[3,0,0,1,1,False] for _ in range(26)]
        for i in (6,12,18,24):steps[i][0]=0
        steps[25][5]=True
        self.assertEqual([r['frame'] for r in transfer.engine.plan(steps,960,540) if r['repair']],[6,12,18])

    def test_agent_decision(self):
        with TemporaryDirectory() as tmp:
            d=Path(tmp)/'pt-0000000001'
            d.mkdir()
            remix.put(d,'progress.json',dict(phase='Ready'))
            remix.put(d,'results.json',dict(frames=1))
            remix.put(d,'screen.json',dict(rows=[dict(frame=0)]))
            log=[]
            def call(*args):return performance.command(d,list(args),lambda _,a,z:log.append(a))
            call('brief')
            with self.assertRaises(ValueError):call('choose','locked','No inspection')
            with self.assertRaises(ValueError):call('inspect','-1')
            call('inspect','0')
            self.assertFalse(call('choose','hold','Check F0')['clearance'])
            with self.assertRaises(ValueError):call('choose','locked','Overwrite')
            self.assertEqual(log,['transfer-brief','transfer-inspect','transfer-choose'])

    def test_complete_sample(self):
        with TemporaryDirectory() as tmp:
            d=Path(tmp)
            paths=performance.sample(Path(__file__).resolve().parent,d)
            transfer.run(d,paths)
            report=remix.load(d,'results.json')
            self.assertEqual((report['verified'],report['changed']),(48,0))
            self.assertGreater(report['opaque'],0)
            self.assertFalse(report['clearance'])
