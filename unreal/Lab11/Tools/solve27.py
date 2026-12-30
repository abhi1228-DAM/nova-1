"""Batched shooting with the original motor limits."""
import copy
import numpy as np
import mujoco as mj
from mujoco import rollout


def servo(e):
    m=copy.copy(e.m)
    m.actuator_forcerange[:]=m.actuator_ctrlrange
    m.actuator_ctrllimited[:]=False
    m.actuator_forcelimited[:]=True
    m.actuator_gainprm[:,0]=e.kp
    m.actuator_biastype[:]=mj.mjtBias.mjBIAS_AFFINE
    m.actuator_biasprm[:,1]=-e.kp
    m.actuator_biasprm[:,2]=-e.kd
    return m


def simulate(e,targets):
    m=servo(e)
    state=np.empty(mj.mj_stateSize(m,mj.mjtState.mjSTATE_FULLPHYSICS))
    mj.mj_getState(m,e.d,state,mj.mjtState.mjSTATE_FULLPHYSICS)
    data=[mj.MjData(m) for _ in range(3)]
    return rollout.rollout(m,data,state,targets,persistent_pool=True)[0]


def candidates(v,count=64):
    rng=np.random.default_rng(271)
    refs=np.zeros((count,3,12))
    for i in range(1,count):
        side=i%2
        j=4*side
        x,y=np.clip(v*rng.uniform(.22,.65),-.45,.45)
        h=rng.uniform(.25,.9)
        refs[i,0,j:j+4]=[-h*.55-x,h,x-.45*h,-y*.5]
        refs[i,0,8+side]=y
        refs[i,1,j:j+4]=[-x,.08,x,-y]
        refs[i,1,8+side]=y
        refs[i,2]=refs[i,1]*rng.uniform(.1,.7)
    return refs


def objective(s):
    up=1-2*(s[:,:,5]**2+s[:,:,6]**2)
    tilt=np.arccos(np.clip(up,-1,1))
    drift=np.linalg.norm(s[:,:,1:3],axis=2)
    bad=(s[:,:,3]<.64)|(tilt>.5)|(drift>.45)
    error=tilt+drift+np.linalg.norm(s[:,:,20:22],axis=2)*.12
    return error[:,-25:].mean(1)+2*bad.any(1)+bad.mean(1)


def plan(e,correct=False,actor=None,late=False,variant=0):
    rng=np.random.default_rng(27+variant)
    actions=candidates(-2*e.d.qpos[:2] if correct else e.d.qvel[:2])
    if variant:
        actions[1:]*=[1.,.82,1.17,.68][variant]
    if correct:
        actions[1:,:,0:8]*=.72
    if late:
        actions*=.48
    lo,hi=e.m.jnt_range[e.m.actuator_trnid[:,0]].T
    scale=np.array([.18,.23,.18,.14]*2+[.18,.18,.4,.4])
    for k in range(4):
        timings=([30,45,55],[20,40,45],[20,25,50],[35,25,60])
        refs=np.repeat(actions,[15,25,35] if late else timings[variant],axis=1)
        targets=np.pad(refs,((0,0),(0,230),(0,0)))
        s=simulate(e,targets)
        scores=objective(s)
        if correct:
            scores+=3*np.linalg.norm(s[:,-100:,1:3],axis=2).max(1)
        best=np.argsort(scores)[:8]
        if scores[best[0]]<.055 or k==3:
            if not correct:
                return refs[best[0],::5]
            # Recheck finalists with the actual controller and integration method.
            options=[np.empty((0,12))]+[refs[i,::5] for i in best]
            minimum=np.inf
            for option in options:
                p=copy.copy(e)
                p.d=copy.copy(e.d)
                worst=0.
                for i in range(200-e.t):
                    ref=option[i] if i<len(option) else np.r_[np.tile(actor(p.obs())*[.04,.03,.05,.04],2),np.zeros(4)]
                    p.drive(ref,0)
                    tilt=np.arccos(np.clip(p.d.xmat[1,8],-1,1))
                    drift=np.linalg.norm(p.d.qpos[:2])
                    if tilt>.5 or drift>.45 or p.d.qpos[2]<.64:
                        worst=100.
                        break
                    if p.t>150:
                        worst=max(worst,tilt/np.deg2rad(5),drift/.10)
                if worst<1:
                    return option
                if worst<minimum:
                    minimum=worst
                    winner=option
            return winner
        winners=actions[best]
        actions=np.repeat(winners,8,axis=0)
        actions+=rng.normal(size=actions.shape)*scale*(.7**k)*(.4 if late else 1.)
        actions=np.clip(actions,lo,hi)
        actions[0]=winners[0]
