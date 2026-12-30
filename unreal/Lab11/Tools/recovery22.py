"""Counterfactual foot placement in the NOVA-1 simulator."""
import copy
import numpy as np
import mujoco as mj
from walk21 import K,D,Walker,episode,policy,Biped

def disturbance(seed):
    rng=np.random.default_rng(seed+90000)
    start=int(rng.integers(48,110))
    angle=rng.uniform(0,2*np.pi)
    return start,rng.uniform(20,55)*np.array([np.cos(angle),np.sin(angle)])

def advance(m,d,ref):
    for _ in range(5):
        d.ctrl[:]=K*(ref-d.qpos[7:])-D*d.qvel[6:]
        mj.mj_step(m,d)
    mj.mj_forward(m,d)

def state(d,switches):
    x,y,z=d.qpos[:3]
    if (not np.isfinite(d.qpos).all() or z<.62 or d.xmat[1,8]<.84 or
            abs(y)>.36 or x>1.97 or x<-.12):
        return -1
    return int(x>=1.91 and abs(y)<=.12 and switches>=8)

def support(d,last,switches):
    feet=d.contact.geom
    stance=int(np.any(feet==5))-int(np.any(feet==8))
    if stance:
        switches+=int(last!=0 and last!=stance)
        last=stance
    return last,switches

def command(net,d,i,start,plan):
    hip,roll,rate=plan
    age=max(0,i-start)
    blend=max(0.,min(1.,age/4,(24-age)/8))
    ref=net(.02*(i+rate*min(age,20)),d)
    if blend:
        leg=int(d.xpos[7,2]>d.xpos[4,2])
        ref[leg*4]+=blend*hip
        ref[leg*4+2]-=blend*hip
        ref[3::4]+=blend*roll
    return ref

def select(m,d,net,i,last,switches):
    # Evaluate open-loop changes from the observed pose with no future forces.
    trials=[(0.,0.,0.)]+[(h,r,k) for h in (-.08,0.,.08)
              for r in (-.1,0.,.1) for k in (-.18,.18)]
    best=float('inf')
    for plan in trials:
        sim=copy.copy(d)
        sim.xfrc_applied[:]=0
        prev,n=last,switches
        tilt=0.
        for j in range(i,200):
            advance(m,sim,command(net,sim,j,i,plan))
            prev,n=support(sim,prev,n)
            status=state(sim,n)
            tilt=max(tilt,1.-sim.xmat[1,8])
            if status:
                break
        x,y=sim.qpos[:2]
        cost=(0 if status==1 else 10 if status==0 else 100)+abs(1.92-x)+abs(y)+tilt+.1*sum(map(abs,plan))
        if cost<best:
            best,choice=cost,plan
    return choice


def approach(env,net,send=None,seed=16000,adaptive=True,duration=5):
    m,d=env.m,env.d
    start,force=disturbance(seed)
    last=n=0
    x0=float(d.qpos[0])
    plan=(0.,0.,0.)
    trigger=None
    ready=None
    peak=0.
    for i in range(200):
        if adaptive and ready==i:
            plan=select(m,d,net,i,last,n)
        ref=command(net,d,i,(ready if ready is not None else 200),plan)
        predicted=None
        if ready is None:
            predicted=copy.copy(d)
            predicted.xfrc_applied[:]=0
            advance(m,predicted,ref)
        d.xfrc_applied[1,:2]=force if start<=i<start+duration else 0.
        advance(m,d,ref)
        if predicted is not None:
            residual=np.linalg.norm(predicted.qvel[:2]-d.qvel[:2])
            if trigger is None and residual>.008:
                trigger=i
            elif trigger is not None and residual<.004:
                ready=i+1
        last,n=support(d,last,n)
        x,y=d.qpos[:2]
        peak=max(peak,float(np.degrees(np.arccos(np.clip(d.xmat[1,8],-1,1)))))
        status=state(d,n)
        if i==199 and not status:
            status=-1
        if send:
            poses=np.column_stack((d.xpos[1:],d.xquat[1:]))
            send(np.r_[i+1,x,y,status,poses.ravel(),
                       np.linalg.norm(d.xfrc_applied[1,:2]),*plan].astype('<f8'))
        if status:
            return dict(steps=i+1,forward_m=float(x-x0),x=float(x),y=float(y),switches=n,arrived=status==1,
                        force_N=force.tolist(),onset=start,detected=trigger,ready=ready,duration=duration,correction=list(plan),peak_deg=peak)

def paired(seed,duration=5):
    actor=policy(33)
    env=Biped()
    b=episode(env,seed,actor)
    if b['status']!=1:
        return dict(seed=seed,balance=False)
    net=Walker()
    initial=copy.copy(env.d)
    a=approach(env,net,seed=seed,adaptive=False,duration=duration)
    env.d=initial
    return dict(seed=seed,balance=True,baseline=a,adaptive=approach(env,net,seed=seed,duration=duration))

if __name__=='__main__':
    import json,sys
    results=[paired(i,int(sys.argv[3]) if len(sys.argv)>3 else 5) for i in range(int(sys.argv[1]),int(sys.argv[1])+int(sys.argv[2]))]
    print(json.dumps(results,indent=2))
