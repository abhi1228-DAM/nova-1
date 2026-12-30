import json
import unittest
from pathlib import Path
import numpy as np
from replay26 import Carry,record,learned,policy

DATA=Path(__file__).resolve().parents[1]/'Evidence/V26'


class ReplayTests(unittest.TestCase):
    def test_pose_frames(self):
        e=Carry()
        e.planning=True
        r,x=record(e,policy(33),learned(),39000)
        self.assertTrue(r['success'])
        self.assertGreater(r['lifts'],0)
        self.assertEqual(x.shape,(e.t,104))
        self.assertEqual(x.strides[0],832)
        np.testing.assert_array_equal(x[:,1],np.arange(1,e.t+1))
        poses=x[:,6:].reshape(len(x),14,7)
        np.testing.assert_allclose(np.linalg.norm(poses[:,:,3:],axis=2),1,atol=1e-6)
        self.assertGreater(poses[-1,-1,0]-poses[0,-1,0],1.8)
        self.assertEqual(e.m.neq,0)
        self.assertEqual(e.m.nu,18)
        self.assertEqual(e.m.body('cargo').mass[0],.08)

    def test_contact_loss(self):
        e=Carry()
        e.planning=True
        r,x=record(e,policy(33),learned(),16000,5)
        self.assertTrue(r['walk']['arrived'])
        self.assertFalse(r['success'])
        self.assertTrue(np.any(x[:,4]<2))

    def test_pairs(self):
        rows=json.loads((DATA/'paired26.json').read_text())[2:]
        self.assertEqual([r['balance']['seed'] for r in rows],list(range(39000,39050)))
        self.assertEqual(sum(r['baseline'] for r in rows),14)
        self.assertEqual(sum(r['success'] for r in rows),17)
