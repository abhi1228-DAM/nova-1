"""Evidence checks for the live Unreal tests."""
from pathlib import Path
import json
import unittest
import numpy as np
from cell19 import detect
from check19 import verify,suite

EVIDENCE=Path(__file__).resolve().parents[1]/'Evidence/V119'


class Results19(unittest.TestCase):
    def test_balance_pairs(self):
        rows=json.loads((EVIDENCE/'stance19.json').read_text())
        self.assertEqual(len(rows),200)
        for strong,totals in ((False,[97,97]),(True,[47,55])):
            samples=[r for r in rows if r['double']==strong]
            for i,row in enumerate(samples,17000):
                self.assertEqual(row['original']['seed'],i)
                self.assertEqual(row['wide']['seed'],i)
                self.assertEqual(row['original']['force_N'],row['wide']['force_N'])
            self.assertEqual([sum(r[k]['status']==1 for r in samples) for k in ('original','wide')],totals)

    def test_balance_recovery(self):
        old=json.loads((EVIDENCE.parent/'double-16.json').read_text())
        new=json.loads((EVIDENCE/'wide.json').read_text())
        self.assertEqual((old['seed'],old['force_N']),(new['seed'],new['force_N']))
        self.assertEqual((old['status'],new['status']),(-1,1))
        self.assertEqual(new['steps'],200)

    def test_frame(self):
        raw=(EVIDENCE/'example.ppm').read_bytes()
        image=np.frombuffer(raw[-512*512*3:],dtype=np.uint8).reshape(512,512,3)
        self.assertEqual(set(detect(image)),{0,1,2})
        with self.assertRaises(ValueError):
            detect(image[:,:,::-1])

    def test_placements(self):
        self.assertEqual(suite(EVIDENCE)['placements'],12)

    def test_invalid_evidence(self):
        trace=json.loads((EVIDENCE/'021.json').read_text())
        receipt=(EVIDENCE/'021.log').read_text()
        with self.assertRaises(ValueError):
            verify('021',trace,'')
        trace[3]['centres_m']['2'][0]+=.03
        with self.assertRaises(ValueError):
            verify('021',trace,receipt)
