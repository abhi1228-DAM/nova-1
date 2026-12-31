import tempfile
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import mujoco as mj
import numpy as np
from live40 import Interactive, Restart, Stream, controls, COMMAND
from validate40 import score


class LiveTests(unittest.TestCase):
    def test_commands(self):
        for text in ['99 1 0', '20 2 0', '0 0 5', '', '35 0']:
            with self.assertRaises(ValueError):
                controls(text)

    def test_backpressure(self):
        with tempfile.TemporaryDirectory() as folder, ThreadPoolExecutor(1) as pool:
            s = Stream(Path(folder))
            self.addCleanup(s.lock.close)
            for data in [np.zeros(103), np.full(104, np.nan)]:
                with self.assertRaises(ValueError):
                    s.send(data)
            task = pool.submit(s.send, np.arange(104))
            for _ in range(200):
                if s.path.exists():
                    break
                time.sleep(.005)
            time.sleep(.04)
            blocked = not task.done()
            s.cmd.write_text('20 0 1')
            s.path.unlink()
            self.assertTrue(blocked)
            self.assertEqual(task.result(timeout=1), (20, False, True))

    def test_live_change(self):
        class Editor:
            def send(self, row):
                return (20, False, False) if row[1] >= 400 else (35, True, False)
        e = Interactive()
        e.stream = Editor()
        with mj.Renderer(e.m, height=320, width=320) as cam:
            r = e.trial(cam, 62000, COMMAND, save=True)
            self.assertTrue(score(r, e.frames, 20, False))
            self.assertFalse(score(r, e.frames, 35, True))
            e.stream.send = lambda row: (0, False, True)
            with self.assertRaises(Restart):
                e.trial(cam, 62001, COMMAND, save=True)
            self.assertEqual(e.t, 1)

    def test_editor_proof(self):
        from check40 import match
        row = '{"seed":1,"result":"complete","ticks":986,"applied":[35,true]}'
        log = ('NOVA40 seed 1 tick 1 force 0 result 0\n'
               'NOVA40 seed 1 tick 500 force 35 result 0\n'
               'NOVA40 seed 1 tick 986 force 0 result 1')
        self.assertEqual(match(row, log)['controller']['seed'], 1)
        for invalid in (log[:-1], log.replace('35', '20'), log.replace('986', '900')):
            with self.assertRaises(ValueError):
                match(row, invalid)
