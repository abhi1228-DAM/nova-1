import unittest
import numpy as np
import mujoco as mj
from mission29 import Mission, COMMAND


class Blind:
    def update_scene(self, *args, **kwargs):
        pass

    def render(self):
        return np.zeros((320, 320, 3), dtype=np.uint8)


class MissionTests(unittest.TestCase):
    def test_occlusion(self):
        r = Mission().trial(Blind(), 49000, COMMAND)
        self.assertEqual((r['result'], r['ticks']), ('target obscured', 0))

    def test_recovery(self):
        e = Mission()
        with mj.Renderer(e.m, height=320, width=320) as cam:
            for seed, fault in [(49000, False), (49000, True), (50000, True)]:
                with self.subTest(seed=seed, fault=fault):
                    r = e.trial(cam, seed, COMMAND, fault, True)
                    self.assertEqual(r['result'], 'complete')
                    x = np.array(e.frames)
                    self.assertEqual(x.shape, (r['ticks'], 104))
                    self.assertTrue(np.all(np.diff(x[:, 1]) == 1))
                    self.assertEqual(np.count_nonzero(x[:, 2]), 5)
                    self.assertEqual(27 in x[:, 4], fault)
                    self.assertAlmostEqual(r['sim_seconds'], .02 * len(x))
                    if fault:
                        self.assertEqual([c[1:] for c in r['contacts']],
                                         [[True, True]]*2 + [[False, False]] + [[True, True]]*2)
