import unittest,tempfile,subprocess
from pathlib import Path
from PIL import Image
import light,studio,takes
from remix import put

class Night(unittest.TestCase):
    def test_outside(self):
        original=Image.new('RGB',(64,36),'white')
        bg=Image.new('RGB',original.size,'blue')
        alpha=Image.new('L',original.size,0)
        alpha.paste(255,(10,10,20,20))
        base,out=light.shade(original,bg,alpha)
        self.assertLess(light.verify(base,out,alpha)['night'],255)
        out.putpixel((0,0),(1,1,1))
        with self.assertRaises(ValueError):light.verify(base,out,alpha)

    def test_render(self):
        with tempfile.TemporaryDirectory() as t:
            d=Path(t)
            paths={}
            for k,col in [('plate','white'),('a','blue'),('matte','black')]:
                paths[k]=d/(k+'-src.mp4')
                subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color='+col+':size=320x180:r=24','-frames:v','5','-vf','drawbox=x=60:y=20:w=140:h=130:c=white:t=fill' if k=='matte' else 'null',str(paths[k])],check=True)
            takes.run(d,paths,studio.event)
            put(d,'choice.json',dict(look='a'))
            light.render(d,d,studio.event)
            def run(*args):return light.command(d,args,studio.event)
            self.assertEqual(run('brief')['report']['background_changed'],0)
            with self.assertRaises(ValueError):run('choose','night','Inspect shadows on the test image')
            self.assertEqual(len(run('inspect','2')),5)
            self.assertFalse(run('choose','night','Inspect shadows on the test image')['clearance'])
            self.assertEqual(run('brief')['choice'],'night')
            def second(*args):return light.relight(d,args,studio.event)
            self.assertFalse(second('brief')['prepared'])
            self.assertTrue(second('protect')['requested'])
            with self.assertRaises(ValueError):second('inspect','0')
            light.render(d,d,studio.event,protect=True)
            brief=second('brief')
            self.assertTrue(brief['prepared'])
            report=brief['report']
            self.assertEqual(report['background_changed'],0)
            with self.assertRaises(ValueError):second('choose','protected','Review the edge at F0 closely.')
            for f in [report['peak_dark_increase']['frame'],report['review_frame']]:
                self.assertEqual(second('inspect',str(f))['frame'],f)
            self.assertFalse(second('choose','protected','Review the edge at F0 closely.')['clearance'])
            self.assertEqual(second('brief')['choice'],'protected')
            self.assertEqual(run('brief')['choice'],'night')

    def test_shadows(self):
        plate=Image.new('RGB',(256,1))
        plate.putdata([(i,i,i) for i in range(256)])
        world=Image.new('RGB',plate.size,'black')
        alpha=Image.new('L',plate.size,255)
        base,night,protected=light.shade(plate,world,alpha,True)
        self.assertEqual(protected.crop((0,0,11,1)).tobytes(),base.crop((0,0,11,1)).tobytes())
        self.assertEqual(protected.crop((64,0,256,1)).tobytes(),night.crop((64,0,256,1)).tobytes())
        a=light.verify(base,night,alpha)
        b=light.verify(base,protected,alpha)
        self.assertLess(b['night_dark'],a['night_dark'])
