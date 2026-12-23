import unittest, tempfile
from pathlib import Path
import remix, studio, worlds
from PIL import ImageChops, ImageStat

class PassageTest(unittest.TestCase):
    def setUp(self):
        self.plan = remix.load(studio.root, 'traveler.json')

    def test_core(self):
        for frame in [0,72,143]:
            layers,alpha=worlds.frame(self.plan,frame)
            mask=alpha.point(lambda v:255 if v==255 else 0)
            self.assertGreater(mask.histogram()[255],1000)
            for image in layers[1:]:
                diff=ImageChops.difference(layers[0],image)
                self.assertIsNotNone(diff.getbbox())
                self.assertEqual(ImageStat.Stat(diff,mask).extrema,[(0,0)]*3)

    def test_invalid_plan(self):
        self.plan['camera']['lens']=100
        with self.assertRaises(ValueError):
            worlds.frame(self.plan,0)

    def test_decision(self):
        with tempfile.TemporaryDirectory() as folder:
            d=Path(folder)
            remix.put(d,'evidence.json',dict(clearance=False))
            def act(*args):
                return remix.command(d,self.plan,list(args),studio.event)
            act('brief')
            with self.assertRaises(ValueError):
                act('choose','ember','This must require measurements first.')
            act('compare')
            act('camera')
            answer=act('choose','ember','Fixture recommendation for human review.')
            self.assertFalse(answer['clearance'])
            self.assertEqual(answer,act('choose','tide','Different fixture choice.'))
