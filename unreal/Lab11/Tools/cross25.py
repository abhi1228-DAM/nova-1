"""Time a crossing against a constant-velocity moving obstacle."""
import numpy as np
from stride24 import walk,Walker
from bench25 import loaded,load_actor,policy,run


def clear(y,vy):
    # Occupancy of the path around x=0.96 m, including early/late arrival.
    a,b=sorted((y+vy*1.0,y+vy*3.2))
    return a>.60 or b<-.60


def cross(e,actor,net,send=None,jam=False):
    if e.t!=200:
        raise ValueError('Expected completed balance phase')
    speed=0 if jam else .75
    origin=e.d.qpos[:2].copy()
    def obstacle():
        return (0 if jam else -1.50)+speed*(e.t-200)*.02
    for i in range(151):
        if clear(obstacle(),speed):
            break
        e.drive(np.r_[np.tile(actor(e.obs())*[.04,.03,.05,.04],2),np.zeros(4)],0)
        tilt=float(np.degrees(np.arccos(np.clip(e.d.xmat[1,8],-1,1))))
        drift=float(np.linalg.norm(e.d.qpos[:2]-origin))
        bad=tilt>5 or drift>.1 or i==150
        if send:
            send(e,tilt,drift,0,-1 if bad else 0,obstacle(),1)
        if bad:
            return dict(arrived=False,hold=i+1,blocked=True)
    delay=e.t-200
    closest=float('inf')
    def check(env,tilt,dist,force,status):
        nonlocal closest
        x,y=env.d.qpos[:2]
        closest=min(closest,float(np.hypot(x-.96,y-obstacle())))
        if send:
            send(env,tilt,dist,force,-1 if closest<.55 else status,obstacle(),2)
        if closest<.55:
            raise RuntimeError('Crossing clearance violated')
    result=walk(e,net,check)
    return dict(result,hold=delay,clearance=closest)


if __name__=='__main__':
    for seed,n in [(16000,5),(29094,7)]:
        e=loaded()
        a=policy(33)
        print(run(e,a,seed,load_actor(),n),cross(e,a,Walker()))
