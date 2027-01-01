import unittest
from review40 import review, TABLE, FULL

def fixture(profile='tabletop'):
    joints=FULL if profile=='humanoid' else TABLE
    points=[dict(u=x,v=y,x_mm=2*x+4,y_mm=3*y-2) for x in range(3) for y in range(3)]
    samples=[dict(time_ms=20*i,positions=dict.fromkeys(joints,.1),predicted=dict.fromkeys(joints,.12),
                  estop=False,faults=[],current_a=.4,max_temp_c=29,grip=v,carrying=True,roll_deg=3,pitch_deg=4)
             for i,v in enumerate([True,False,False,True])]
    return dict(profile=profile,samples=samples,points=points,source='synthetic')

class Checks(unittest.TestCase):
    def test_both(self):
        for p in ['humanoid','tabletop']:
            out=review(fixture(p))
            self.assertFalse(out['actuation_enabled'])
            self.assertLess(out['calibration']['worst_leave_one_out_mm'],1e-8)
            self.assertEqual((1,1),(out['losses'],out['reacquisitions']))
            self.assertAlmostEqual(out['rmse_by_joint']['left_elbow'],.02)
            if p=='humanoid':self.assertEqual(out['max_tilt_deg'],5)
    def test_bad_samples(self):
        for field,value in [('estop',True),('faults',['jam']),('time_ms',210),('current_a',float('nan')),('predicted',{}),('grip',1)]:
            r=fixture();r['samples'][1][field]=value
            with self.assertRaises(ValueError):review(r)
    def test_geometry(self):
        r=fixture();r['points']*=2
        for p in r['points']:p['u']=1
        with self.assertRaises(ValueError):review(r)
    def test_incomplete_recovery(self):
        r=fixture();r['samples'][-1]['carrying']=False
        self.assertEqual(review(r)['unrecovered'],1)
