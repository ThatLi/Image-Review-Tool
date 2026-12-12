import tempfile
import unittest
from pathlib import Path
from PIL import Image
import numpy as np
from scanner import scan_folder, export_kept

class HeicTests(unittest.TestCase):
    def test_heic_scan_preview_group_and_export(self):
        with tempfile.TemporaryDirectory() as td:
            source=Path(td)/'photos'; source.mkdir()
            image=Image.fromarray(np.random.default_rng(7).integers(0,256,(64,96,3),dtype=np.uint8))
            image.save(source/'photo.HEIC',format='HEIF')
            original=(source/'photo.HEIC').read_bytes()
            (source/'copy.heif').write_bytes(original)
            (source/'broken.heic').write_bytes(b'not an image')
            result=scan_folder(source,Path(td)/'results')
            self.assertEqual(len(result['photos']),2)
            self.assertEqual(len(result['errors']),1)
            self.assertEqual(result['photos'][0]['group'],result['photos'][1]['group'])
            reviews={}
            for photo in result['photos']:
                self.assertEqual((photo['width'],photo['height']),(96,64))
                with Image.open(photo['thumbnail']) as preview:
                    self.assertEqual(preview.format,'JPEG')
                reviews[photo['id']]=dict(decision='Keep',sha256=photo['sha256'])
            exported=export_kept(result,reviews,Path(td)/'selected')
            self.assertEqual(len(exported['copied']),2)
            self.assertEqual((Path(td)/'selected/photo.HEIC').read_bytes(),original)
            self.assertEqual((source/'photo.HEIC').read_bytes(),original)
