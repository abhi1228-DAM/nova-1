"""Test contact dynamics with a synthetic overhead camera. No Unreal renderer here."""
import itertools
import json
import unittest
import numpy as np
from cell19 import Cell, detect, REPORT


def render(packet):
    image=np.zeros((512,512,3),dtype=np.uint8)
    rows,cols=np.ogrid[:512,:512]
    for j,(x,y,*_) in enumerate(packet[8:].reshape(3,7)):
        a=rows-255.5+(x-25)*8
        b=cols-255.5-y*8
        mask=(a*a+b*b<=32**2) if j else (abs(a)<=32)&(abs(b)<=32)
        image[mask,[0,2,1][j]]=210
    return image


def trial(order):
    stats=dict(steps=0,grasp_frames=0,max_reach_cm=0.,layout=order)
    def send(packet):
        stats['steps']+=1
        if packet[1] in (3,4,5):
            if packet[7]!=1:
                raise AssertionError('Lost grip')
            stats['grasp_frames']+=1
        x,y,z=packet[3:6]
        reach=float(np.linalg.norm([x,y-25*packet[2],z+15-152]))
        stats['max_reach_cm']=max(stats['max_reach_cm'],reach)
        if packet[1]==0:
            return render(packet)
    cell=Cell(send,order)
    stats['trace']=cell.run()
    stats['actual_error_mm']=[float(1000*np.linalg.norm(cell.d.xpos[j+1]-[.32 if j!=2 else .18,(1-order.index(j))*.14,1.17])) for j in range(3)]
    return stats


class Workcell(unittest.TestCase):
    def test_all_layouts(self):
        for order in itertools.permutations(range(3)):
            with self.subTest(order=order):
                out=trial(order)
                self.assertLess(out['max_reach_cm'],48)
                self.assertEqual(out['grasp_frames'],220)
                self.assertLess(max(out['actual_error_mm']),5)

    def test_blank(self):
        with self.assertRaises(ValueError):
            detect(np.zeros((512,512,3),np.uint8))

    def test_wrong_shape(self):
        def fake(p):
            if p[1]==0:
                im=render(p)
                im[:,:,[0,2]]=im[:,:,[2,0]]
                return im
        with self.assertRaisesRegex(ValueError,'silhouette'):
            Cell(fake,[0,1,2]).run()

    def test_no_grasp(self):
        c=Cell(lambda p:None,[0,1,2])
        c.item=0
        with self.assertRaisesRegex(ValueError,'contact'):
            c.emit(3)


if __name__=='__main__':
    REPORT.mkdir(exist_ok=True)
    (REPORT/'contact19.json').write_text(json.dumps([trial(o) for o in itertools.permutations(range(3))],indent=2))
    unittest.main()
