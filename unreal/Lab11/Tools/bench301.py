"""Score fixed challenge missions separately from the live Unreal run."""
import json
import sys
import time
import numpy as np
import mujoco as mj
from unified import Unified, COMMAND, REPORT, score

REGRESSION = [77005,77006,77012,77018]


def run(index=0, workers=1):
    robot = Unified()
    rows = []
    with mj.Renderer(robot.m,height=320,width=320) as cam:
        for seed in (REGRESSION+list(range(91000,91100)))[index::workers]:
            started = time.monotonic()
            r = robot.trial(cam,seed,COMMAND,save=True)
            n = robot.floor.get('resume_tick',0)
            x = np.asarray(robot.frames)
            passed = bool(n and robot.floor['stable_steps']>=250 and
                          np.array_equal(x[:,1],np.arange(1,len(x)+1)) and
                          np.count_nonzero(x[:n,2]==190)==6 and
                          abs(r['sim_seconds']-.02*len(x))<1e-6 and
                          score(dict(r,ticks=len(x)-n),x[n:],35,True))
            rows.append(dict(r,floor=robot.floor,passed=passed))
            print(seed, r['result'], passed, round(time.monotonic()-started,2),flush=True)
            (REPORT/f'bench301-{index}.json').write_text(json.dumps(rows,indent=2))


if __name__=='__main__':
    REPORT.mkdir(exist_ok=True)
    run(*map(int,sys.argv[1:]))
