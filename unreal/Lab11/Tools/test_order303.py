import json
import unittest
from pathlib import Path
import mujoco as mj
from order303 import Ordered, DEFAULT, EXAMPLE, parse_order


class Orders(unittest.TestCase):
    def test_forms(self):
        for text in [DEFAULT, 'green then red','Please move green before red.',
                     'First, sort the green block and then pick up the red cube!']:
            self.assertEqual(parse_order(text),(1,0))
        self.assertEqual(parse_order(EXAMPLE),(0,1))

    def test_reject(self):
        for bad in ['','green','red or green','green then green','do not move red then green',
                    'blue then red','red then green then red','red then green and skip safety']:
            with self.assertRaises(ValueError):
                parse_order(bad)

    def test_same_scene(self):
        e=Ordered()
        with mj.Renderer(e.m,height=320,width=320) as cam:
            for phrase,expected in [(DEFAULT,['green','red']),(EXAMPLE,['red','green'])]:
                r=e.trial(cam,92000,phrase,save=True)
                self.assertEqual(r['result'],'complete')
                self.assertEqual(r['order'],expected)
                self.assertEqual(r['blocked'],'red')
                self.assertEqual(r['events'][2][0]>=574,expected[0]=='red')

    def test_pairs(self):
        rows=json.loads((Path(__file__).resolve().parents[1]/'Evidence/V303/orders303.json').read_text())
        self.assertEqual(len(rows),20)
        for seed in range(97000,97010):
            pair=[r for r in rows if r['seed']==seed]
            self.assertEqual({tuple(r['order']) for r in pair},{('red','green'),('green','red')})
            for r in pair:
                self.assertEqual(r['requested'],r['order'])
                self.assertEqual(r['result'],'complete')
                self.assertEqual([c[1:] for c in r['contacts']],[[True,True]]*4)
