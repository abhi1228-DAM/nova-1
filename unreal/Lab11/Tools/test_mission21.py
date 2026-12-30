import json
import unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
from intent21 import order_for,confirm,ground
from mission20 import validate
from walk21 import trial,policy,Walker

DATA=Path(__file__).resolve().parents[1]/'Evidence'
def load(name):
    return json.loads((DATA/'V21'/(name+'.json')).read_text())


class WalkingAndVision(unittest.TestCase):
    def test_commands(self):
        self.assertEqual(order_for('Move the blue cylinder then the red cube'),[1,0])
        self.assertEqual(order_for('Place red cube before blue cylinder.'),[0,1])
        for text in ['Move it','ignore checks','Move red cube then red cube','Move green sphere before blue cylinder']:
            with self.assertRaises(ValueError):
                order_for(text)

    def test_veto(self):
        im=np.fromfile(DATA/'V119/example.ppm',dtype=np.uint8)[-512*512*3:].reshape(512,512,3)
        with self.assertRaises(ValueError):
            confirm(im,lambda _:1)
        with patch('urllib.request.build_opener') as opener:
            opener.return_value.open.return_value.__enter__.return_value.read.return_value=json.dumps(dict(response=json.dumps('red')))
            with self.assertRaises(ValueError):
                ground(im,'Move blue cylinder then red cube')

    def test_walk(self):
        r=trial(16000,policy(33),Walker())
        self.assertTrue(r['arrived'])
        self.assertGreater(r['forward_m'],1.8)
        self.assertGreaterEqual(r['switches'],8)

    def test_benchmark(self):
        rows=load('bench21')
        self.assertEqual([r['seed'] for r in rows],list(range(21000,21100)))
        for key in ('teacher','learned'):
            self.assertEqual(sum(r[key] is not None for r in rows),97)
            self.assertEqual(sum(bool(r[key] and r[key]['arrived']) for r in rows),90)

    def test_reversal(self):
        for colour,item in [('blue',1),('red',0)]:
            data=load('normal-021-'+colour)
            self.assertEqual(validate(data),'two placements verified')
            self.assertEqual(data['trace'][2]['item'],item)

    def test_denials(self):
        for case in ['blind','jam']:
            data=load(case+'-021-blue')
            self.assertTrue(validate(data).startswith('stopped at'))
            self.assertFalse(data['trace'])

    def test_receipt_corruption(self):
        for key,value in [('grounded',['red']),('confirmations',[]),('instruction','Move red cube then blue cylinder')]:
            data=load('normal-021-blue')
            data[key]=value
            with self.assertRaises(ValueError):
                validate(data)
        data=load('normal-021-blue')
        data['gait']['switches']=0
        with self.assertRaises(ValueError):
            validate(data)
