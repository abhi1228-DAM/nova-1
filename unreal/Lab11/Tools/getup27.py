"""Select motor sequences in a simulation clone, then execute without state edits."""
import json
from pathlib import Path
import numpy as np
import mujoco as mj
from solve27 import servo,simulate
from floor27 import model,controls,REPORT

BASE=np.array(json.loads(Path(__file__).with_name('rise27.json').read_text()))


def roll(e):
    rng=np.random.default_rng(71)
    lo,hi=e.m.jnt_range[e.m.actuator_trnid[:,0]].T
    x=rng.uniform(lo,hi,(64,4,18))
    x[:,:,16:]=0
    acts=np.pad(x.repeat(60,axis=1),((0,0),(0,480),(0,0)))
    s=simulate(e,acts)
    q=s[:,-1,4:8]
    vertical=2*(q[:,1]*q[:,3]-q[:,0]*q[:,2])
    effort=np.mean(x**2,axis=(1,2))
    return acts[np.argmin(vertical+.1*effort)]


def select(e,seed=2700):
    rng=np.random.default_rng(seed)
    lo,hi=e.m.jnt_range[e.m.actuator_trnid[[0,1,2,12,13],0]].T
    best=-np.inf
    mean=BASE.copy()
    for iteration in range(4):
        x=np.clip(rng.normal(mean,.055*(iteration+1),(32,8,5)),lo,hi)
        x[0]=mean
        acts=controls(x)
        if e.m.nu == 19:
            acts=np.pad(acts,((0,0),(0,0),(0,1)))
        s=simulate(e,acts)
        z=s[:,-200:,3]
        up=1-2*(s[:,-200:,5]**2+s[:,-200:,6]**2)
        speed=np.linalg.norm(s[:,-100:,1+e.m.nq:7+e.m.nq],axis=2).max(1)
        score=z.min(1)+up.min(1)-.12*speed-.15*np.maximum(0,s[:,:,3].max(1)-1.)
        if e.m.nu == 19:
            # Prefer standing near the walking corridor, facing the bench.
            px,py=s[:,-1,1:3].T
            w,a,b,c=s[:,-1,4:8].T
            yaw=np.arctan2(2*(w*c+a*b),1-2*(b*b+c*c))
            score-=np.hypot(px,py+.55*yaw)+.25*np.abs(yaw)
        i=score.argmax()
        if score[i]>best:
            best=score[i]
            mean=x[i].copy()
        if best>(1.76 if e.m.nu==19 else 1.78):
            break
    return np.pad(controls(mean[None])[0],((0,0),(0,e.m.nu-18)))


def attempt(seed,side=False,trace=None,factory=model):
    e=factory(seed,side)
    m,d=servo(e),e.d
    initial=float(d.qpos[2])
    if initial>.35 or d.xmat[1,8]>.5:
        raise ValueError('Start is not on the ground')
    limits=m.actuator_forcerange
    samples=[]
    def execute(seq):
        for ref in seq:
            if np.any(d.xfrc_applied) or np.any(d.qfrc_applied):
                raise ValueError('Unexpected assistance')
            d.ctrl[:]=ref
            mj.mj_step(m,d)
            if np.any(d.actuator_force<limits[:,0]-1e-6) or np.any(d.actuator_force>limits[:,1]+1e-6):
                raise ValueError('Motor limit exceeded')
            samples.append((d.qpos[2],d.xmat[1,8],np.linalg.norm(d.qvel[:6])))
            if trace is not None and len(samples)%5==0:
                trace.append((np.column_stack((d.xpos[1:],d.xquat[1:])),float(np.degrees(np.arccos(np.clip(d.xmat[1,8],-1,1))))))
    if abs(d.xmat[1,7])>.7:
        execute(roll(e))
    execute(select(e))
    execute(np.zeros((500,18)))
    tail=np.array(samples[-250:])
    ok=tail[:,0].min()>.76 and tail[:,1].min()>np.cos(np.deg2rad(5)) and tail[:,2].max()<.1
    return dict(seed=seed,side=side,initial=initial,final=float(d.qpos[2]),peak=float(max(r[0] for r in samples)),
                min_up=float(tail[:,1].min()),max_speed=float(tail[:,2].max()),passed=bool(ok))


if __name__=='__main__':
    rows=[]
    for side in [0,1,-1]:
        for seed in range(45000,45020):
            r=attempt(seed,side)
            rows.append(r)
            print(seed,side,r['passed'],flush=True)
    (REPORT/'floor27.json').write_text(json.dumps(rows,indent=2))
