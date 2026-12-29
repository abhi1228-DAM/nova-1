"""Reactive walking on the V1.3 biped with the V1.4 gait."""
from pathlib import Path
from math import sin, cos, pi
import json
import numpy as np
import mujoco as mj

ROOT = Path(__file__).resolve().parent
XML = (ROOT.parent/'biped'/'biped.xml').read_text()
GAIT = json.loads((ROOT.parent/'walking'/'gait.json').read_text())
K = np.tile([520,550,500,300],2)
D = np.tile([24,20,18,12],2)


def scene(case,seed):
    rng = np.random.default_rng(seed)
    scale,mu = rng.uniform(.9,1.1), rng.uniform(.6,1.)
    extra = ''
    if case=='terrain':
        for i in range(4):
            h = rng.uniform(.004,.018)
            extra += f'<geom name="pad{i}" type="box" pos="{.95+.46*i} 0 {h/2}" size=".18 .8 {h/2}" contype="1" conaffinity="1" rgba=".16 .46 .52 1"/>'
    if case=='crossing':
        extra = '<body mocap="true" name="gate"><geom type="box" size=".10 .25 .7" rgba="1 .32 .04 1"/></body>'
    m = mj.MjModel.from_xml_string(XML.replace('</worldbody>',extra+'</worldbody>'))
    m.body_mass[1] *= scale
    m.body_inertia[1] *= scale
    m.geom_friction[:,0] = mu
    d = mj.MjData(m)
    mj.mj_setConst(m,d)
    mj.mj_resetData(m,d)
    mj.mj_forward(m,d)
    return m,d


def run(case,seed,adaptive=True,render=None,params=None, hold=.60):
    if case not in ('crossing','push','terrain'):
        raise ValueError(case)
    if params is None:
        params = (.25,.06,.25,.09,.02,0.) if case=="terrain" else (.82165,.39506,.08386,-.01745,0.,.01295)
    m,d = scene(case, seed)
    rng = np.random.default_rng(seed+100000)
    start = rng.uniform(1.1,1.6)
    theta = rng.uniform(0,2*pi)
    push = rng.uniform(18,45)*np.array([cos(theta),sin(theta)])
    freq,swing,lift,bend,lean,toe,roll,sway,phase,timing = GAIT
    ref = np.zeros(8)
    barrier = 1.8
    duration = 8 if case=='crossing' else 6 if case=='terrain' else 5
    stopped = resumed = collision = False
    min_gap = 100.
    waiting = 0
    longest = 0
    trace = []
    factor = 1.
    for i in range(duration*250):
        t = i*.004
        if case=='crossing':
            elapsed = t-start
            y = min(1.2,max(0.,1.2-elapsed*1.1)) - min(1.2,max(0.,elapsed-2.1)*1.1)
            d.mocap_pos[0] = [barrier,y,.7]
            gap = max(abs(barrier-d.qpos[0])-.46,abs(y-d.qpos[1])-.56)
            min_gap = min(gap,min_gap)
            collision |= bool(gap<=0)
        if case=='push':
            d.xfrc_applied[1,:2] = push if start<=t<start+.10 else 0.
        if i%5==0:
            wait = case=='crossing' and adaptive and abs(y)<1.15 and d.qpos[0]<barrier+.46
            if wait:
                stopped = True
                waiting = waiting+1 if abs(d.qvel[0])<.15 else 0
                longest = max(longest,waiting)
            elif stopped:
                resumed = True
            factor = max(0.,factor-.05) if wait else min(1.,factor+.05)
            a = t*freq*2*pi
            amp = min(t/.4, hold+(1-hold)*factor)
            p,v,r,w,bump,brake = params
            if case=='terrain':
                p,v,r,w,bump = params[:5]
            elif case=='push' or factor>=1:
                p,v,r,w = .25,.09,.25,.09
            edge = case=='terrain' and adaptive and any(0 < m.geom_pos[g,0]-.18-d.qpos[0] < .36 for g in range(1,5))
            pitch,side = d.xmat[1,2],d.xmat[1,5]
            for j,sign in enumerate([1,-1]):
                k = bend+(lift+bump*edge)*max(0.,sign*sin(a))
                h = swing*sign*cos(a)*factor-.55*k+lean*factor+sign*timing*sin(a)*factor
                ref[4*j:4*j+4] = [h,k,-h-k+toe+phase*sign*cos(a)*factor,roll*sin(a)+sway*cos(a)]
            ref *= amp
            if adaptive:
                ref[2::4] += np.clip(p*pitch + v*(d.qvel[0]-.55*factor) + brake*(1-factor)*wait,-.13,.13)
                ref[3::4] += np.clip(-r*side-w*d.qvel[1],-.12,.12)
        d.ctrl[:] = K*(ref-d.qpos[7:])-D*d.qvel[6:]
        mj.mj_step(m,d)
        if i%5==4:
            trace.append(d.qpos[0])
            if render:
                render(m,d)
            if d.qpos[2]<.62 or d.xmat[1,8]<.84 or abs(d.qpos[1])>.4:
                break
    held = len(trace)==duration*50 and d.qpos[2]>=.62 and d.xmat[1,8]>=.84 and abs(d.qpos[1])<=.4
    progress = trace[-1]-trace[-51] if len(trace)>50 else 0
    ok = held and not collision and progress>.25 and trace[-1]>(2.26 if case=='crossing' else 2.51 if case=='terrain' else 1.8)
    return dict(ok=bool(ok),held=bool(held),x=round(float(trace[-1]),3),y=round(float(d.qpos[1]),3),
                time=round(d.time,3),collision=collision,stopped=longest>=10,
                resumed=resumed, gap=round(float(min_gap),3) if case=='crossing' else None)
