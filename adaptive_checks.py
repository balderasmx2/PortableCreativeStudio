import unittest
import numpy as np
import adaptive as a


class AdaptiveTests(unittest.TestCase):
    def test_actor_priority(self):
        sites=[['context',i,70,-1,0] for i in range(8)]+[['eyes',i,65,1,0] for i in range(6)]
        self.assertGreater(a.solve(sites,640,360,False)[0],.5)
        self.assertIsNone(a.solve([],640,360,True))

    def test_contact_is_local(self):
        hand=[[.25,.3]]*21
        points=list(a.sites(dict(hands=[hand],faces=[],body={}),960,540))
        self.assertEqual(sum(x[0]=='fingers' for x in points),5)
        self.assertEqual(sum(x[0]=='contact' for x in points),5)

    def test_refine(self):
        rows=[dict(affine=[[1.,0.,2.],[0.,1.,0.]],flags='') for _ in range(10)]
        shot=dict(start=0,end=10,method='constant',zoom=1.03)
        def run(delta):
            samples=[[['face',10*i,60,delta,0] for i in range(12)] for j in rows]
            return a.refine([dict(w=640,h=360)]*2,rows,[shot],samples)
        run(-2)
        self.assertEqual(shot['action'],'rollback')
        self.assertAlmostEqual(rows[0]['dx'],0)
        run(.8)
        self.assertTrue(shot['action'].startswith('retry'))
        self.assertAlmostEqual(rows[0]['dx'],.8,places=2)

    def test_manual(self):
        rows=[dict(affine=[[1.,0.,0.],[0.,1.,0.]],flags='') for _ in range(8)]
        shot=dict(start=0,end=8,method='identity',zoom=1.)
        a.refine([dict(w=640,h=360)]*2,rows,[shot],[[] for _ in rows])
        self.assertTrue(shot['manual'])
        self.assertTrue(all('MANUAL' in r['flags'] for r in rows))

    def test_paired(self):
        p=np.random.default_rng(17).integers(0,255,(540,960),dtype='uint8')
        coords=[[100,90],[220,70],[390,70],[420,420]]
        z=a.paired([p,np.roll(p,3,axis=1),p],dict(ref=coords),[])
        self.assertEqual(z['native'][0],4)
        self.assertLess(z['native'][2],.02)
        self.assertAlmostEqual(z['native'][1],3,places=1)
