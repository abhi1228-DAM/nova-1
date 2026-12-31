"""Pair the unified challenge with identical seeds and no grip release."""
import json
import mujoco as mj
from unified import Unified, COMMAND, REPORT, score


def run():
    robot = Unified()
    robot.settings = (35, False)
    rows = []
    with mj.Renderer(robot.m,height=320,width=320) as cam:
        for seed in range(77000,77030):
            r = robot.trial(cam,seed,COMMAND,fault=False,save=True)
            n = robot.floor.get('resume_tick',0)
            passed = bool(n and score(dict(r,ticks=r['ticks']-n),robot.frames[n:],35,False))
            rows.append(dict(r,floor=robot.floor,passed=passed))
            print(seed,r['result'],passed,flush=True)
    (REPORT/'control30.json').write_text(json.dumps(rows,indent=2))


if __name__=='__main__':
    run()
