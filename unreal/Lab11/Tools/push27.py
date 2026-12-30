from bench25 import loaded,policy,load_actor,run,REPORT,json,np
from solve27 import plan


def trial(e,actor,seed,duration,trace=None):
    e.reset(seed=seed)
    prev=e.d.qvel[:2].copy()
    history=[]
    schedule=[]
    since=0
    for t in range(200):
        d=e.d
        dv=np.linalg.norm(d.qvel[:2]-prev)
        prev=d.qvel[:2].copy()
        if not since and dv>.04:
            since=t
        if since and t==since+6:
            schedule=list(plan(e))
        if since and t==since+32 and np.linalg.norm(d.qpos[:2])>.065:
            schedule=list(plan(e,True,actor))
        if since and t==since+58 and np.linalg.norm(d.qpos[:2])>.055:
            schedule=list(plan(e,True,actor,late=True))
        ref=schedule.pop(0) if schedule else np.r_[np.tile(actor(e.obs())*[.04,.03,.05,.04],2),np.zeros(4)]
        e.drive(ref,e.force if 50<=t<50+duration else 0)
        tilt=np.arccos(np.clip(d.xmat[1,8],-1,1))
        drift=np.linalg.norm(d.qpos[:2])
        history.append((tilt,drift))
        if trace is not None:
            trace.append((np.column_stack((d.xpos[1:],d.xquat[1:])),float(np.degrees(tilt)),float(drift)))
        if tilt>.5 or d.qpos[2]<.64 or drift>.45:
            return -1
    return 1 if all(t<np.deg2rad(5) and r<.1 for t,r in history[-50:]) else 2


if __name__=='__main__':
    e=loaded(0)
    a=policy(33)
    rows=[]
    for seed in range(41000,41040):
        n=seed%5+3
        rows.append(trial(e,a,seed,n))
        if len(rows)%10==0:print(rows.count(1),rows.count(2),len(rows),flush=True)
