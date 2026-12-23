import subprocess, unittest,tempfile
from pathlib import Path
import studio,takes

class TakeTests(unittest.TestCase):
    def test_timing_and_shape(self):
        v=dict(width=640,height=360,frames=86,rate='24',start=0,cfr=True,rotated=False,sar='1:1',transfer='bt709')
        for issue in [dict(rate='24000/1001'),dict(width=680),dict(frames=84),dict(start=.1),dict(cfr=False)]:
            with self.assertRaises(ValueError):
                takes.validate({'plate':v,'a':dict(v,**issue)})

    def test_comp(self):
        with tempfile.TemporaryDirectory() as t:
            d=Path(t)
            paths={}
            for k,src in [('plate','color=red'),('a','color=blue'),('matte','color=black')]:
                p=d/(k+'-src.mp4')
                paths[k]=p
                vf='drawbox=x=60:y=20:w=140:h=130:c=white:t=fill' if k=='matte' else 'null'
                subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i',src+':size=320x180:r=24','-frames:v','5','-vf',vf,str(p)],check=True)
            result=takes.run(d,paths,studio.event)
            self.assertEqual(result['frames'],[0,4])
            self.assertEqual(result['lock']['changed'],0)
            self.assertGreater(result['lock']['checked_per_look'],0)
            def act(*args):return takes.command(d,args,studio.event)
            act('brief')
            with self.assertRaises(ValueError):act('choose','a','Inspect the edge at frame zero')
            act('compare');act('sources')
            decision=act('choose','a','Test only. Inspect the edge at frame zero.')
            self.assertEqual(decision['decision'],'needs_review')
            self.assertFalse(decision['clearance'])
            self.assertEqual(act('brief'),decision)
