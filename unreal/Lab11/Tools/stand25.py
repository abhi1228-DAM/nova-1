"""Unassisted rise from a low two-foot crouch. Separate from prone recovery."""
import json
import mujoco as mj
import numpy as np
from autonomy25 import Autonomous,policy,REPORT


def crouch(seed):
    e=Autonomous()
    e.reset(seed=seed)
    d=e.d
    # Start the test in a folded stance with both soles on the ground.
    folded=np.tile([-.70,1.4,-.70,0.],2)
    d.qpos[e.idx[:8]]=folded
    d.qpos[2]=.08+.73*np.cos(.70)
    mj.mj_forward(e.m,d)
    initial=float(d.qpos[2])
    actor=policy(33)
    tail=[]
    for i in range(200):
        progress=min(1.,i/120)
        weight=progress**2*(3-2*progress)
        ref=folded*(1-weight)+weight*np.tile(actor(e.obs())*[.04,.03,.05,.04],2)
        e.drive(np.r_[ref,np.zeros(4)],0)
        if np.any(d.xfrc_applied) or np.any(d.qfrc_applied):
            raise ValueError('External assistance detected')
        if i>=150:
            tail.append(bool(d.qpos[2]>.76 and d.xmat[1,8]>np.cos(np.deg2rad(5)) and np.linalg.norm(d.qpos[:2])<.1))
    return dict(seed=seed,initial=initial,final=float(d.qpos[2]),upright=all(tail))


if __name__=='__main__':
    rows=[crouch(i) for i in range(35000,35020)]
    (REPORT/'crouch25.json').write_text(json.dumps(rows,indent=2))
    print(rows[0],sum(r['upright'] for r in rows))
