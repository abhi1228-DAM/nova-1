import copy
import json
from pathlib import Path
import unittest
import numpy as np
from bench28 import validated
from resume28 import mission
from push28 import trial,loaded,policy

DATA=Path(__file__).resolve().parents[1]/'Evidence/V28'


class ResumeTests(unittest.TestCase):
    def test_resume(self):
        r,frames=mission(48000,save=True)
        self.assertTrue(validated(r))
        x=np.array(frames)
        self.assertLess(x[:,6].min(),.35)
        self.assertGreater(x[-1,6],.76)
        self.assertEqual(sum(x[:,1]>0),6)
        self.assertEqual([i for _,tag,i in r['events'] if tag=='reach'],[0,1,1,2])

    def test_no_false_success(self):
        r,_=mission(48000,interrupt=False)
        self.assertTrue(r['completed'])
        self.assertFalse(validated(r))
        rows=json.loads((DATA/'tasks28.json').read_text())
        self.assertEqual(len(rows),30)
        for row in rows:
            self.assertEqual(validated(row),row['verified'])
            bad=copy.deepcopy(row)
            bad['events']=[x for x in row['events'] if x[1]!='stable']
            self.assertFalse(validated(bad))

    def test_stop(self):
        r,_=mission(48003)
        self.assertFalse(r['completed'])
        self.assertEqual(r['events'][-1][1:],['stop',1])

    def test_push(self):
        rows=json.loads((DATA/'push28-34000.json').read_text())
        for key,kg in [('adaptive',0),('loaded',.25)]:
            row=next(r for r in rows if r[key]['variant'] and r[key]['status']==1)
            self.assertEqual(trial(loaded(kg),policy(33),row['seed'],row['duration']),(1,row[key]['variant']))

    def test_settle_before_resume(self):
        from resume28 import Session,collidable
        s=Session(collidable(45017,0))
        self.assertTrue(s.recover())
        self.assertEqual([tag for _,tag,_ in s.events],['floor','settling','stable'])
        self.assertTrue(s.stable())
