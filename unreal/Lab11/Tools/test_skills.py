import sqlite3
import unittest
from skills import ROOT, compare, extract, initialise, load, teach


class TestSkills(unittest.TestCase):
    def setUp(self):
        self.demo=(ROOT/'Evidence/demonstration.log').read_text()
        self.replay=(ROOT/'Evidence/replay.log').read_text()
        self.db=sqlite3.connect(':memory:')
        initialise(self.db)
        self.addCleanup(self.db.close)

    def test_transfer(self):
        teach(self.db,'pair',self.demo)
        self.assertEqual(compare(load(self.db,'pair'),extract(self.replay)),
                         dict(delivered=2,changed_pickups=2,changed_arms=2))

    def test_reject_incomplete(self):
        for log in (self.demo.replace('LAB17 COMPLETE',''), self.demo+self.demo,
                    self.demo.replace('LAB11 GRASP','NO GRASP'),
                    self.demo.replace('error=0.000','error=1.000'),
                    (ROOT/'Evidence/sensor-stop.log').read_text()):
            with self.assertRaises(ValueError):
                teach(self.db,'bad',log)

    def test_wrong_order(self):
        demo=extract(self.demo)
        with self.assertRaises(ValueError):
            compare(demo,demo[::-1])

    def test_no_overwrite(self):
        teach(self.db,'pair',self.demo)
        with self.assertRaises(sqlite3.IntegrityError):
            teach(self.db,'pair',self.replay)
