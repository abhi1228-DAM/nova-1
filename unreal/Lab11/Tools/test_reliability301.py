import csv
import unittest
from pathlib import Path
from bench301 import REGRESSION
from unified import Unified, COMMAND, mj, score


class ReliabilityTests(unittest.TestCase):
    def test_cohorts(self):
        path = Path(__file__).resolve().parents[1]/'Evidence/V301/results.csv'
        with path.open() as source:
            rows = list(csv.DictReader(source))
        self.assertEqual([int(r['seed']) for r in rows], REGRESSION+list(range(91000,91100)))
        for row in rows:
            self.assertGreaterEqual(int(row['stable_steps']),250)
            self.assertLessEqual(float(row['error_mm']),50)
            self.assertEqual(row['passed'],'1')

    def test_previous_failures(self):
        e = Unified()
        with mj.Renderer(e.m,height=320,width=320) as cam:
            for seed in REGRESSION:
                with self.subTest(seed=seed):
                    r=e.trial(cam,seed,COMMAND,save=True)
                    n=e.floor['resume_tick']
                    self.assertEqual(r['result'],'complete')
                    self.assertEqual(len(r['contacts']),5)
                    self.assertGreaterEqual(e.floor['stable_steps'],250)
                    self.assertTrue(score(dict(r,ticks=r['ticks']-n),e.frames[n:],35,True))
