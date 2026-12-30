"""Learn joint references from the existing gait and adaptive ankle teacher."""
import json
from pathlib import Path
import numpy as np
import mujoco as mj
from balance16 import ROOT, Biped, episode, policy

MODEL=Path(__file__).with_name('walker21.npz')
K=np.tile([520,550,500,300],2)
D=np.tile([24,20,18,12],2)


def train():
    freq,swing,lift,bend,lean,toe,roll,sway,phase,timing=json.loads(
        (ROOT.parent.parent/'rl/walking/gait.json').read_text())
    rng=np.random.default_rng(21)
    a=rng.uniform(-np.pi,np.pi,12000)
    u,v=np.sin(a),np.cos(a)
    h=rng.normal(size=(3,96))
    h[:2]*=4
    features=np.tanh(np.column_stack((u,v,np.ones_like(u)))@h)
    targets=[]
    for sign in (1,-1):
        knee=bend+lift*np.maximum(0,sign*u)
        hip=swing*sign*v-.55*knee+lean+sign*timing*u
        targets.extend([hip,knee,-hip-knee+toe+phase*sign*v,roll*u+sway*v])
    weights=np.linalg.lstsq(features,np.array(targets).T,rcond=1e-6)[0]
    states=rng.uniform(-.18,.18,(12000,4))
    corrections=np.c_[.25*states[:,0]+.09*states[:,2],-.25*states[:,1]-.09*states[:,3]]
    feedback=np.linalg.lstsq(states,corrections,rcond=None)[0]
    np.savez(MODEL,h=h,w=weights,f=feedback,hz=freq)


class Walker:
    def __init__(self):
        with np.load(MODEL,allow_pickle=False) as z:
            self.h,self.w,self.f,self.hz=[z[k] for k in ('h','w','f','hz')]

    def __call__(self,t,d):
        a=t*float(self.hz)*2*np.pi
        ref=np.tanh(np.array([np.sin(a),np.cos(a),1.])@self.h)@self.w
        ref*=min(1.,t/.4)
        correction=np.array([d.xmat[1,2],d.xmat[1,5],d.qvel[0]-.55,d.qvel[1]])@self.f
        ref.reshape(2,4)[:,2:]+=np.clip(correction,[-.13,-.12],[.13,.12])
        return ref


def walk(env,net,send=None):
    m,d=env.m,env.d
    switches=last=0
    x0=d.qpos[0]
    for i in range(200):
        ref=net(i*.02,d)
        for _ in range(5):
            d.ctrl[:]=K*(ref-d.qpos[7:])-D*d.qvel[6:]
            mj.mj_step(m,d)
        mj.mj_forward(m,d)
        feet=d.contact.geom
        stance=int(np.any(feet==5))-int(np.any(feet==8))
        if stance:
            switches+=int(last!=0 and last!=stance)
            last=stance
        x,y,z=d.qpos[:3]
        bad=not np.isfinite(d.qpos).all() or z<.62 or d.xmat[1,8]<.84 or abs(y)>.36
        reached=not bad and x>=1.91 and abs(y)<=.12 and switches>=8
        status=-1 if bad or (i==199 and not reached) or x>1.97 else int(reached)
        if send:
            poses=np.column_stack((d.xpos[1:],d.xquat[1:]))
            send(np.r_[i+1,x,y,status,poses.ravel()].astype('<f8'))
        if status:
            return dict(steps=i+1,forward_m=float(x-x0),x=float(x),y=float(y),switches=switches,arrived=status==1)


def trial(seed,actor,net):
    env=Biped()
    b=episode(env,seed,actor)
    return walk(env,net) if b['status']==1 else None


if __name__=='__main__':
    import sys
    if '--train' in sys.argv:
        train()
    net=Walker()
    actor=policy(33)
    print(trial(16000,actor,net))
