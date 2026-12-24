import tempfile,unittest
from pathlib import Path
import performance,remix

class Handoff(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d=Path(tmp.name)/'cf-0000000000'
        self.d.mkdir()
        for name,data in {'progress':dict(phase='Ready'),'results':dict(adaptive=dict(regions={},reference='cf-1111111111')),'paired':[{},dict(lips=[1,.1,.8])],'checked':[{},dict(paired=[4,.4,.2],frame=1)],'inspected':[0,1]}.items():
            remix.put(self.d,name+'.json',data)
    def cmd(self,*args):
        return performance.command(self.d,list(args),lambda *a:None)
    def test_resume(self):
        z=self.cmd('resume')['inspected']
        self.assertEqual('unverified',z[0]['native']['outcome'])
        self.assertEqual('better',z[1]['native']['outcome'])
        self.assertEqual('worse',z[1]['regional_alerts']['lips']['outcome'])
        self.assertFalse((self.d/'decision.json').exists())
    def test_choice(self):
        for args in [('review','approve','x'),('choose','hold','REPLACE WITH REASON AND FRAME IDS'),('choose','aligned','')]:
            with self.assertRaises(ValueError):self.cmd(*args)
        z=self.cmd('review','hold','Inspect','F1')
        self.assertEqual(z['reason'],'Inspect F1')
        self.assertFalse(z['clearance'])
        with self.assertRaises(ValueError):self.cmd('choose','aligned','F1')
