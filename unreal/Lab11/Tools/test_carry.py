import unittest
from pathlib import Path
from verify_carry import verify

class CarryEvidence(unittest.TestCase):
    def test_return(self):
        trace = (Path(__file__).resolve().parents[1]/'Evidence'/'carry.log').read_text()
        verify(trace)
        for before, after in [('DUAL CONTACT', 'MISSING'), ('gap=8.', 'gap=9.'),
                              ('LAB17 COMPLETE', 'INTERRUPTED'), ('Y=0.', 'Y=5.')]:
            with self.subTest(event=before), self.assertRaises(ValueError):
                verify(trace.replace(before, after))
