import unittest, tempfile, subprocess, json, shutil
from pathlib import Path
import studio,light,takes
from remix import put

class Loop(unittest.TestCase):
    def setUp(self):
        sandbox=tempfile.TemporaryDirectory()
        self.addCleanup(sandbox.cleanup)
        t=Path(sandbox.name)
        self.d=t/'test'
        self.d.mkdir()
        self.inputs=t/'media'
        self.inputs.mkdir()
        paths={}
        for k,col in [('plate','0x080808'),('a','blue'),('matte','black')]:
            paths[k]=self.inputs/(k+'-src.mp4')
            subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color='+col+':size=320x180:r=24','-frames:v','5','-vf','drawbox=x=60:y=20:w=140:h=130:c=white:t=fill' if k=='matte' else 'null',str(paths[k])],check=True)
        d=self.d
        takes.run(d,paths,studio.event)
        put(d,'choice.json',dict(look='a'))
        light.cache_sources(d,self.inputs,studio.event)
        self.inputs.rename(t/'unmounted')
        light.render(d,d/'lighting-inputs',studio.event)
        light.command(d,['inspect','1'],studio.event)
        light.command(d,['choose','night','Review the highest shadow difference.'],studio.event)
    def act(self,*args):
        return light.relight(self.d,args,studio.event)
    def test_auto(self):
        self.assertTrue(self.act('brief')['local_inputs'])
        result=self.act('protect')
        self.assertTrue(result['rendered_now'])
        self.assertFalse(self.act('protect')['rendered_now'])
        for f in [result['report']['review_frame'],result['report']['peak_dark_increase']['frame']]:
            self.act('inspect',str(f))
        self.assertFalse(self.act('choose','hold','Human check of motion and edge required.')['clearance'])
        self.assertEqual(self.act('brief')['choice'],'hold')
    def test_changed(self):
        p=self.d/'lighting-inputs'/'a-src.mp4'
        p.chmod(0o600)
        p.write_bytes(b'corrupt')
        with self.assertRaisesRegex(ValueError,'Source mismatch'):self.act('protect')
        with self.assertRaisesRegex(ValueError,'Render failed'):self.act('brief')
        self.assertFalse((self.d/'relight'/'decision.json').exists())
    def test_skip(self):
        reason='No new measured issue justifies a trial.'
        self.assertEqual(self.act('skip',reason)['choice'],'skip')
        self.assertEqual(self.act('protect')['choice'],'skip')
        self.assertFalse((self.d/'relight').exists())
