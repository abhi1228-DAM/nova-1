"""Fresh paired seeds and a separate outcome check on the recorded state."""
import json
import numpy as np
import mujoco as mj
from live40 import Interactive, REPORT, COMMAND


def score(r, frames, force, drop):
    x = np.asarray(frames)
    c = [pair[1:] for pair in r['contacts']]
    expected = [[True, True]]*2 + ([[False, False]] + [[True, True]]*2 if drop else [[True, True]])
    if not len(x) or x.shape != (r['ticks'], 104) or not np.isfinite(x).all():
        return False
    return bool(r['result'] == 'complete' and c == expected
                and np.all(np.diff(x[:, 1]) == 1)
                and np.count_nonzero(x[:, 2]) == (5 if force else 0)
                and np.max(x[:, 2]) == force
                and np.max(x[:, 3]) <= 28
                and np.linalg.norm(x[-1, 97:100] - [.92, .215, .9]) <= .05
                and np.linalg.norm(np.array(r['readings'][-1]) - [.92, .215, .9]) <= .05
                and x[-1, 5] == 1)


def validate():
    e = Interactive()
    rows = []
    with mj.Renderer(e.m, height=320, width=320) as cam:
        for force in (0, 20, 35):
            for drop in (False, True):
                e.settings = force, drop
                for seed in range(73000, 73020):
                    r = e.trial(cam, seed, COMMAND, save=True)
                    rows.append(dict(seed=seed, force=force, drop=drop, result=r['result'],
                                     passed=score(r, e.frames, force, drop), ticks=r['ticks'],
                                     position=r['position'], tilt=r['max_tilt']))
                print(force, drop, sum(x['passed'] for x in rows[-20:]), flush=True)
    (REPORT/'validation40.json').write_text(json.dumps(rows, indent=2))


if __name__ == '__main__':
    validate()
