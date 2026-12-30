import json
from pathlib import Path
import unittest
import numpy as np
from body24 import Body,MODEL,run,policy
from stride24 import walk,Walker
from assist24 import assist

DATA=Path(__file__).resolve().parents[1]/'Evidence/V24'


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.actor=policy(33)
        self.plan=json.loads(MODEL.read_text())['actions']+[True]

    def test_continuity(self):
        for seed,n in [(16000,5),(29094,7)]:
            e=Body()
            r=run(e,self.actor,seed,self.plan,n)
            self.assertEqual(r['status'],1)
            g=walk(e,Walker())
            self.assertTrue(g['arrived'])
            self.assertEqual(e.t,200+g['ticks'])
            self.assertGreaterEqual(g['switches'],8)

    def test_future_duration_hidden(self):
        def prefix(n):
            e=Body()
            poses=[]
            run(e,self.actor,29094,self.plan,n,lambda env,*_:poses.append(env.d.qpos.copy()))
            return np.array(poses[:53])
        short=prefix(3)
        np.testing.assert_array_equal(short,prefix(7))
        self.assertNotEqual(short[-1,-2],-short[-1,-1])

    def test_assisted_release(self):
        e=Body()
        seed=json.loads((DATA/'assist24.json').read_text())[0]['seed']
        self.assertEqual(run(e,self.actor,seed,self.plan)['status'],-1)
        result=assist(e,self.actor)
        self.assertTrue(result['released'] and result['upright'])

    def test_pairs(self):
        rows=json.loads((DATA/'paired24.json').read_text())
        self.assertEqual(len(rows),100)
        for i,row in enumerate(rows,29000):
            a,b=row['base'],row['adaptive']
            self.assertEqual(a['seed'],i)
            for k in ('seed','duration','force'):
                self.assertEqual(a[k],b[k])
            self.assertEqual(b['status']==1,row['gait'] is not None)
