"""Checkpoints for a body-relative arm exercise on the articulated model."""
import json
import numpy as np
import mujoco as mj
from contact27 import collidable
from getup27 import roll,select,servo,REPORT


class Session:
    def __init__(self,e,save=False):
        self.e=e
        self.m=servo(e)
        self.d=e.d
        self.events=[]
        self.frames=[] if save else None
        self.t=0
        self.checkpoint=0
        self.last=np.zeros(18)

    def event(self,label):
        self.events.append([self.t,label,self.checkpoint])

    def drive(self,ref,push=0.):
        d=self.d
        if np.any(d.qfrc_applied) or np.any(d.xfrc_applied):
            raise ValueError('External assistance')
        d.xfrc_applied[1,0]=push
        d.ctrl[:]=ref
        mj.mj_step(self.m,d)
        d.xfrc_applied[:]=0
        lo,hi=self.m.actuator_forcerange.T
        if not np.isfinite(d.qpos).all() or np.any(d.actuator_force<lo-1e-6) or np.any(d.actuator_force>hi+1e-6):
            raise ValueError('Invalid state or actuator overload')
        self.last=ref
        self.t+=1
        if self.frames is not None and self.t%5==0:
            self.frames.append(np.r_[self.t//5,push,np.degrees(np.arccos(np.clip(d.xmat[1,8],-1,1))),
                              self.checkpoint,np.column_stack((d.xpos[1:],d.xquat[1:])).ravel()])

    def stable(self):
        d=self.d
        return bool(d.qpos[2]>.76 and d.xmat[1,8]>np.cos(np.deg2rad(5)) and np.linalg.norm(d.qvel[:6])<.1)

    def recover(self):
        for seed in (2700,2811,2812):
            if self.d.qpos[2]>.35 or self.d.xmat[1,8]>.5:
                return False
            self.event('floor')
            if self.d.xmat[1,6]>-.85:
                for ref in roll(self.e):
                    self.drive(ref)
            for ref in select(self.e,seed):
                self.drive(ref)
            tail=[]
            for _ in range(500):
                self.drive(np.zeros(18))
                tail.append(self.stable())
            # A robot already on its feet may still be settling. Require the
            # same uninterrupted second of stability before allowing motion.
            if not all(tail[-250:]) and self.d.qpos[2]>.76:
                self.event('settling')
                for _ in range(500):
                    self.drive(np.zeros(18))
                    tail.append(self.stable())
                    if all(tail[-250:]):
                        break
            if all(tail[-250:]):
                self.event('stable')
                return True
        return False

    def task(self,interrupt=True):
        targets=[(-.7,-.5),(-1.2,-.35),(-.15,-.15)]
        injected=False
        while self.checkpoint<len(targets):
            if self.t>15000:
                self.event("timeout")
                return False
            self.event('reach')
            ref=np.zeros(18)
            ref[12:14]=targets[self.checkpoint]
            previous=self.last
            valid=0
            for i in range(500):
                push=0.
                if interrupt and self.checkpoint==1 and not injected and 75<=i<105:
                    push=190.
                    if i==75:
                        self.event('push')
                    if i==104:
                        injected=True
                alpha=min(1.,i/180)
                self.drive((1-alpha)*previous+alpha*ref,push)
                if self.d.xmat[1,8]<.80 or self.d.qpos[2]<.64:
                    self.event('pause')
                    for _ in range(550):
                        self.drive(np.zeros(18))
                    if not self.recover():
                        self.event('stop')
                        return False
                    self.event('resume')
                    break
                error=np.max(np.abs(self.d.qpos[self.e.idx[12:14]]-ref[12:14]))
                valid=valid+1 if error<.09 and self.stable() else 0
                if valid>=50:
                    self.event('confirmed')
                    self.checkpoint+=1
                    break
            else:
                self.event('timeout')
                return False
        return True


def mission(seed,interrupt=True,save=False):
    e=collidable(seed,0)
    e.reset(seed=seed)
    # Set the start pose once, before the exercise. Keep the unused cube clear.
    e.d.qpos[e.idx]=0
    e.d.qpos[25:28]=[0,3,.05]
    mj.mj_forward(e.m,e.d)
    session=Session(e,save)
    ok=session.task(interrupt)
    return dict(seed=seed,completed=ok,events=session.events,ticks=session.t),session.frames


if __name__=='__main__':
    for seed in range(47000,47003):
        print(mission(seed)[0],flush=True)
