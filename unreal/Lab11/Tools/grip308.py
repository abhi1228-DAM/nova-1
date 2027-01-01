"""Six-DOF object and ten independently servoed spherical pads. SI units."""
import argparse,json,math
from pathlib import Path
import mujoco as mj
import numpy as np

def ease(t):
    t=min(1.,max(0.,t))
    return t*t*(3-2*t)

def trial(shape,seed,drop,record=False):
    rng=np.random.default_rng(seed)
    mass=rng.uniform(.12,.21)
    friction=rng.uniform(.85,1.35)
    yaw=rng.uniform(-.12,.12)
    radius=.033 if shape==1 else .04
    geom=['box" size=".04 .04 .04','cylinder" size=".033 .04','sphere" size=".04'][shape]
    pad='<body gravcomp="1"><joint type="slide" axis="1 0 0"/><joint type="slide" axis="0 1 0"/><joint type="slide" axis="0 0 1"/><geom type="sphere" size=".006" mass=".02" contype="2" conaffinity="1"/></body>'
    m=mj.MjModel.from_xml_string(f"""<mujoco><option timestep=".002" cone="elliptic" integrator="implicitfast"/>
    <default><geom solref=".006 1" friction="{friction} .003 .001" condim="6"/></default>
    <worldbody><geom type="plane" size="1 1 .01" pos="0 0 1.13"/>
    <body pos=".2 0 1.17"><freejoint/><geom type="{geom}" mass="{mass}"/></body>{pad*10}</worldbody></mujoco>""")
    d=mj.MjData(m)
    d.qpos[:2]+=rng.uniform(-.004,.004,2)
    d.qpos[3:7]=[math.cos(yaw/2),0,0,math.sin(yaw/2)]
    origin=d.qpos[:3].copy()
    initial=origin.copy()
    side=np.repeat([-1.,1.],5)
    a=np.tile([-.021,-.007,.007,.021,-.012],2)
    if shape==2: a[4::5]=0.  # Centre both thumbs to avoid release torque.
    z=np.tile([-.007,-.007,-.007,-.007,.013],2)
    frames=[]
    peak=0.
    lifted=lost=rescanned=recovered=False
    for k in range(4000):
        t=k*.002
        if k==1800 and lost:
            origin=d.qpos[:3].copy()
            yaw=2*math.atan2(d.qpos[6],d.qpos[3])
            rescanned=True
        if t<3.6:
            close=ease((t-.3)/.7)
            lift=.055*ease((t-1.2)/.85)
            if drop:close-=ease((t-2.3)/.14)
            if drop:lift*=1-ease((t-2.9)/.65)
            travel=0.
        else:
            close=ease((t-3.6)/.7) if drop else 1.
            close-=ease((t-7)/.55)
            lift=.055*(ease((t-4.45)/.8) if drop else 1.)*(1-ease((t-6.3)/.65))
            travel=ease(t-5.25)
        center=origin.copy()
        center[:2]+=([.32,0]-origin[:2])*travel
        center[2]+=lift
        r=radius+.006
        edge=np.full(10,r) if not shape else np.sqrt(r*r-a*a-(z*z if shape==2 else 0))
        off=side*(edge+.028*(1-close)-(.002-.0019*ease((t-6.85)/.25))*close)
        angle=yaw+.22*travel
        c,s=math.cos(angle),math.sin(angle)
        target=center+np.column_stack([a*c-off*s,a*s+off*c,z])
        if k==0:d.qpos[7:]=target.ravel()
        d.qfrc_applied[6:]=950*(target.ravel()-d.qpos[7:])-8*d.qvel[6:]
        mj.mj_step(m,d)
        if k%10:continue
        contacts=set()
        floor=False
        for contact in d.contact:
            pair=contact.geom
            if 1 in pair:
                j=int(pair[0]+pair[1])-1
                if j==0:floor=True
                else:contacts.add(j-2)
        held=any(j<5 for j in contacts) and any(j>=5 for j in contacts)
        height=d.qpos[2]-1.17
        peak=max(peak,height)
        if t<2.3 and height>.04 and held:lifted=True
        if lifted and t<3.6 and floor and not contacts:lost=True
        if rescanned and held and height>.04:recovered=True
        if record:frames.append([shape,t,len(contacts),int(lost),int(recovered),*d.qpos])
    err=float(np.linalg.norm(d.qpos[:3]-[.32,0,1.17]))
    ok=lifted and (recovered if drop else not lost) and floor and not contacts and err<.012
    return dict(shape=shape,seed=seed,drop=drop,mass=mass,friction=friction,initial=initial.tolist(),
                lifted=lifted,lost=lost,recovered=recovered,error_mm=1000*err,passed=bool(ok)),frames

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('folder',type=Path)
    parser.add_argument('--runs',type=int,default=1)
    args=parser.parse_args()
    rows=[]; trace=[]
    for seed in range(30800,30800+args.runs):
        for shape in range(3):
            for drop in (False,True):
                row,frames=trial(shape,seed,drop,seed==30800 and drop)
                rows.append(row); trace.extend(frames)
                print(seed,shape,drop,row['lost'],row['recovered'],round(row['error_mm'],2),row['passed'],flush=True)
    args.folder.mkdir(exist_ok=True,parents=True)
    (args.folder/'results308.json').write_text(json.dumps(rows,indent=2)+'\n')
    data=np.asarray(trace,dtype='<f8')
    assert data.shape==(1200,42) and np.isfinite(data).all()
    data.tofile(args.folder/'grip308.bin')
