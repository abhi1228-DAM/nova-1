import json
import math
import unittest
from pathlib import Path
import numpy as np
from sort302 import choose, X, Sort, mj, COMMAND


class Sorting(unittest.TestCase):
    def test_priority(self):
        for i,x in enumerate(X):
            gate=np.array([x,.21,.89])
            self.assertEqual(choose({0,1},gate),1-i)
            self.assertIsNone(choose({i},gate))
        self.assertEqual(choose({0,1},np.array([.88,.04,.89])),0)

    def test_live_packets(self):
        class Sink:
            def send(self,row):
                self.count+=1
                assert len(row)==self.width==114 and np.isfinite(row).all()
                return 35,True,False
        robot=Sort()
        robot.stream=Sink()
        with mj.Renderer(robot.m,height=320,width=320) as cam:
            for seed in [92000,92001]:
                robot.stream.count=0
                result=robot.trial(cam,seed,COMMAND,save=True)
                self.assertEqual(result['result'],'complete')
                self.assertEqual(robot.stream.count,result['ticks']-1)
                self.assertNotEqual(result['blocked'],result['order'][0])

    def test_results(self):
        path=Path(__file__).resolve().parents[1]/'Evidence/V302/sort302.json'
        rows=json.loads(path.read_text())[4:]
        self.assertEqual([r['seed'] for r in rows],list(range(96000,96030)))
        for r in rows:
            if r['result']=='no clear route':
                self.assertEqual(r['ticks'],0)
                continue
            self.assertEqual(r['result'],'complete')
            self.assertEqual(sorted(r['order']),['green','red'])
            self.assertNotEqual(r['blocked'],r['order'][0])
            for i,x in enumerate(X):
                self.assertLessEqual(math.dist(r['positions'][i*3:i*3+3],[x,.21,.9]),.05)
