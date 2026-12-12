import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from PIL import Image
from scanner import assess, scan_folder
from streamlit.testing.v1 import AppTest

class IntegrationTests(unittest.TestCase):
    def test_ai_contract(self):
        with tempfile.TemporaryDirectory() as td:
            thumb=Path(td)/'preview.jpg'; Image.new('RGB',(40,40)).save(thumb)
            response=Mock(status_code=200)
            response.json.return_value={'choices':[{'message':{'content':json.dumps({'eyes':'closed','blur':'no','reason':'Blink'})}}]}
            with patch('scanner.requests.post',return_value=response) as post:
                result=assess({'thumbnail':str(thumb)},'test-secret','vision-model')
                self.assertEqual(result['eyes'],'closed')
                payload=post.call_args.kwargs['json']
                self.assertTrue(payload['messages'][0]['content'][1]['image_url']['url'].startswith('data:image/jpeg;base64,'))
    def test_gallery_and_decision_persistence(self):
        app=Path(__file__).resolve().parents[1]/'app.py'
        with tempfile.TemporaryDirectory() as td:
            source=Path(td)/'photos'; source.mkdir()
            Image.new('RGB',(40,40),'blue').save(source/'photo.png')
            scan_folder(source,Path(td)/'results')
            old=Path.cwd()
            try:
                os.chdir(td)
                at=AppTest.from_file(str(app)).run(timeout=30)
                self.assertEqual(len(at.exception),0)
                self.assertEqual(len(at.radio),1)
                at.radio[0].set_value('Keep').run()
                self.assertEqual(len(at.exception),0)
                saved=json.loads((Path(td)/'results/reviews.json').read_text())
                self.assertEqual(next(iter(saved.values()))['decision'],'Keep')
                destination=Path(td)/'selected'
                at.text_input(key='export_destination').set_value(str(destination)).run()
                next(button for button in at.button if button.label=='Export Keep photos').click().run()
                self.assertEqual(len(at.exception),0)
                self.assertEqual((destination/'photo.png').read_bytes(),(source/'photo.png').read_bytes())

            finally: os.chdir(old)

if __name__=='__main__': unittest.main()
