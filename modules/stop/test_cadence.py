import unittest,csv
from cadence import sample,act,schedule,ranges,load

class TestCadence(unittest.TestCase):
    def test_exposure(self):
        self.assertEqual(schedule(7,'twos',set(),set()),[0,0,2,2,4,4,6])
        self.assertEqual(schedule(7,'threes',set(),set()),[0,0,0,3,3,3,6])
        self.assertEqual(schedule(7,'mixed',set(),set()),[0,0,2,2,2,5,5])
        self.assertEqual(schedule(7,'threes',{2},ranges('4-5',7)),[0,0,2,2,4,5,6])
        self.assertRaises(ValueError,ranges,'3-7',7)
    def test_shot(self):
        d=sample()
        self.assertRaises(ValueError,act,d.name,['render','twos','-'])
        self.assertEqual(act(d.name,['inspect'])['info']['frames'],72)
        for mode,count in [('twos',36),('threes',24),('mixed',33)]:
            protect='20-25' if mode=='mixed' else '-'
            z=act(d.name,['render',mode,protect])
            self.assertEqual(z['output']['tc'],'01:00:00:00')
            self.assertEqual((z['groups'],z['checked']),(count,72))
            with open(d/z['version']/'exposure.csv') as f:
                rows=list(csv.DictReader(f))
            self.assertEqual(len(rows),72)
            if mode=='mixed':self.assertTrue(all(int(rows[i]['source_frame'])==i for i in range(20,26)))
        self.assertFalse(act(d.name,['review','Engineering test only'])['clearance'])
        self.assertRaises(ValueError,act,d.name,['review','duplicate'])

if __name__=='__main__':unittest.main()
