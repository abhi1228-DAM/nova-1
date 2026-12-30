import json
from pathlib import Path
import unittest
from mission20 import validate

EVIDENCE=Path(__file__).resolve().parents[1]/'Evidence/V20'


def load(name):
    return json.loads((EVIDENCE/(name+'.json')).read_text())


class MissionTests(unittest.TestCase):
    def test_live_sessions(self):
        for name in ('normal-021','normal-120','push-021','jam-021','blind-021'):
            with self.subTest(name=name):
                record=load(name)
                self.assertEqual(validate(record),record['result'])

    def test_layout_changes_first_pickup(self):
        orders=[[d['item'] for d in load('normal-'+layout)['trace'] if 'item' in d]
                for layout in ('021','120')]
        self.assertEqual(orders,[[0,1],[1,0]])

    def test_invalid_stage_evidence(self):
        for stage in ('V20 START','V20 RECOVERED','V20 HOLD','V20 RESUME','V20 AT TABLE','CELL END','BALANCE frame=200'):
            data=load('normal-021')
            data['events']=data['events'].replace(stage,'MISSING')
            with self.subTest(stage=stage),self.assertRaises(ValueError):
                validate(data)

    def test_hold_clock(self):
        data=load('normal-021')
        data['events']=data['events'].replace('RESUME walk=','RESUME walk=1')
        with self.assertRaises(ValueError):
            validate(data)

    def test_target_drift(self):
        data=load('normal-021')
        data['trace'][3]['centres_m']['2'][0]+=.02
        with self.assertRaises(ValueError):
            validate(data)

    def test_no_pickup_after_stop(self):
        for case in ('push','jam','blind'):
            data=load(case+'-021')
            data['trace']=[{'item':1}]
            with self.subTest(case=case),self.assertRaises(ValueError):
                validate(data)
