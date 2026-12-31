import unittest
import numpy as np
import mujoco as mj
from unified import Unified, COMMAND, score
from check30 import verify


class MissionTest(unittest.TestCase):
    def test_continuity(self):
        class Instrumented(Unified):
            resets = 0
            ground = False

            def reset(self, **kw):
                self.resets += 1
                super().reset(**kw)

            def step_motor(self, m, ref, force=0):
                ok = super().step_motor(m, ref, force)
                if self.stage == 31 and self.d.qpos[2]<.35:
                    self.ground |= any(0 in c.geom for c in self.d.contact)
                return ok

        e = Instrumented()
        with mj.Renderer(e.m,height=320,width=320) as cam:
            r = e.trial(cam,77000,COMMAND,save=True)
        self.assertEqual(e.resets,1)
        self.assertTrue(e.ground)
        self.assertEqual(r['result'],'complete')
        self.assertGreaterEqual(e.floor['stable_steps'],250)
        x = np.asarray(e.frames)
        np.testing.assert_array_equal(x[:,1],np.arange(1,len(x)+1))
        self.assertAlmostEqual(e.d.time,len(x)*.02)
        self.assertEqual(np.count_nonzero(x[:,2]==190),6)
        n = e.floor['resume_tick']
        self.assertTrue(score(dict(r,ticks=len(x)-n),x[n:],35,True))
        self.assertFalse(verify(dict(r,applied=[35,True],floor=e.floor),''))

    def test_paired_evidence(self):
        import json
        from audit30 import DATA, check
        rows, arm, control = [json.loads((DATA/name).read_text()) for name in
                              ('unified.json','tabletop.json','control30.json')]
        counts, passes = check(rows, arm)
        self.assertEqual((counts['complete'], passes), (26,120))
        self.assertEqual(len(control),30)
        self.assertEqual(sum(r['passed'] for r in control),25)
        for r, c in zip(rows,control):
            self.assertEqual(c['seed'],r['seed'])
            self.assertEqual(c['floor'],r['floor'])
            self.assertFalse(c['fault'])
            if c['passed']:
                self.assertEqual([x[1:] for x in c['contacts']],[[True,True]]*3)
        with self.assertRaises(ValueError):
            check(rows[:-1], arm)
