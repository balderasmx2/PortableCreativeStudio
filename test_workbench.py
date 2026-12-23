from pathlib import Path
import tempfile,unittest,hashlib,json
from workbench import checked,catalog,start
class Routing(unittest.TestCase):
    def test_inventory(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t).resolve()
            folder=root/'runs'/'tk-1234567890'/'relight'
            folder.mkdir(parents=True)
            out=folder/'protected.mp4'
            out.write_bytes(b'clip')
            (folder/'report.json').write_text(json.dumps(dict(case=folder.parent.name,output=hashlib.sha256(b'clip').hexdigest())))
            self.assertFalse(catalog(root))
            (folder/'state.json').write_text('{"phase":"Ready"}')
            key=next(iter(catalog(root)))
            self.assertEqual(checked(key,root),out)
            out.write_bytes(b'changed')
            with self.assertRaises(ValueError):checked(key,root)
            out.unlink()
            out.symlink_to(folder/'state.json')
            self.assertFalse(catalog(root))
    def test_bad_route(self):
        with self.assertRaises(ValueError):start('../lens','demo')
        with self.assertRaises(ValueError):checked('/etc/passwd')
