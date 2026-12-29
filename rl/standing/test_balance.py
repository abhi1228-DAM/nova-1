import unittest
import numpy as np
from balance import Balance
from evaluate import pd, policy

class Checks(unittest.TestCase):
    def test_seed(self):
        a,b=Balance(),Balance()
        np.testing.assert_array_equal(a.reset(seed=17)[0], b.reset(seed=17)[0])
        self.assertEqual(a.push,b.push)

    def test_clip_and_fall(self):
        env=Balance()
        env.reset(seed=1)
        env.data.qpos[0]=.46
        _,_,failed,end,_=env.step([12])
        self.assertEqual(env.data.ctrl[0],1)
        self.assertTrue(failed and not end)

    def test_impulse(self):
        env=Balance()
        env.reset(seed=42)
        env.data.qpos[0]=env.data.qvel[0]=0
        for _ in range(75):
            env.step([0])
        self.assertAlmostEqual(env.data.qvel[0],0)
        env.step([0])
        self.assertGreater(abs(env.data.qvel[0]),.1)

    def test_end(self):
        for action in [pd,policy()]:
            env=Balance()
            obs,_=env.reset(seed=101)
            for i in range(250):
                obs,_,failed,end,_=env.step(action(obs))
                self.assertFalse(failed)
                self.assertEqual(end,i==249)
            self.assertAlmostEqual(env.data.time,5)
