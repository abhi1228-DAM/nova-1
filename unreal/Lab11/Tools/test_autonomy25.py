import unittest
import json
from pathlib import Path
import numpy as np
from autonomy25 import Autonomous,load_actor,policy,run
from cross25 import loaded,cross,Walker,clear
from stand25 import crouch

DATA=Path(__file__).resolve().parents[1]/'Evidence/V25'


class AutonomyTests(unittest.TestCase):
    def setUp(self):
        self.a=policy(33)
        self.choose=load_actor()

    def test_blind(self):
        def simulate(mask):
            e=Autonomous()
            e.planning=True
            def hide(env,*args):
                if mask:
                    env.d.xfrc_applied[1,:2]=[999,-999]
            r=run(e,self.a,16000,self.choose,5,hide)
            return r,e.estimated
        r,x=simulate(False)
        b,y=simulate(True)
        self.assertEqual(r,b)
        self.assertEqual(r['status'],1)
        np.testing.assert_allclose(x,y)
        self.assertGreater(np.linalg.norm(y),100)

    def test_gate(self):
        self.assertFalse(clear(-1.5,.75))
        self.assertFalse(clear(0,0))
        self.assertTrue(clear(1.,.75))
        for jam in (True,False):
            e=loaded()
            r=run(e,self.a,29094,self.choose,7)
            self.assertEqual(r['status'],1)
            result=cross(e,self.a,Walker(),jam=jam)
            self.assertEqual(result['arrived'],not jam)
            if jam:
                self.assertTrue(result['blocked'])
            else:
                self.assertGreater(result['clearance'],.55)
                self.assertEqual(result['hold'],90)

    def test_crouch(self):
        self.assertTrue(crouch(35000)['upright'])

    def test_pairs(self):
        rows=json.loads((DATA/'paired25.json').read_text())
        self.assertEqual(len(rows),100)
        for seed,row in enumerate(rows,34000):
            self.assertEqual({r['seed'] for r in row.values()},{seed})
            for k in ['force','duration']:
                self.assertEqual(len({r[k] for r in row.values()}),1)
        self.assertEqual(sum(r['adaptive']['status']==1 for r in rows),43)
