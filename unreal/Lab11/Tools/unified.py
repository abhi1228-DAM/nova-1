"""Fall during an active mission, get up, re-observe and finish in one state."""
import json
import copy
import numpy as np
import mujoco as mj
from getup27 import select, servo
from mission29 import Mission, COMMAND, REPORT, Stop
from live40 import Interactive
from validate40 import score


class Unified(Interactive):
    settle_budget = 260
    release_height = .025

    def reset(self, **kw):
        super().reset(**kw)
        for leg in (0, 4):
            ids = self.m.actuator_trnid[leg:leg+3, 0]
            self.m.jnt_range[ids] = [[-2.35,.9],[-.04,2.65],[-1.35,.8]]
        self.m.geom_contype[3:] = self.m.body_contype[1:] = 1
        self.m.geom_conaffinity[3:] = self.m.body_conaffinity[1:] = 3
        self.d.qpos[0] = -.95
        mj.mj_forward(self.m, self.d)
        self.floor = {}
        self.substeps = 0

    def step_motor(self, m, ref, force=0):
        d = self.d
        if np.any(d.qfrc_applied) or np.any(d.xfrc_applied):
            raise Stop('unexpected assistance')
        d.ctrl[:] = ref
        d.xfrc_applied[1,0] = force
        mj.mj_step(m, d)
        d.xfrc_applied[1,0] = 0
        self.substeps += 1
        if not np.isfinite(d.qpos).all() or np.any(np.abs(d.actuator_force)>m.actuator_forcerange[:,1]+1e-6):
            raise Stop('invalid dynamics')
        if self.substeps % 5 == 0:
            self.t += 1
            if self.saving:
                ids = [1,2,3,4,5,6,7,8,9,11,12,13,14,15]
                pose = np.column_stack((d.xpos[ids], d.xquat[ids]))
                tilt = np.degrees(np.arccos(np.clip(d.xmat[1,8],-1,1)))
                row = np.r_[self.seed,self.t,force,tilt,self.stage,0,pose.ravel()]
                self.frames.append(row)
                if self.stream:
                    self.publish(row)
        return d.qpos[2]>.76 and d.xmat[1,8]>np.cos(np.deg2rad(5)) and np.linalg.norm(d.qvel[:6])<.1

    def execute(self, cam, target, fault):
        initial = self.observe(cam)
        self.mark(31)
        m, d = servo(self), self.d
        for i in range(550):
            self.step_motor(m, 0, 190 if i<30 else 0)
        self.floor = dict(height=float(d.qpos[2]), up=float(d.xmat[1,8]))
        if d.qpos[2]>.35 or d.xmat[1,8]>.5:
            raise Stop('floor not reached')
        self.mark(32)
        # Search on isolated physics copies. Execute only the selected rise.
        for plan in (3001, 2700, 2811, 2812, *range(3004,3024)):
            refs = select(self, plan)
            preview = copy.copy(self)
            preview.d = copy.copy(d)
            preview.saving = False
            preview.events = []
            preview.floor = {}
            try:
                preview.rise(m, refs)
                preview.contacts = []
                preview.readings = []
                Mission.execute(preview,cam,target,fault)
                break
            except Stop:
                continue
        self.floor['plan'] = plan
        self.rise(m, refs)
        super().execute(cam,target,fault)

    def rise(self, m, refs):
        stable = 0
        for ref in refs:
            stable = stable+1 if self.step_motor(m,ref) else 0
        self.mark(33)
        for _ in range(1001):
            stable = stable+1 if self.step_motor(m,0) else 0
            if stable>=250 and self.substeps%5==0:
                break
        self.floor.update(stable_steps=stable, resume_tick=self.t)
        if stable<250 or self.substeps%5:
            raise Stop('unstable rise')


def benchmark():
    e = Unified()
    rows = []
    with mj.Renderer(e.m,height=320,width=320) as cam:
        for seed in range(77000,77030):
            r = e.trial(cam,seed,COMMAND,save=True)
            n = e.floor.get('resume_tick',0)
            x = np.asarray(e.frames)
            passed = bool(n and np.count_nonzero(x[:n,2])==6 and
                          abs(r['sim_seconds']-.02*len(x))<1e-6 and
                          score(dict(r,ticks=len(x)-n),x[n:],35,True))
            rows.append(dict(r,floor=e.floor,passed=passed))
            print(seed,r['result'],e.floor,passed,flush=True)
    (REPORT/'unified.json').write_text(json.dumps(rows,indent=2))


if __name__=='__main__':
    import sys
    if len(sys.argv)==2:
        from pathlib import Path
        from live40 import run
        run(Path(sys.argv[1]), Unified, 77000)
    else:
        benchmark()
