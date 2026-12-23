import json,tempfile,unittest
from pathlib import Path
import cine,studio

class CameraTests(unittest.TestCase):
    def setUp(self):
        self.p=json.loads((studio.root/'default.json').read_text())
        self.p['objects'][0]['b']=self.p.pop('motion')['held']['Actor']
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d=Path(tmp.name)

    def call(self,*args):
        return cine.command(self.d,self.p,args,studio.event)

    def test_projection(self):
        cam=self.p['camera']
        self.assertEqual(cine.measure(self.p,cam)['cropped_frames'],0)
        tight=cine.measure(self.p,dict(cam,lens=35,height=1.94))
        self.assertLess(tight['min_margin_pct']['head']['value'],0)
        self.assertEqual(cine.measure(self.p,dict(cam,lens=30,height=1.94))['cropped_frames'],0)
        actor=self.call('brief')['plan']['objects'][0]
        self.assertEqual(actor['b']['depth_m'],3.6)
        self.assertEqual(actor['b']['yaw_degrees'],-35)

    def test_occlusion(self):
        self.p['objects'][3].update(a=[0,2.7,0],b=[0,2.7,0])
        self.assertIn('Crate',cine.measure(self.p,self.p['camera'])['possible_occlusion'])

    def test_limits(self):
        for invalid in ('nan','200','0'):
            with self.assertRaises(ValueError):
                self.call('propose',invalid,*'1 1 0 0 24 1 1 0 0 25 1 1 0 0'.split())
        with self.assertRaises(ValueError):self.call('choose','A','Premature choice should fail.')
        self.assertFalse(cine.state(self.d))

    def test_session(self):
        old=json.dumps(self.p)
        args='24 1.3 .9 0 .3 26 1.4 .9 .1 0 35 1.94 .9 .25 .3'.split()
        data=self.call('propose',*args)
        self.assertEqual(data,self.call('propose',*args))
        self.assertIn('yaw -35',data['options']['B']['prompt'])
        choice=self.call('choose','B','Fixture only. Check the headroom on F143.')
        self.assertFalse(choice['clearance'])
        self.assertEqual(choice,self.call('choose','A','Must not replace the first decision.'))
        self.assertEqual(old,json.dumps(self.p))
