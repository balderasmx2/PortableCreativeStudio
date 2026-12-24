import json
from pathlib import Path
import tempfile
import unittest
import storyboard as b


class Board(unittest.TestCase):
    def setUp(self):
        self.p=json.loads(Path(__file__).with_name('default.json').read_text())

    def test_clock(self):
        rows=b.build(self.p,b.EXAMPLE)['rows']
        self.assertEqual([s['frame'] for row in rows for s in row['path']],list(range(144)))
        self.assertEqual(b.point(self.p['objects'][0],143),[-.28,3,15])
        self.assertEqual(len({r['angle'] for r in rows}),8)

    def test_moving(self):
        actor=self.p['objects'][0]
        actor['b']=self.p.pop('motion')['held']['Actor']
        rows=b.build(self.p,['master:48','medium:48:slide','close:48:push'])['rows']
        for r in rows:
            self.assertAlmostEqual(r['path'][0]['aim'][0],b.point(actor,r['start'])[0])
        self.assertAlmostEqual(rows[-1]['path'][-1]['aim'][0],.55)

    def test_reject(self):
        for bad in ['master:48 master:48 master:47','bad:48 close:48 insert:48','wide:138 hero:5 hero:1']:
            with self.assertRaises(ValueError):b.build(self.p,bad.split())

    def test_record(self):
        with tempfile.TemporaryDirectory() as t:
            events=[]
            def call(*args):
                return b.command(Path(t),self.p,list(args),lambda d,a,r:events.append(a))
            call('brief')
            call('plan',*b.EXAMPLE)
            with self.assertRaises(ValueError):call('plan',*b.EXAMPLE)
            self.assertFalse(call('review','Check F42')['clearance'])
            with self.assertRaises(ValueError):call('review','Replace')
            self.assertEqual(events,['board-brief','board-plan','board-review'])
