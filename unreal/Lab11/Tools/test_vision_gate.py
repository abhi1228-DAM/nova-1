import unittest
from unittest.mock import patch
import vision_gate as v

class VisionTests(unittest.TestCase):
    def test_missing(self):
        with self.assertRaises(ValueError):
            v.decide(b'',0)

    def test_black(self):
        with self.assertRaises(ValueError):
            v.decide(bytes(3840),1)

    def test_reject_duplicates(self):
        with patch.object(v,'detect',return_value=[1,1,2]):
            with self.assertRaises(ValueError):
                v.decide(bytes(3840),1)

    def test_shuffled(self):
        for order in ([2,0,1],[1,2,0],[0,1,2]):
            with patch.object(v,'detect',return_value=order):
                for slot,item in enumerate(order):
                    self.assertEqual(v.decide(bytes(3840),item),slot)

    def test_depth(self):
        raw=bytearray(3840)
        for x in (20,48,76):
            for y in range(14,26):
                start=y*96+x-6
                raw[start:start+12]=bytes([224])*12
        raw[14*96+76]=120
        with patch.object(v,'classify',side_effect=[0,1,1]):
            self.assertEqual(list(v.detect(raw)),[0,1,2])
