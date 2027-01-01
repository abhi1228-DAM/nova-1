"""Six-DOF object and ten independently servoed spherical pads. SI units."""
import argparse,json,math
from pathlib import Path
import mujoco as mj
import numpy as np

def ease(t):
    t=min(1.,max(0.,t))
    return t*t*(3-2*t)

def scene(shape,seed):
    rng=np.random.default_rng(seed)
    mass=rng.uniform(.12,.21)
    friction=rng.uniform(.85,1.35)
    yaw=rng.uniform(-.12,.12)
    radius=.033 if shape==1 else .04
    geom=['box" size=".04 .04 .04','cylinder" size=".033 .04','sphere" size=".04'][shape]
    pad='<body gravcomp="1"><joint type="slide" axis="1 0 0"/><joint type="slide" axis="0 1 0"/><joint type="slide" axis="0 0 1"/><geom type="sphere" size=".006" mass=".02" group="3" contype="2" conaffinity="1"/></body>'
    m=mj.MjModel.from_xml_string(f"""<mujoco><option timestep=".002" cone="elliptic" integrator="implicitfast"/>
    <default><geom solref=".006 1" friction="{friction} .003 .001" condim="6"/></default>
    <visual><global offwidth="400" offheight="400"/></visual>
    <worldbody><light pos=".26 0 1.8"/><camera name="top" pos=".26 0 1.8" projection="orthographic" fovy=".4"/><geom type="plane" size="1 1 .01" pos="0 0 1.13"/>
    <body pos=".2 0 1.17"><freejoint/><geom rgba="1 0 0 1" type="{geom}" mass="{mass}"/></body>{pad*10}</worldbody></mujoco>""")
    d=mj.MjData(m)
    d.qpos[:2]+=rng.uniform(-.004,.004,2)
    d.qpos[3:7]=[math.cos(yaw/2),0,0,math.sin(yaw/2)]
    return m,d,radius

def detect(rgb,shape):
    r,g,b=rgb.astype(float).transpose(2,0,1)
    y,x=np.where((r>70)&(r>g+50)&(r>b+50))
    if len(x)<1800 or len(x)>9000 or min(x.min(),y.min())<1 or max(x.max(),y.max())>398:
        raise ValueError('Camera target missing or clipped')
    q=x-x.mean()-1j*(y-y.mean())
    yaw=np.angle(-np.mean(q**4))/4 if shape==0 else 0.
    return np.array([.26+(x.mean()-199.5)*.001,(199.5-y.mean())*.001,1.17]),yaw

def trial(shape,seed,send):
    m,d,radius=scene(shape,seed)
    opt=mj.MjvOption()
    opt.geomgroup[3]=0
    offsets=np.tile([-.021,-.007,.007,.021,-.012],2)
    if shape==2:offsets[4::5]=0
    z=np.tile([-.007,-.007,-.007,-.007,.013],2)
    side=np.repeat([-1.,1.],5)
    r=radius+.006
    edge=np.full(10,r) if shape==0 else np.sqrt(r*r-offsets**2-(z*z if shape==2 else 0))
    scans=[]; retries=0; lifted=False; recovered=False
    phase=0; start=0; pulse=0; seen=False; contacts=set()
    origin=np.array([.2,0.,1.17]);yaw=0.
    close=lift=travel=0.
    with mj.Renderer(m,400,400) as cam:
        for k in range(10000):
            t=(k-start)*.002
            if phase==0 and (k-start)%50==0:
                mj.mj_forward(m,d)
                cam.update_scene(d,camera='top',scene_option=opt)
                origin,yaw=detect(cam.render(),shape)
                scans.append([k,*origin[:2],float(np.linalg.norm(origin[:2]-d.qpos[:2])*1000)])
            if phase==0:
                close=0.;lift=0.;travel=0.
                if t>=.6:phase=1;start=k
            elif phase==1:
                close=ease(t/.7)
                if t>=.88:
                    phase=2 if seen else 5;start=k
            elif phase==2:
                lift=.055*ease(t/.9)
                if t>=1.55:phase=3;start=k
            elif phase==3:
                travel=ease(t/1.25)
                if t>=1.35:phase=4;start=k
            elif phase==4:
                lift=.055*(1-ease(t/.8))
                close=1-ease((t-.9)/.55)
                if t>=2:break
            elif phase==5:
                close=max(0.,close-.015)
                if t>=.8:
                    retries+=1
                    if retries>2:break
                    phase=0;start=k
            center=origin.copy()
            center[:2]+=([.32,0]-origin[:2])*travel
            center[2]+=lift
            preload=.002-.0019*ease((t-.7)/.25) if phase==4 else .002
            off=side*(edge+.028*(1-close)-preload*close)
            angle=yaw+.22*travel
            c,s=math.cos(angle),math.sin(angle)
            target=center+np.column_stack([offsets*c-off*s,offsets*s+off*c,z])
            if k==0:d.qpos[7:]=target.ravel()
            d.qfrc_applied[6:]=950*(target.ravel()-d.qpos[7:])-8*d.qvel[6:]
            d.xfrc_applied[1,1]=pulse and 2.9
            pulse=max(pulse-1,0)
            mj.mj_step(m,d)
            if k%10:continue
            contacts=set(); floor=False
            for contact in d.contact:
                if 1 in contact.geom:
                    j=int(sum(contact.geom))-1
                    if j==0:floor=True
                    else:contacts.add(j-2)
            seen=any(j<5 for j in contacts) and any(j>=5 for j in contacts)
            if seen and d.qpos[2]>1.21:
                lifted=True
                if retries:recovered=True
            cmd=send([shape,k*.002,len(contacts),retries,int(recovered),*d.qpos,phase,len(scans)])
            if cmd=='reset':return {'reset':True}
            if cmd=='push':pulse=3 if shape==2 else 10
            if phase in (2,3) and (cmd=='open' or not seen or np.linalg.norm(d.qpos[:3]-center)>.024):
                phase=5;start=k
    err=float(np.linalg.norm(d.qpos[:3]-[.32,0,1.17]))*1000
    return dict(seed=seed,shape=shape,retries=retries,recovered=recovered,scans=scans,
        error_mm=err,passed=bool(phase==4 and lifted and floor and not contacts and err<12))

def live(folder):
    import os,time
    seq=0
    ack=folder/'ack309.txt'
    def send(values):
        nonlocal seq
        seq+=1
        tmp=folder/'pose309.tmp'
        np.asarray([*values,seq],dtype='<f8').tofile(tmp)
        os.replace(tmp,folder/'pose309.bin')
        begin=time.monotonic()
        while time.monotonic()-begin<900:
            if ack.exists():
                data=ack.read_text().strip().split()
                if len(data)==2 and data[0]==str(seq):
                    time.sleep(max(0.,.02-(time.monotonic()-begin)))
                    if data[1]!='tick':print('input',seq,data[1],flush=True)
                    return data[1]
            time.sleep(.003)
        raise TimeoutError('Editor stopped acknowledging frames')
    n=0
    while True:
        result=trial(n%3,30900+n//3,send)
        print(json.dumps(result),flush=True)
        if not result.get('reset'):n+=1

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('folder',type=Path)
    live(parser.parse_args().folder)
