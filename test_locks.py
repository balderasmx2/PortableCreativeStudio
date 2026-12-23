import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import stageplan, studio, cine, worlds

class MotionModeTests(unittest.TestCase):
    def setUp(self):
        self.p=json.loads((studio.root/'default.json').read_text())
        self.actor=self.p['objects'][0]

    def test_static_by_default(self):
        plan=stageplan.validate(self.p)
        self.assertEqual(stageplan.mode(plan),'lock')
        self.assertEqual(self.actor['a'],self.actor['b'])
        plan['camera'].update(travel=0,dolly=0)
        self.assertEqual(worlds.frame(plan,0)[1].tobytes(),worlds.frame(plan,143)[1].tobytes())
        self.assertEqual(stageplan.coverage(plan)['locked_objects'],['Actor'])

    def test_inconsistent_lock(self):
        self.actor['b'][0]=2
        with self.assertRaises(ValueError):stageplan.validate(self.p)

    def test_tracking(self):
        self.actor['b']=self.p['motion']['held'].pop('Actor')
        self.p['motion']['mode']='tracking'
        stageplan.validate(self.p)
        for f in [0,72,143]:
            worlds.frame(self.p,f)
        self.assertIn('Track the actor',cine.prompt(self.p,self.p['camera']))
        dynamic=cine.measure(self.p,self.p['camera'])
        self.p.pop('motion')
        self.assertEqual(stageplan.mode(self.p),'performance')
        self.assertNotEqual(dynamic,cine.measure(self.p,self.p['camera']))

    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp,patch.object(studio,'root',Path(tmp)):
            folder=Path(tmp)/'runs'/studio.save(self.p)['id']
            self.assertEqual(studio.read_plan(folder),self.p)
            export=stageplan.validate(json.loads((folder/'blocking.json').read_text()))
            self.assertNotIn('motion',export)
            self.assertEqual(export['objects'][0]['a'],export['objects'][0]['b'])
