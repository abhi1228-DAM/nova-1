"""Record all control ticks. A replay is a trace, never a new live trial."""
import json
from pathlib import Path
import numpy as np
from carry26 import Carry,policy,run,REPORT,Walker,load_actor
from stride24 import walk


def learned():
    w,b,v,c=map(np.array,json.loads(Path(__file__).with_name('actor26.json').read_text()))
    return lambda x:int(np.argmax(v@np.tanh(w@x+b)+c))


class Terrain:
    def __init__(self,e):
        self.gait=Walker()
        self.e=e
        self.lifts=0

    def __call__(self,t,d):
        ref=self.gait(t,d)
        step=self.e.m.geom('step')
        start=step.pos[0]-step.size[0]
        height=step.pos[2]+step.size[2]
        for i,j in enumerate((4,7)):
            x=d.xpos[j,0]
            if start-.32<x<start+.05 and d.xpos[j,2]>.09:
                lift=min(.06,height*6)
                ref[4*i:4*i+3]+=lift*np.array([-.5,1,-.5])
                self.lifts+=1
        return ref


def record(e,actor,choose,seed,duration=None):
    frames=[]
    def save(env,tilt,drift,force,status):
        d=env.d
        poses=np.column_stack((d.xpos[1:],d.xquat[1:]))
        frames.append(np.r_[seed,env.t,force,tilt,sum(env.grip()),status,poses.ravel()])
    b=run(e,actor,seed,choose,duration,save)
    terrain=Terrain(e)
    g=walk(e,terrain,save) if b['status']==1 else None
    arr=np.array(frames,dtype='<f8')
    if arr.shape!=(e.t,104) or not np.isfinite(arr).all():
        raise ValueError('Invalid samples')
    held=bool(np.all(arr[:,4]==2))
    return dict(balance=b,walk=g,held=held,success=bool(held and g and g['arrived']),lifts=terrain.lifts),arr


def generate():
    e=Carry()
    e.planning=True
    a=policy(33)
    choose=learned()
    clips=[]
    rows=[]
    for seed,n in [(16000,5),(29094,7)]+[(i,None) for i in range(39000,39050)]:
        result,frames=record(e,a,choose,seed,n)
        if seed>=39000:
            result['baseline']=record(e,a,load_actor(),seed,n)[0]['success']
        rows.append(result)
        if seed<39000 or (len(clips)<4 and result['success']):
            clips.append(frames)
    if len(clips)<3:
        raise RuntimeError('No successful held-out carry')
    tmp=REPORT/'show26.tmp'
    np.concatenate(clips[2:]+clips[:2]).tofile(tmp)
    tmp.replace(REPORT/'show26.bin')
    (REPORT/'paired26.json').write_text(json.dumps(rows,indent=2))
    print(rows[:2],[(int(c[0,0]),len(c)) for c in clips])
    print('held-out counts',[(k,sum(r[k] for r in rows[2:])) for k in ('baseline','success','held')])


if __name__=='__main__':
    generate()
