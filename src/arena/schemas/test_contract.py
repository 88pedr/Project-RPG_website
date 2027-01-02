import json
import unittest
from pathlib import Path
from pydantic import ValidationError
from . import protocol as p

ROOT = Path(__file__).parent
class Contracts(unittest.TestCase):
    def test_export(self):
        self.assertEqual(json.loads((ROOT/'ws_protocol.json').read_text()), p.Wire.json_schema())

    def test_events(self):
        examples = json.loads((ROOT/'examples.json').read_text())
        self.assertEqual(set(p.EVENTS), {e['type'] for e in examples['valid']})
        for event in examples['valid']:
            with self.subTest(event=event['type']):
                p.Wire.validate_json(json.dumps(event))
        for event in examples['invalid']:
            with self.subTest(event=event['type']), self.assertRaises(ValidationError):
                p.Wire.validate_json(json.dumps(event))

    def test_geometry(self):
        for model, data in [
            (p.Box,dict(left=4,right=3,top=0,bottom=2)),
            (p.GridConfig,dict(cell_size_px=0,meters_per_cell=1)),
            (p.LightSource,dict(id='l',bright_m=3,dim_m=1)),
            (p.WallSegment,dict(id='w',a=dict(x=0,y=0),b=dict(x=0,y=0))),
            (p.Pool,dict(current=4,maximum=3)),
        ]:
            with self.subTest(model=model), self.assertRaises(ValidationError):
                model.model_validate(data)

    def test_result(self):
        with self.assertRaises(ValidationError):
            p.DiceRollEvent(count=1,faces=6,results=[7],modifier=0,total=7,physics_seed='0'*32)

    def test_projection(self):
        with self.assertRaises(ValidationError):
            p.TokenState(id='a',center=dict(x=0,y=0),name='A',hp_mode='hidden',
                         resources={'hp':dict(current=1,maximum=1)})

    def test_snapshot_refs(self):
        sample = json.loads((ROOT/'examples.json').read_text())['valid'][0]
        sample['payload']['data']['initiative']=[dict(token_id='missing',score=1)]
        with self.assertRaises(ValidationError):
            p.Wire.validate_python(sample)

    def test_invalid_envelope(self):
        sample = json.loads((ROOT/'examples.json').read_text())['valid'][0]
        for key in ('version','revision','event_id'):
            with self.subTest(key=key), self.assertRaises(ValidationError):
                p.Wire.validate_python({**sample,'payload':{**sample['payload'],key:None}})

    def test_analysis_routes(self):
        doc = (ROOT/'CONTRACT.md').read_text()
        paths = ('/api/arena/{encounter_id}/map/analyze',
                 '/app/arena/encounters/{encounter_id}/map/analyze')
        self.assertEqual(tuple(p.ANALYSIS_ROUTES), paths)
        for path in paths:
            self.assertIn('POST '+path, doc)
        self.assertEqual(p.ANALYSIS_ROUTES[paths[0]], 'map_ticket')
        self.assertEqual(p.ANALYSIS_ROUTES[paths[1]], 'session')

    def test_image_body(self):
        for mime in ('image/png','image/jpeg','image/webp'):
            p.MapImage(content_type=mime, body=b'raw')
        for mime, body in [('application/json',b'{"map_id":"forest"}'),
                           ('image/png',b''), ('image/png','text')]:
            with self.assertRaises(ValidationError):
                p.MapImage(content_type=mime,body=body)

    def test_analysis_bounds(self):
        data = dict(map_id='forest',width=640,height=320,confidence=0.9,
                    suggested_crop_box=dict(left=0,top=0,right=640,bottom=320),
                    cell_size_px=64,offset_x=32,offset_y=32,cols=10,rows=5)
        p.MapAnalysis(**data)
        for edit in (dict(width=639),dict(cell_size_px=None),dict(confidence=2)):
            with self.assertRaises(ValidationError):
                p.MapAnalysis(**(data|edit))
        p.MapAnalysis(**(data|dict(cell_size_px=None,suggested_crop_box=None,
                                  cols=0,rows=0,offset_x=0,offset_y=0,confidence=0)))
