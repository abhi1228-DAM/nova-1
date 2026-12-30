"""Motor-only floor recovery research. No external wrench or pose reset."""
import json
import numpy as np
import mujoco as mj
from mujoco import rollout
from autonomy25 import Autonomous,load_actor,run,policy,REPORT


def fallen(seed):
    e=Autonomous()
    e.planning=True
    m=e.m
    m.geom_contype[1:]=m.body_contype[1:]=1
    m.geom_conaffinity[1:]=m.body_conaffinity[1:]=2
    m.geom_contype[0]=m.body_contype[0]=2
    r=run(e,policy(33),seed,load_actor())
    if r['status']!=-1:
        return None
    for _ in range(125):
        e.drive(np.zeros(12),0)
    if e.d.qpos[2]>.35 or e.d.xmat[1,8]>.5:
        return None
    return e


def search(e):
    m=e.m
    # Equivalent position servos with the original torque caps.
    limits=m.actuator_ctrlrange.copy()
    m.actuator_ctrllimited[:]=False
    m.actuator_forcelimited[:]=True
    m.actuator_forcerange[:]=limits
    m.actuator_gainprm[:,0]=e.kp
    m.actuator_biastype[:]=mj.mjtBias.mjBIAS_AFFINE
    m.actuator_biasprm[:,1]=-e.kp
    m.actuator_biasprm[:,2]=-e.kd
    state=np.empty(mj.mj_stateSize(m,mj.mjtState.mjSTATE_FULLPHYSICS))
    mj.mj_getState(m,e.d,state,mj.mjtState.mjSTATE_FULLPHYSICS)
    rng=np.random.default_rng(25)
    data=[mj.MjData(m) for _ in range(3)]
    mean=np.zeros((9,12))
    lo,hi=m.jnt_range[m.actuator_trnid[:,0]].T
    std=np.tile((hi-lo)*.38,(9,1))
    best=-np.inf
    for gen in range(50):
        x=np.clip(rng.normal(mean,std,(72,9,12)),lo,hi)
        if gen:
            x[0]=winner
        controls=np.concatenate((x.repeat(40,axis=1),np.zeros((72,150,12))),axis=1)
        s,_=rollout.rollout(m,data,state,controls,persistent_pool=True)
        z=s[:,:,3]
        up=1-2*(s[:,:,5]**2+s[:,:,6]**2)
        utility=z+.32*up
        scores=utility[:,-100:].mean(1)+.35*utility[:,240:360].mean(1)+.2*utility.max(1)
        top=np.argsort(scores)[-10:]
        if scores[top[-1]]>best:
            winner=x[top[-1]].copy()
            best=scores[top[-1]]
            print(gen,best,z[top[-1],-1],up[top[-1],-1],flush=True)
            (REPORT/'candidate25.json').write_text(json.dumps(winner.tolist()))
        mean=.25*mean+.75*x[top].mean(0)
        std=np.maximum(.04,.35*std+.65*x[top].std(0))


if __name__=='__main__':
    for seed in range(30000,30020):
        e=fallen(seed)
        if e is not None:
            print('seed',seed,e.d.qpos[:7],flush=True)
            search(e)
            break
