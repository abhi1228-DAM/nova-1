import unittest
from walk import ROOT, M, json, rollout, np


class WalkTests(unittest.TestCase):
    def setUp(self):
        self.p = json.loads((ROOT/'gait.json').read_text())

    def test_mapping(self):
        for side, foot, geom in [('left',4,5), ('right',7,8)]:
            self.assertEqual(M.body(side+'_foot').id, foot)
            self.assertEqual(M.geom_bodyid[geom], foot)

    def test_replay(self):
        r = rollout(self.p,123)
        rollout(self.p,456)
        self.assertEqual(r, rollout(self.p,123))

    def test_motion(self):
        r = rollout(self.p, seconds=10)
        self.assertTrue(r['held'])
        self.assertGreater(r['x'],4)
        self.assertGreater(r['switches'],20)

    def test_stationary(self):
        r = rollout(np.zeros(10))
        self.assertLess(abs(r['x']),.01)
        self.assertEqual(r['switches'],0)
