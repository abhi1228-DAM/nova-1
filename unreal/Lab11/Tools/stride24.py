"""Continue from the exact recovered state, without resetting the free base."""
import numpy as np
from body24 import Body,Walker,policy,run,MODEL,json,REPORT


def walk(e,net,send=None):
    d=e.d
    origin=d.qpos[:2].copy()
    last=switches=0
    left,right=(int(e.m.body_geomadr[i]) for i in (4,7))
    for i in range(200):
        ref=np.r_[net(i*.0204,d),0.,0.,.08,-.08]
        ref[3:8:4]+=.01
        e.drive(ref,0)
        feet=d.contact.geom
        support=int(np.any(feet==left))-int(np.any(feet==right))
        if support:
            switches+=int(last!=0 and support!=last)
            last=support
        x,y=d.qpos[:2]-origin
        tilt=float(np.degrees(np.arccos(np.clip(d.xmat[1,8],-1,1))))
        bad=d.qpos[2]<.62 or d.xmat[1,8]<.84 or abs(y)>.36 or x>1.97
        ok=x>=1.91 and abs(y)<=.12 and switches>=8
        status=-1 if bad or (i==199 and not ok) else int(ok)
        if send:
            send(e,tilt,float(np.hypot(x,y)),0.,status)
        if status:
            return dict(arrived=status==1,x=float(x),y=float(y),switches=switches,ticks=i+1)


def benchmark():
    e=Body()
    actor=policy(33)
    net=Walker()
    actions=json.loads(MODEL.read_text())['actions']+[True]
    rows=[]
    for seed in range(29000,29100):
        base=run(e,actor,seed,[0]*5)
        result=run(e,actor,seed,actions)
        gait=walk(e,net) if result['status']==1 else None
        rows.append(dict(base=base,adaptive=result,gait=gait))
    (REPORT/'paired24.json').write_text(json.dumps(rows,indent=2))


if __name__=='__main__':
    benchmark()
