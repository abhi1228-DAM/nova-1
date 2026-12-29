import unittest
import numpy as np
from biped import Biped
from evaluate import policy

class Tests(unittest.TestCase):
    def test_contact(self):
        e=Biped()
        e.reset(seed=1)
        for _ in range(10):
            e.step(np.zeros(4))
        self.assertEqual(e.m.nv,14)
        self.assertEqual(e.m.nu,8)
        self.assertEqual(len(set(e.d.contact.geom.flatten())),3)

    def test_randomisation(self):
        e=Biped()
        def settings(i):
            e.reset(seed=i)
            return [e.m.body_mass[1],e.m.geom_friction[0,0],*e.force]
        self.assertEqual(settings(1),settings(1))
        self.assertTrue(all(a!=b for a,b in zip(settings(1),settings(2))))

    def test_push(self):
        a,b=Biped(),Biped(True)
        for e in [a,b]:
            e.reset(seed=6)
            for i in range(56):
                e.step(np.zeros(4))
                np.testing.assert_allclose(e.d.xfrc_applied[1,:2],e.force if 50<=i<55 else 0.)
        np.testing.assert_allclose(b.force,2*a.force)

    def test_fall(self):
        e=Biped()
        e.reset(seed=2)
        e.d.qpos[0]=.6
        self.assertEqual(e.step(np.ones(4))[2:4],(True,False))
        self.assertLessEqual(np.max(np.abs(e.d.ctrl)),50)

    def test_exports(self):
        for seed in [11,22,33]:
            a=policy(seed)(np.ones(22))
            self.assertEqual(a.shape,(4,))
            self.assertTrue(np.all(np.abs(a)<=1))
