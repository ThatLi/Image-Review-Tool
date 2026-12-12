import hashlib
import tempfile
import unittest
from pathlib import Path
from scanner import export_kept

class ExportTests(unittest.TestCase):
    def test_export_kept_preserves_originals_and_existing_files(self):
        with tempfile.TemporaryDirectory() as td:
            source=Path(td)/'source'; source.mkdir()
            photos=[]; reviews={}
            for name, decision in [('a/photo.jpg','Keep'),('b/photo.jpg','Keep'),('reject.jpg','Reject'),('stale.jpg','Keep')]:
                path=source/name; path.parent.mkdir(parents=True,exist_ok=True); path.write_bytes(name.encode())
                sha=hashlib.sha256(path.read_bytes()).hexdigest()
                photos.append(dict(id=name,path=str(path),sha256=sha))
                reviews[name]=dict(decision=decision,sha256='old' if name=='stale.jpg' else sha)
            manifest=dict(source=str(source),photos=photos)
            before={p['path']:Path(p['path']).read_bytes() for p in photos}
            target=Path(td)/'export'
            result=export_kept(manifest,reviews,target)
            self.assertEqual(len(result['copied']),2)
            self.assertEqual((target/'a/photo.jpg').read_bytes(),b'a/photo.jpg')
            self.assertEqual((target/'b/photo.jpg').read_bytes(),b'b/photo.jpg')
            self.assertFalse((target/'reject.jpg').exists())
            self.assertFalse((target/'stale.jpg').exists())
            (target/'a/photo.jpg').write_bytes(b'keep existing')
            result=export_kept(manifest,reviews,target)
            self.assertEqual(len(result['skipped']),2)
            self.assertEqual((target/'a/photo.jpg').read_bytes(),b'keep existing')
            self.assertEqual(before,{p:Path(p).read_bytes() for p in before})
            with self.assertRaises(ValueError): export_kept(manifest,reviews,source/'export')
            Path(photos[0]['path']).write_bytes(b'changed after scan')
            result=export_kept(manifest,reviews,Path(td)/'another')
            self.assertEqual(len(result['errors']),1)
            self.assertFalse((Path(td)/'another/a/photo.jpg').exists())
