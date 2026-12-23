import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import cine,studio,stageplan,worlds

class Designer(unittest.TestCase):
    def setUp(self):
        self.p=json.loads((studio.root/'default.json').read_text())
        self.p['direction']='Arc right and keep the full body centered.'
        self.rows=['22,1.3,.9,0,.1,8,1,1','24,1.4,.9,0,.18,12,.8,1','35,1.3,.9,0,.3,20,1,1']
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d=Path(tmp.name)
    def run_case(self,*args):
        return cine.command(self.d,self.p,args,studio.event)
    def test_proposals(self):
        brief=self.run_case('brief')
        self.assertEqual(self.p['direction'],brief['director_note'])
        result=self.run_case('design',*self.rows)
        a=result['options']['A']
        self.assertEqual(a['metrics']['max_actor_offset_pct'],0)
        self.assertGreater(a['metrics']['path_x_forward_m']['143'][0],0)
        self.assertGreater(result['options']['C']['metrics']['cropped_frames'],0)
        self.assertIn('arc',a['prompt'].lower())
        self.assertIn('fixed',a['prompt'])
        self.assertEqual(self.p['objects'][0]['a'],self.p['objects'][0]['b'])
        self.assertEqual(self.run_case('choose','A','Fixture only. Review the feet at frame F143.')['decision'],'needs_review')
    def test_path(self):
        c=cine.design(self.rows)[0]
        c['dolly']=0
        import math
        for i in range(144):
            x,z=stageplan.camera_position(self.p,c,i/143)
            self.assertAlmostEqual(math.hypot(x+.28,z-3),math.hypot(.28,3))
        self.assertLess(stageplan.camera_position(self.p,c,.2)[0],stageplan.camera_position(self.p,dict(c,ease=0),.2)[0])
        for frame in [0,72,143]:worlds.frame(dict(self.p,camera=c),frame)
    def test_invalid(self):
        for bad in ['99,1,1,0,0,36,0,0','24,1,1,0,0,0,1,.5','24,1,1,0,0,0,nan,0','0,1']:
            with self.assertRaises(ValueError):self.run_case('design',bad,*self.rows[1:])
        self.assertFalse(cine.state(self.d))
        with self.assertRaises(ValueError):stageplan.validate(dict(self.p,direction='A'*601))
    def test_roundtrip(self):
        self.p['camera']=cine.design(self.rows)[1]
        with patch.object(studio,'root',self.d):
            folder=self.d/'runs'/studio.save(self.p)['id']
            self.assertEqual(studio.read_plan(folder),self.p)
            legacy=stageplan.validate(json.loads((folder/'blocking.json').read_text()))
            self.assertEqual(set(legacy['camera']),set(cine.FIELDS))
            self.assertNotIn('direction',legacy)

    def test_direction_mismatch(self):
        self.p['direction']='Slow dolly in with a left-to-right arc. Keep the actor centered, full-body framing and ease into the final position.'
        cases=['35,1.35,.9,.1,.35,0,1,1','50,1.25,.95,.15,.2,5,1,0','24,1.45,.85,.05,.45,-5,1,1']
        data=self.run_case('design',*cases)
        self.assertEqual(data,self.run_case('design',*cases))
        options=data['options']
        self.assertTrue(all(options[k]['conflicts'] for k in 'ABC'))
        self.assertEqual(options['C+']['conflicts'],[])
        self.assertEqual(options['C+']['camera'],dict(options['C']['camera'],arc=5))
        self.assertEqual(options['C+']['metrics']['cropped_frames'],0)
        self.assertGreater(options['C+']['metrics']['path_x_forward_m']['143'][0],0)
        self.assertEqual(self.run_case('choose','C','Wrong arc. Check F143 again.')['choice'],'hold')

    def test_left_arc_and_correction(self):
        self.p['direction']='A right-to-left arc.'
        data=self.run_case('design',*self.rows)
        self.assertEqual(data['checks']['arc_sign'],-1)
        self.assertEqual(self.run_case('choose','A+','Inspect F143 after reversing the arc.')['choice'],'A+')

    def test_counter_travel(self):
        self.rows[0]='22,1.3,.9,-1,.1,8,1,1'
        self.assertTrue(self.run_case('design',*self.rows)['options']['A']['conflicts'])
        self.assertFalse(cine.constraints({'direction':'Do not arc right.'}))
