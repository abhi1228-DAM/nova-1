from pathlib import Path
import tempfile
import unittest
import numpy as np
from teach304 import learn, example, retarget, remember, recall, select


class DemonstrationTests(unittest.TestCase):
    def test_persistence(self):
        with tempfile.TemporaryDirectory() as directory:
            folder=Path(directory)
            a=remember(folder,example(0))
            b=remember(folder,example(1))
            self.assertEqual(recall(folder),(b,example(1)))
            select(folder,a)
            self.assertEqual(recall(folder),(a,example(0)))
            with self.assertRaises(ValueError):
                remember(folder,'0,0,0')
            with self.assertRaises(ValueError):
                select(folder,'../unsafe')
            self.assertEqual(recall(folder)[0],a)

    def test_reject(self):
        for text in ('',example()*2,example().replace(',0,1\n',',6,1\n'),
                     example().replace(',0,10\n',',0,9\n')):
            with self.assertRaises(ValueError):
                learn(text)

    def test_geometry(self):
        a=np.array([.9,.4,1.])
        b=np.array([.9,.2,.98])
        curves=learn(example())
        self.assertEqual(list(curves),[1,0])
        for i,curve in curves.items():
            np.testing.assert_allclose(retarget(curve,a,b,0),a)
            np.testing.assert_allclose(retarget(curve,a,b,1),b)
            self.assertAlmostEqual(retarget(curve,a,b,.5)[0],.905 if i else .895)
            self.assertAlmostEqual(retarget(curve,a+.02,b,.5)[0],
                                   retarget(curve,a,b,.5)[0]+.01)

    def test_panel_handoff_and_reload(self):
        from unittest.mock import patch
        import mujoco as mj
        from teach304 import Imitator, COMMAND
        class Sink:
            def send(self,row):
                return 35,False,False
        with tempfile.TemporaryDirectory() as tmp, patch('teach304.MEMORY',Path(tmp)/'tasks'):
            inbox=Path(tmp)/'teach304.csv'
            inbox.write_text(example(0))
            ids=[]
            for seed in (92000,92001):
                robot=Imitator()
                robot.stream=Sink()
                robot.stream.path=Path(tmp)/'live40.bin'
                with mj.Renderer(robot.m,height=320,width=320) as cam:
                    result=robot.trial(cam,seed,COMMAND,save=True)
                self.assertFalse(inbox.exists())
                self.assertTrue(result['skill'].isdecimal())
                self.assertEqual(result['order'],['red','green'])
                self.assertEqual(result['result'],'complete')
                self.assertEqual(len(result['tracking']),2)
                ids.append(result['skill'])
            self.assertEqual(ids[0],ids[1])
