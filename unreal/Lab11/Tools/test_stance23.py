import json
import unittest
from pathlib import Path
import numpy as np
from stance23 import Stance, Biped, trial, policy

DATA=Path(__file__).resolve().parents[1]/'Evidence/V23'


class TestStance(unittest.TestCase):
    def test_original_failure_and_recovery(self):
        actor=policy(33)
        old=trial(Biped(True),16000,actor)
        self.assertEqual((old['status'],old['steps']),(-1,91))
        env=Stance(actor=actor)
        result=trial(env,16000,actor)
        self.assertEqual(old['force_N'],result['force_N'])
        self.assertEqual(result['status'],1)
        self.assertGreater(result['lateral_cm'],10)
        self.assertEqual(env.start,51)
        self.assertEqual(env.m.nu,10)
        self.assertAlmostEqual(result['drift_cm'],6.03,delta=.3)

    def test_mirror_and_reset(self):
        actor=policy(33)
        e=Stance(actor=actor)
        o,_=e.reset(seed=16000)
        e.force[1]*=-1
        for _ in range(51):
            o=e.step(actor(o))[0]
            self.assertIsNone(e.start)
        e.step(actor(o))
        self.assertEqual(e.side,0)
        self.assertGreaterEqual(e.plan[0],0)
        e.reset(seed=16001)
        self.assertIsNone(e.start)
        self.assertFalse(any(e.plan))
        self.assertFalse(np.any(e.d.xfrc_applied))

    def test_benchmark(self):
        rows=json.loads((DATA/'paired23.json').read_text())
        self.assertEqual(len(rows),100)
        for seed,row in enumerate(rows,26000):
            self.assertEqual({r['seed'] for r in row.values()},{seed})
            self.assertEqual(len({r['force_N'] for r in row.values()}),1)
        for key,n in [('original',38),('neutral',38),('adaptive',46)]:
            self.assertEqual(sum(r[key]['status']==1 for r in rows),n)
