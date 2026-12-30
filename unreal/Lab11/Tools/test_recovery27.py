import unittest
from pathlib import Path
import json
import numpy as np
from getup27 import attempt
from push27 import trial,loaded,policy
from checkfloor27 import verify
from floor27 import model
from rise26 import prone

DATA=Path(__file__).resolve().parents[1]/'Evidence/V27'


class Recovery27(unittest.TestCase):
    def test_rise_requires_variant(self):
        self.assertFalse(verify(prone())['passed'])
        self.assertTrue(verify(model())['passed'])

    def test_three_orientations(self):
        for side in (0,1,-1):
            frames=[]
            r=attempt(45000,side,frames)
            self.assertTrue(r['passed'])
            self.assertLess(r['initial'],.35)
            self.assertGreater(r['final'],.76)
            self.assertGreater(r['min_up'],np.cos(np.deg2rad(5)))
            self.assertLess(r['max_speed'],.1)
            self.assertGreater(len(frames),250)

    def test_retained_limits(self):
        a=policy(33)
        for kg,seed,n in [(0,16000,5),(.25,29094,7)]:
            frames=[]
            self.assertEqual(trial(loaded(kg),a,seed,n,frames),1)
            self.assertEqual(len(frames),200)
            self.assertTrue(all(t<5 and d<.1 for _,t,d in frames[-50:]))

    def test_floor_evidence(self):
        rows=json.loads((DATA/'floor27.json').read_text())
        self.assertEqual(len(rows),60)
        self.assertEqual(len({(r['seed'],r['side']) for r in rows}),60)
        for r in rows:
            self.assertEqual(r['passed'],r['min_up']>np.cos(np.deg2rad(5)) and r['max_speed']<.1 and r['final']>.76)

    def test_reference_reproduction(self):
        previous=json.loads((DATA.parent/'V25/paired25.json').read_text())
        rows=json.loads((DATA/'paired27-34000.json').read_text())
        self.assertEqual(len(rows),len(previous))
        for new,old in zip(rows,previous):
            for key in ('adaptive','loaded'):
                self.assertEqual(new['seed'],old[key]['seed'])
                self.assertEqual(new['duration'],old[key]['duration'])
                self.assertEqual(new[key]['force'],old[key]['force'])
                self.assertEqual(new[key]['previous'],old[key]['status'])

    def test_limb_contact(self):
        from contact27 import collidable
        record=attempt(45000,0,factory=collidable)
        stored=json.loads((DATA/'contact27.json').read_text())
        self.assertEqual(len(stored),60)
        self.assertEqual(record['passed'],stored[0]['passed'])
        self.assertAlmostEqual(record['final'],stored[0]['final'],places=5)
