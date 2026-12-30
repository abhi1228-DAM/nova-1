"""Paired testing with variable duration and optional rigid chest payload."""
import json
import numpy as np
from autonomy25 import Autonomous,load_actor,REPORT,run,policy
from body24 import Body,MODEL
from stride24 import Walker,walk


def loaded(kg=.25):
    e=Autonomous()
    # Rigid compact load at torso COM. Body.reset randomises the total torso mass.
    e.mass[1]+=kg
    e.inertia[1]+=kg*.05**2*2/5
    e.planning=True
    return e


def benchmark():
    net=Walker()
    actor=policy(33)
    decide=load_actor()
    old=json.loads(MODEL.read_text())['actions']+[True]
    base=Body()
    e=Autonomous()
    cargo=loaded()
    rows=[]
    for seed in range(34000,34100):
        duration=int(np.random.default_rng(seed+5000).integers(3,8))
        record=dict(base=run(base,actor,seed,old,duration))
        e.planning=False
        record['ppo']=run(e,actor,seed,decide,duration)
        e.planning=True
        for key,env in [('adaptive',e),('loaded',cargo)]:
            r=run(env,actor,seed,decide,duration)
            if r['status']==1:
                r['walk']=walk(env,net)
            record[key]=r
        rows.append(record)
    (REPORT/'paired25.json').write_text(json.dumps(rows,indent=2))
    for k in rows[0]:
        print(k,[sum(r[k]['status']==i for r in rows) for i in (1,2,-1)],
              sum(r[k].get('walk',{}).get('arrived',False) for r in rows))


if __name__=='__main__':
    benchmark()
