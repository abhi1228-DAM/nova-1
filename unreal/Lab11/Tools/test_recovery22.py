import json
from pathlib import Path
import unittest
import numpy as np
from recovery22 import Biped, Walker, episode, policy, approach, paired
from walk21 import walk
from results22 import summary


class RecoveryTests(unittest.TestCase):
    def test_pre_push_equivalence(self):
        env=Biped()
        episode(env,16000,policy(33))
        normal=[]
        walk(env,Walker(),normal.append)
        env=Biped()
        episode(env,16000,policy(33))
        frames=[]
        result=approach(env,Walker(),frames.append)
        self.assertTrue(result['arrived'])
        for i,p in enumerate(frames):
            self.assertEqual(len(p),57)
            self.assertTrue(np.isfinite(p).all())
            self.assertEqual(p[0],i+1)
            self.assertEqual(p[1],p[4])
            self.assertEqual(p[2],p[5])
            if i<result['onset']:
                np.testing.assert_allclose(p[:53],normal[i],atol=1e-9)
            if i<result['ready']:
                self.assertFalse(p[54:].any())
        self.assertEqual(result['detected'],result['onset'])
        self.assertTrue(frames[result['ready']][54:].any())

    def test_duration(self):
        for duration in [5,7]:
            r=paired(16000,duration)
            a=r['adaptive']
            self.assertEqual(a['ready'],a['onset']+duration+1)
            self.assertEqual(a['force_N'],r['baseline']['force_N'])

    def test_no_push(self):
        env=Biped()
        episode(env,16000,policy(33))
        result=approach(env,Walker(),duration=0)
        self.assertIsNone(result['detected'])
        self.assertEqual(result['correction'],[0.,0.,0.])

    def test_pairs(self):
        for filename,start,n,length in [('paired',24000,100,5),('longer',25000,50,7)]:
            rows=json.loads((Path(__file__).resolve().parents[1]/'Evidence/V22'/(filename+'.json')).read_text())
            self.assertEqual([r['seed'] for r in rows],list(range(start,start+n)))
            for r in rows:
                if r['balance']:
                    for key in ('onset','duration','force_N'):
                        self.assertEqual(r['adaptive'][key],r['baseline'][key])
                    self.assertEqual(r['adaptive']['duration'],length)
            totals=summary(rows)
            self.assertEqual(totals['adaptive']['arrived']-totals['baseline']['arrived'],totals['gained']-totals['lost'])


    def test_live_receipt(self):
        from mission20 import validate
        record=json.loads((Path(__file__).resolve().parents[1]/'Evidence/V22/live.json').read_text())
        self.assertTrue(record['adaptive'])
        self.assertEqual(validate(record),'two placements verified')
        record['gait']['ready']+=1
        with self.assertRaises(ValueError):
            validate(record)


if __name__=='__main__':
    unittest.main()
