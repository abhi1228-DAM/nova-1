import unittest
import json
from passive import audit, TABLE, FULL


class TestFeedback(unittest.TestCase):
    def test_profiles(self):
        for name, joints in [('tabletop',TABLE), ('humanoid',FULL)]:
            row = dict(time_ms=0, estop=False, faults=[], positions=dict.fromkeys(joints, 0.))
            first = json.dumps(row)
            def run(**kw):
                return audit([first,json.dumps({**row, 'time_ms':20, **kw})], name)
            self.assertFalse(run()['actuation_enabled'])
            for change in [dict(time_ms=0),dict(time_ms=101),dict(estop=True),
                           dict(faults=['stall']),dict(positions={}),
                           dict(positions=dict.fromkeys(joints,float('nan')))]:
                with self.assertRaises(ValueError):
                    run(**change)
