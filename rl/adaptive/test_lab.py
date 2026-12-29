import unittest
from lab import run, scene, np


class TestLab(unittest.TestCase):
    def test_crossing_control(self):
        baseline = run('crossing',0,False)
        self.assertTrue(baseline['collision'])
        self.assertFalse(baseline['ok'])
        result = run('crossing',0)
        for key in ('ok','held','stopped','resumed'):
            self.assertTrue(result[key])
        self.assertGreater(result['gap'],0)

    def test_repeatable(self):
        self.assertEqual(run('terrain',1),run('terrain',1))

    def test_ground(self):
        model,_ = scene('terrain',1)
        heights = [2*model.geom('pad'+str(i)).size[2] for i in range(4)]
        self.assertTrue(all(.004<=h<=.018 for h in heights))
        self.assertTrue(run('terrain',1)['ok'])

    def test_force(self):
        samples = []
        def measure(m,d):
            samples.append(np.linalg.norm(d.xfrc_applied[1,:2]))
        self.assertTrue(run('push',0,render=measure)['ok'])
        self.assertEqual(np.count_nonzero(samples),5)
        self.assertTrue(18 <= max(samples) <= 45)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            run('unknown',0)
