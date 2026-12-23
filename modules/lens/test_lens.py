import unittest
from lens import *
from types import SimpleNamespace
class Lab(unittest.TestCase):
 def test_kernel(self):
    k=octagon(4)
    self.assertAlmostEqual(float(k.sum()),1,places=5)
    self.assertEqual(k[0,0],0)
 def test_matte(self):
    s=np.zeros((64,96,3),dtype='uint8');s[:,48:]=255
    y,x=np.indices(s.shape[:2],dtype='f')
    p=dict(edges=0,blur=30,shake=0,distortion=0,red=0,grain=0,opacity=0)
    args=SimpleNamespace(aperture=4.5,grain=0,vignette=0,shake=0,shutter=0)
    run=lambda mask:process(s,None,x,y,mask,x,p,0,24,args)
    self.assertTrue(np.array_equal(run(x*0),s))
    self.assertGreater(run(x*0+1)[32,47,0],0)
 def test_repeatable_recipe(self):
    self.assertEqual(settings(),settings())
    self.assertEqual(len(settings()),2)
    self.assertTrue(all(r['red']==LOCKS['red'] for r in settings()))
 def test_percentages(self):
    from agent import labeled
    self.assertEqual(labeled({'pct_250_plus':.0293})['pct_250_plus'],'0.0293%')
    self.assertEqual(labeled({'pct_5_or_less':0})['pct_5_or_less'],'0.0000%')

class Locks(unittest.TestCase):
 def test_locks(self):
    for key in [*LOCKS,'preset','silent','focus']:
        with self.assertRaises(ValueError):validate({key:0})
    for v in [True,float('nan'),-1,23]:
        with self.assertRaises(ValueError):validate({'aperture':v})
    self.assertEqual(validate({'aperture':22})['aperture'],22)
 def test_legacy_lock(self):
    with self.assertRaises(ValueError):main(SimpleNamespace(shutter=0))

class Grain(unittest.TestCase):
 def test_clean_measurement_independent_of_grain(self):
    s=np.full((64,96,3),128,dtype='uint8')
    y,x=np.indices(s.shape[:2],dtype='f')
    noise=np.random.default_rng(4).standard_normal(s.shape[:2],dtype=np.float32)
    p=dict(edges=.1,blur=2,shake=0,distortion=.224806,red=.228806,grain=.17,opacity=.577)
    a=SimpleNamespace(aperture=4.5,grain=0,vignette=0,shake=0,shutter=125)
    readings=[]
    first=process(s,None,x,y,x*0,noise,p,0,24,a,readings)
    a.grain=2.35
    second=process(s,None,x,y,x*0,noise,p,0,24,a,readings)
    self.assertEqual(readings[0],readings[1])
    self.assertGreater(metrics(second)[-1],metrics(first)[-1])
