"""Symmetric shoulder press and deep squat on the experimental long-travel model."""
import numpy as np
import json
from pathlib import Path
from rise26 import prone,REPORT
from solve27 import simulate


def model(seed=40000,side=False):
    e=prone(seed,side)
    # Increase travel only on this experimental variant, preserving torque limits.
    for leg in (0,4):
        ids=e.m.actuator_trnid[leg:leg+3,0]
        e.m.jnt_range[ids]=[[-2.35,.9],[-.04,2.65],[-1.35,.8]]
    return e


def controls(x):
    out=np.zeros((*x.shape[:2],18))
    for j in (0,4):
        out[:,:,j:j+3]=x[:,:,:3]
    out[:,:,12:14]=out[:,:,14:16]=x[:,:,3:]
    return np.pad(out.repeat(48,axis=1),((0,0),(0,550),(0,0)))


def search(e):
    rng=np.random.default_rng(27)
    mean=np.array(json.loads(Path(__file__).with_name('rise27.json').read_text()))
    std=np.full_like(mean,.13)
    lo,hi=e.m.jnt_range[e.m.actuator_trnid[[0,1,2,12,13],0]].T
    best=-np.inf
    winner=mean
    for gen in range(42):
        x=np.clip(rng.normal(mean,std,(48,len(mean),5)),lo,hi)
        x[0]=winner
        s=simulate(e,controls(x))
        z=s[:,:,3]
        up=1-2*(s[:,:,5]**2+s[:,:,6]**2)
        value=z+.35*up
        scores=value[:,-250:].mean(1)+.35*value[:,120:384].mean(1)-.15*np.maximum(0,z.max(1)-.9)-.1*np.linalg.norm(s[:,-1,33:39],axis=1)
        top=np.argsort(scores)[-8:]
        i=top[-1]
        if scores[i]>best:
            best=scores[i]
            winner=x[i].copy()
            print(gen,round(best,3),round(z[i,-1],3),round(up[i,-1],3),round(z[i].max(),3),flush=True)
            (REPORT/'rise27.json').write_text(json.dumps(winner.tolist(),indent=2))
        mean=.2*mean+.8*x[top].mean(0)
        std=np.maximum(.012,.45*std+.55*x[top].std(0))


if __name__=='__main__':
    search(model())
