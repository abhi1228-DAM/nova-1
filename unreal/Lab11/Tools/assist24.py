"""Isolated simulated training rig for assisted resets after a fall."""
import json
import numpy as np
import mujoco as mj
from body24 import Body,policy,run,MODEL,REPORT


def assist(e,actor):
    d=e.d
    # Enable floor contacts on trunk, head and leg links for the fall.
    e.m.geom_contype[1:]=1
    e.m.geom_conaffinity[1:]=1
    e.m.body_contype[1:]=1
    e.m.body_conaffinity[1:]=1
    # Filter robot self contacts with separate floor and body masks.
    e.m.geom_conaffinity[1:]=2
    e.m.body_conaffinity[1:]=2
    e.m.geom_contype[0]=2
    e.m.body_contype[0]=2
    for _ in range(120):
        e.drive(np.zeros(12),0)
        if d.qpos[2]<.35 and d.xmat[1,8]<.5:
            break
    else:
        return dict(detected=False)
    height=float(d.qpos[2])
    anchor=d.qpos[:3].copy()
    gravity=e.m.body_mass.sum()*9.81
    tail=[]
    for i in range(340):
        # Simulated overhead support. Ramp up height, lower, then release.
        gain=np.clip((220-i)/60,0,1)
        target=anchor.copy()
        target[2]=height+(.88-height)*min(i/100,1)-.07*np.clip((i-125)/35,0,1)
        error=target-d.qpos[:3]
        wrench=np.clip(900*error-220*d.qvel[:3]+[0,0,gravity],-320,320)
        q=d.qpos[3:7]
        torque=np.clip(-230*np.sign(q[0])*q[1:]-30*d.qvel[3:6],-90,90)
        ref=np.zeros(12)
        if i>=160:
            ref[:8]=np.tile(actor(e.obs())*[.04,.03,.05,.04],2)
        d.qfrc_applied[:6]=gain*np.r_[wrench,torque]
        e.drive(ref,0)
        if i>=290:
            tail.append(bool(d.xmat[1,8]>np.cos(np.deg2rad(5)) and d.qpos[2]>.76))
    return dict(detected=True,low_m=height,final_m=float(d.qpos[2]),
                released=bool(not np.any(d.qfrc_applied)),upright=all(tail))


if __name__=='__main__':
    a=policy(33)
    rows=[]
    for seed in range(30000,30020):
        e=Body()
        r=run(e,a,seed,json.loads(MODEL.read_text())['actions']+[True])
        if r['status']==-1:
            rows.append(dict(seed=seed,**assist(e,a)))
    (REPORT/'assist24.json').write_text(json.dumps(rows,indent=2))
    print(len(rows),sum(r.get('upright',False) for r in rows))
