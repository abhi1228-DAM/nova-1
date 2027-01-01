"""One producer per editor. Unreal consumes one pose before physics advances."""
import fcntl
import json
from pathlib import Path
import sys
import time
import mujoco as mj
import numpy as np
from mission29 import Mission, COMMAND, REPORT


class Restart(Exception):
    pass


def controls(text):
    force, drop, reset = map(int, text.split())
    if force not in (0, 20, 35) or drop not in (0, 1) or reset not in (0, 1):
        raise ValueError('Invalid editor controls')
    return force, bool(drop), bool(reset)


class Stream:
    def __init__(self, folder):
        self.path = folder / 'live40.bin'
        self.deadline = 0.0
        self.lock = self.path.with_suffix('.lock').open('a')
        fcntl.flock(self.lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        self.path.unlink(missing_ok=True)
        self.cmd = self.path.with_suffix('.bin.cmd')
        self.cmd.unlink(missing_ok=True)

    def send(self, row):
        data = np.asarray(row, dtype='<f8')
        if data.shape != (getattr(self,"width",104),) or not np.isfinite(data).all():
            raise ValueError('Invalid pose')
        tmp = self.path.with_suffix('.tmp')
        start = time.monotonic()
        tmp.write_bytes(data.tobytes())
        tmp.replace(self.path)
        while self.path.exists():
            if time.monotonic() - start > 600:
                raise TimeoutError('Editor idle for ten minutes')
            time.sleep(.001 if time.monotonic()-start<.04 else .006)
        result = controls(self.cmd.read_text())
        # Pace against the next simulation deadline, retaining a single
        # in-flight pose. Never accumulate a backlog across pauses or planning.
        now = time.monotonic()
        self.deadline = max(self.deadline + .02, start, now - .02)
        time.sleep(max(0., self.deadline - now))
        return result


class Interactive(Mission):
    settings = (35, True)
    applied = None
    stream = None

    def disturbance(self, fault):
        self.applied = self.settings
        return self.applied

    def publish(self, row):
        force, drop, reset = self.stream.send(row)
        self.settings = force, drop
        if reset:
            raise Restart

    def tick(self, legs=None, force=0):
        super().tick(legs, force)
        # Candidate rollouts have saving disabled. Never stream speculative poses.
        if self.saving and self.stream and self.stage != 30:
            self.publish(self.frames[-1])


def run(folder, factory=Interactive, seed=62000):
    folder.mkdir(exist_ok=True)
    e = factory()
    e.stream = Stream(folder)
    with mj.Renderer(e.m, height=320, width=320) as cam:
        while True:
            e.applied = None
            try:
                r = e.trial(cam, seed, COMMAND, save=True)
                if hasattr(e, 'floor'):
                    r['floor'] = e.floor
                r['applied'] = e.applied
                print(json.dumps(r), flush=True)
                if not e.frames:
                    raise RuntimeError(r['result'])
                e.publish(e.frames[-1])
                time.sleep(2)
            except Restart:
                print('Operator reset', seed, flush=True)
            seed += 1


if __name__ == '__main__':
    run(Path(sys.argv[1]) if len(sys.argv) > 1 else REPORT)
