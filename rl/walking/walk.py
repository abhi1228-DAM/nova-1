"""Optimise a periodic gait on NOVA's free-base MuJoCo model."""
from pathlib import Path
from math import sin, cos, pi
import json
import numpy as np
import mujoco as mj

ROOT = Path(__file__).resolve().parent
M = mj.MjModel.from_xml_path(str(ROOT.parent/'biped'/'biped.xml'))
mass, inertia = M.body_mass[1], M.body_inertia[1].copy()
K = np.tile([520,550,500,300],2)
D = np.tile([24,20,18,12],2)
BASE = np.array([1.55,.09,.30,.05,.0,.0,0.,0.,0.,0.])
STD = np.array([.21,.05,.10,.04,.05,.03,.05,.03,.04,.04])

def rollout(p, seed=None, seconds=4, viewer=None):
    rng = np.random.default_rng(seed)
    scale, mu = (1.,.8) if seed is None else (rng.uniform(.9,1.1), rng.uniform(.6,1.))
    M.body_mass[1], M.body_inertia[1] = mass*scale, inertia*scale
    M.geom_friction[:,0] = mu
    d = mj.MjData(M)
    mj.mj_setConst(M,d)
    mj.mj_resetData(M,d)
    mj.mj_forward(M,d)
    freq, swing, lift, bend, lean, toe, roll, sway, phase, timing = p
    prev = d.xpos[[4,7]].copy()
    support = 0
    changes = 0
    slip = 0.
    last = [False,False]
    ref = np.zeros(8)
    for i in range(int(seconds*250)):
        if i%5==0:
            t = i*.004
            a = t*freq*2*pi
            ramp = min(1.,t/.4)
            for j,sign in enumerate([1,-1]):
                k = bend+lift*max(0.,sign*sin(a))
                h = swing*sign*cos(a)-.55*k+lean+sign*timing*sin(a)
                ref[4*j:4*j+4] = [h,k,-h-k+toe+phase*sign*cos(a),roll*sin(a)+sway*cos(a)]
            ref *= ramp
        d.ctrl[:] = K*(ref-d.qpos[7:])-D*d.qvel[6:]
        mj.mj_step(M,d)
        if i%5==4:
            if viewer:
                viewer(M,d)
            pos = d.xpos[[4,7]]
            contacts = d.contact.geom
            feet = [bool((contacts==g).any()) for g in (5,8)]
            for j in range(2):
                if feet[j] and last[j]:
                    slip += np.linalg.norm(pos[j,:2]-prev[j,:2])
            prev,last = pos,feet
            stance = int(feet[0])-int(feet[1])
            if stance and stance!=support:
                changes += int(support!=0)
                support=stance
            if d.qpos[2]<.62 or d.xmat[1,8]<.84 or abs(d.qpos[1])>.4:
                break
    x,y = d.qpos[:2]
    held = i+1==int(seconds*250) and d.qpos[2]>=.62 and d.xmat[1,8]>=.84 and abs(y)<=.4
    score = .6*d.time + x - abs(y) - .45*slip + .035*min(changes,12) + .4*held
    return dict(score=float(score),held=bool(held),x=float(x),y=float(y),switches=changes,contact_motion=float(slip))

def robust(p):
    scores = [rollout(p, s, 6)['score'] for s in (1,4,8,13)]
    return .5*min(scores)+.5*np.mean(scores)


def search():
    from multiprocessing import Pool
    rng = np.random.default_rng(42)
    mean, sd = BASE, STD
    best = -1e6
    winner = BASE
    with Pool(4) as pool:
        for g in range(18):
            batch = rng.normal(mean, sd, (48,len(mean)))
            batch[:,0] = np.clip(batch[:,0],1.,2.3)
            stats = pool.map(rollout,batch)
            rank = np.argsort([s['score'] for s in stats])[::-1]
            elite = batch[rank[:9]]
            mean, sd = elite.mean(0), np.maximum(elite.std(0),STD*.06)
            top = stats[rank[0]]
            print(g, top,flush=True)
            if top['score']>best:
                best=top['score']
                winner = elite[0]
        mean, sd = winner, STD*.14
        for g in range(10):
            batch = rng.normal(mean, sd, (32,len(mean)))
            batch[0] = winner
            scores = pool.map(robust,batch)
            elite = batch[np.argsort(scores)[::-1][:6]]
            winner = elite[0]
            print('robust',g,max(scores),flush=True)
            mean,sd = elite.mean(0),np.maximum(elite.std(0),STD*.015)
        (ROOT/'gait.json').write_text(json.dumps(winner.tolist(),indent=2)+'\n')
if __name__=='__main__':
    search()
