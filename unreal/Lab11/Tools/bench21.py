"""100 paired simulated approaches. Count preflight failures in both totals."""
import json
from pathlib import Path
import numpy as np
from walk21 import ROOT, Walker, trial, policy


def teacher(t,d):
    f,s,l,b,lean,toe,r,w,p,timing=params
    a=t*f*2*np.pi
    u,v=np.sin(a),np.cos(a)
    ref=[]
    for sign in (1,-1):
        k=b+l*max(0,sign*u)
        h=s*sign*v-.55*k+lean+sign*timing*u
        ref.extend([h,k,-h-k+toe+p*sign*v,r*u+w*v])
    out=np.array(ref)*min(1.,t/.4)
    out[2::4]+=np.clip(.25*d.xmat[1,2]+.09*(d.qvel[0]-.55),-.13,.13)
    out[3::4]+=np.clip(-.25*d.xmat[1,5]-.09*d.qvel[1],-.12,.12)
    return out


if __name__=='__main__':
    params=json.loads((ROOT.parent.parent/'rl/walking/gait.json').read_text())
    actor=policy(33)
    net=Walker()
    rows=[dict(seed=i,teacher=trial(i,actor,teacher),learned=trial(i,actor,net)) for i in range(21000,21100)]
    for name in ('teacher','learned'):
        print(name,sum(r[name] is not None for r in rows),sum(bool(r[name] and r[name]['arrived']) for r in rows))
    (ROOT/'Reports/bench21.json').write_text(json.dumps(rows,indent=2))
