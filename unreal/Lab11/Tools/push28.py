"""Try alternative recovery timing in simulation before committing to a step."""
import copy
import json
import numpy as np
from push27 import loaded,policy,REPORT,plan


def control(e,actor):
    return np.r_[np.tile(actor(e.obs())*[.04,.03,.05,.04],2),np.zeros(4)]


def check(d):
    tilt=np.arccos(np.clip(d.xmat[1,8],-1,1))
    drift=np.linalg.norm(d.qpos[:2])
    if not np.isfinite(d.qpos).all() or tilt>.5 or d.qpos[2]<.64 or drift>.45:
        return -1
    return int(tilt<np.deg2rad(5) and drift<.1)


def predict(env,actor,variant):
    e=copy.copy(env)
    e.d=copy.copy(env.d)
    e.d.xfrc_applied[:]=0
    commands=[]
    stable=True
    start=e.t
    queue=[]
    while e.t<200:
        age=e.t-start
        if age==0:
            queue=list(plan(e,variant=variant))
        if age in (26,52) and np.linalg.norm(e.d.qpos[:2])>(.065 if age==26 else .055):
            queue=list(plan(e,True,actor,late=age==52,variant=variant))
        ref=queue.pop(0) if queue else control(e,actor)
        commands.append(ref)
        e.drive(ref,0)
        result=check(e.d)
        if result<0:
            return -1,commands
        if e.t>150 and not result:
            stable=False
    return 1 if stable else 2,commands


def trial(e,actor,seed,duration):
    e.reset(seed=seed)
    since=None
    previous=e.d.qvel[:2].copy()
    schedule=[]
    stable=True
    chosen=None
    for t in range(200):
        if since is None and np.linalg.norm(e.d.qvel[:2]-previous)>.04:
            since=t
        previous=e.d.qvel[:2].copy()
        if since is not None and t==since+6:
            best=-1
            for variant in range(4):
                status,seq=predict(e,actor,variant)
                rank={1:2,2:1,-1:0}[status]
                if rank>best:
                    best,chosen,schedule=rank,variant,seq
                if rank==2:
                    break
        e.drive(schedule.pop(0) if schedule else control(e,actor),e.force if 50<=t<50+duration else 0)
        result=check(e.d)
        if result<0:
            return -1,chosen
        if t>=150 and result!=1:
            stable=False
    return 1 if stable else 2,chosen


if __name__=='__main__':
    actor=policy(33)
    for start in [34000,46000]:
        rows=[]
        for seed in range(start,start+100):
            n=int(np.random.default_rng(seed+5000).integers(3,8))
            row=dict(seed=seed,duration=n)
            for name,kg in [('adaptive',0),('loaded',.25)]:
                e=loaded(kg)
                status,variant=trial(e,actor,seed,n)
                row[name]=dict(status=status,variant=variant,force=round(float(np.linalg.norm(e.force)),3))
            rows.append(row)
            if len(rows)%10==0:
                print(start,len(rows),[sum(r[k]['status']==1 for r in rows) for k in ('adaptive','loaded')],flush=True)
        (REPORT/f'push28-{start}.json').write_text(json.dumps(rows,indent=2))
