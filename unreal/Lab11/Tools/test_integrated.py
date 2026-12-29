import unittest
from benchmark15 import measure
from skills import ROOT, compare, extract

class Integrated(unittest.TestCase):
    def read(self,name):
        return (ROOT/'Evidence'/f'{name}15.log').read_text()

    def test_transfer(self):
        first,second=self.read('integrated'),self.read('reverse')
        self.assertEqual(measure(first),dict(deliveries=2,slots=[0,1],holds=2,recoveries=1,max_error_cm=0.))
        self.assertEqual(measure(second)['slots'],[1,2])
        self.assertEqual(compare(extract(first),extract(second)),dict(delivered=2,changed_pickups=2,changed_arms=1))

    def test_missing_checks(self):
        log=self.read('integrated')
        for event in ['LAB20 AGREEMENT','PPO STABLE','DUAL CONTACT','LAB17 RECOVERED','AEGIS HOLD','LAB16 RESUME','LAB17 COMPLETE']:
            with self.subTest(event=event),self.assertRaises(ValueError):
                measure(log.replace(event,'MISSING',1))

    def test_unstable(self):
        log=self.read('unstable')
        self.assertIn('ROBOFIX unstable ankle forecast',log)
        self.assertIn('LAB17 STOP 0',log)
        for event in ['LAB16 PLAN','LAB11 GRASP','LAB16 DELIVER']:
            self.assertNotIn(event,log)
