from pathlib import Path
import io,tempfile,unittest
import deskmedia as dm
import remix

class Intake(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root=Path(t.name)

    def test_individual_copies(self):
        files=[dm.local_copy(self.root,io.BytesIO(b'clip'),'shot%201.mov',4) for _ in range(2)]
        self.assertNotEqual(*files)
        self.assertEqual(files[0].name,'shot 1.mov')
        self.assertEqual(files[0].read_bytes(),b'clip')

    def test_names(self):
        for name in ('../bad.mp4','%2Ftmp%2Fa.mov','a.sh','a%00.mov'):
            with self.assertRaises(ValueError):dm.local_copy(self.root,io.BytesIO(b'a'),name,1)

    def test_broken(self):
        with self.assertRaises(ValueError):dm.local_copy(self.root,io.BytesIO(b'a'),'short.mov',2)
        self.assertFalse(list(self.root.rglob('*.mov')))

    def test_history(self):
        d=self.root/'runs'/'cf-aaaaaaaaaa'
        d.mkdir(parents=True)
        remix.put(d,'progress.json',dict(phase='Ready'))
        self.assertEqual(dm.history(self.root),[])
        remix.put(d,'results.json',dict(frames=100,sources=[dict(name='sample.mov')],warp=dict(applied=99)))
        self.assertEqual(dm.history(self.root)[0]['kind'],'Local Warp')
