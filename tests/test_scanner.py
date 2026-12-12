import tempfile
import unittest
from pathlib import Path
from scanner import scan_folder, group_photos, validate_ai

class ScannerTests(unittest.TestCase):
    def test_groups(self):
        rows=[dict(id=str(i),sha256=str(i),dhash=h,contrast=c) for i,h,c in [(0,0,30),(1,1,30),(2,255,30),(3,0,0)]]
        groups=group_photos(rows,1)
        self.assertEqual(groups[0],groups[1])
        self.assertNotEqual(groups[0],groups[2])
        self.assertNotEqual(groups[0],groups[3])
    def test_ai_validation(self):
        self.assertEqual(validate_ai({'eyes':'closed','blur':'yes','reason':'Blink'})['eyes'],'closed')
        with self.assertRaises(ValueError): validate_ai({'eyes':'maybe','blur':'yes','reason':'x'})
    def test_scan(self):
        from PIL import Image, ImageFilter
        import numpy as np
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)/'input'; root.mkdir()
            image=Image.fromarray(np.random.default_rng(4).integers(0,256,(128,128,3),dtype=np.uint8))
            image.save(root/'sharp.png'); image.filter(ImageFilter.GaussianBlur(5)).save(root/'blur.png')
            (root/'copy.png').write_bytes((root/'sharp.png').read_bytes())
            (root/'broken.jpg').write_bytes(b'broken')
            before={p.name:p.read_bytes() for p in root.iterdir()}
            result=scan_folder(root,Path(td)/'results')
            self.assertEqual(len(result['photos']),3)
            self.assertEqual(len(result['errors']),1)
            names={p['name']:p for p in result['photos']}
            self.assertGreater(names['sharp.png']['sharpness'],names['blur.png']['sharpness'])
            self.assertEqual(names['sharp.png']['group'],names['copy.png']['group'])
            self.assertEqual(before,{p.name:p.read_bytes() for p in root.iterdir()})
            from scanner import save_json
            result['photos'][0]['ai']={'eyes':'closed','blur':'no','reason':'test','model':'fake'}
            save_json(Path(td)/'results/manifest.json',result)
            again=scan_folder(root,Path(td)/'results')
            self.assertEqual(again['photos'][0]['ai']['eyes'],'closed')
            with self.assertRaises(ValueError): scan_folder(root,root/'results')

if __name__=='__main__': unittest.main()
