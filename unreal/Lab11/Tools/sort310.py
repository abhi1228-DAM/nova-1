"""Three-body tabletop task. SI units, free rigid objects, position-servo digits."""
import json,math,os,re,sys,time
from pathlib import Path
import numpy as np
import mujoco as mj
from live309 import ease

NAMES=('cube','cylinder','sphere')
ACTIONS=(.0006,.0015,.0024)
POLICY=Path(__file__).with_name('policy310.json')

def order(command):
    text=command.lower().strip(' .!').replace('please ','')
    if text in ('sort all','sort everything','sort all objects'):return []
    text=re.sub(r'^(sort|move|pick up) ','',text).replace('the ','')
    parts=re.split(r'\s*(?:, then | then | and |, )\s*',text)
    if any(x not in NAMES for x in parts) or len(set(parts))!=len(parts):
        raise ValueError('Use sort all or an ordered list such as sort sphere then cube then cylinder')
    return [NAMES.index(x) for x in parts]

def scene(seed):
    rng=np.random.default_rng(seed)
    objects=''
    for i,(geom,color) in enumerate(zip(['box" size=".04 .04 .04','cylinder" size=".033 .04','sphere" size=".04'],['1 0 0','0 1 0','0 0 1'])):
        objects+=f'<body pos="{.18+rng.uniform(-.003,.003)} {(.14*(i-1))+rng.uniform(-.002,.002)} 1.17"><freejoint/><geom type="{geom}" rgba="{color} 1" mass="{rng.uniform(.13,.21)}"/></body>'
    fingers=''
    for side in (-1,1):
        for j in range(5):
            fingers+=f'''<body gravcomp="1"><joint type="slide" axis="1 0 0"/><joint type="slide" axis="0 1 0"/><joint type="slide" axis="0 0 1"/>
            <geom type="sphere" size=".006" mass=".016" class="hand"/>
            <geom type="capsule" fromto="0 {side*.004} 0 0 {side*.022} .047" size=".004" mass=".004" class="hand"/></body>'''
        fingers+='<body mocap="true"><geom class="hand" type="box" size=".034 .012 .021"/></body>'
    m=mj.MjModel.from_xml_string(f'''<mujoco><option timestep=".002" cone="elliptic" integrator="implicitfast"/>
    <default><geom solref=".006 1" friction="{rng.uniform(.9,1.35)} .003 .001" condim="6"/>
    <default class="hand"><geom group="3" contype="2" conaffinity="1"/></default></default>
    <visual><global offwidth="480" offheight="480"/></visual><worldbody>
    <light pos=".24 0 1.8"/><camera name="top" pos=".24 0 1.8" projection="orthographic" fovy=".48"/>
    <geom type="plane" size="1 1 .01" pos="0 0 1.13"/>{objects}{fingers}</worldbody></mujoco>''')
    return m,mj.MjData(m)

def detect(rgb,i):
    a=rgb.astype(float)
    mask=(a[:,:,i]>65)&(a[:,:,i]>np.max(np.delete(a,i,axis=2),axis=2)+45)
    y,x=np.where(mask)
    if len(x)<1800 or len(x)>9000 or min(x.min(),y.min())<1 or max(x.max(),y.max())>478:
        raise ValueError('Missing or clipped '+NAMES[i])
    return np.array([.24+.001*(x.mean()-239.5),.001*(239.5-y.mean()),1.17])

def goal(i):return np.array([.278,.14*(i-1),1.17])

def episode(seed,priority,policy,send=None,limit=3):
    m,d=scene(seed)
    opt=mj.MjvOption();opt.geomgroup[3]=0
    remaining=list(range(3))
    completed=[];results=[];scans=0
    last=None
    with mj.Renderer(m,480,480) as cam:
        def photo():
            nonlocal scans
            mj.mj_forward(m,d)
            cam.update_scene(d,camera='top',scene_option=opt)
            scans+=1
            return cam.render()
        for n in range(limit):
            rgb=photo()
            i=priority[n] if n<len(priority) else min(remaining,key=lambda j:np.linalg.norm(detect(rgb,j)[:2]-[.24,0]))
            remaining.remove(i)

            radius=.033 if i==1 else .04
            side=np.repeat([-1.,1.],5)
            a=np.tile([-.021,-.007,.007,.021,0 if i==2 else -.012],2)
            z=np.tile([-.007,-.007,-.007,-.007,.013],2)
            r=radius+.006
            edge=np.full(10,r) if i==0 else np.sqrt(r*r-a*a-(z*z if i==2 else 0))
            preload=ACTIONS[policy[i]]
            lifted=False;intercept=False;previous=None;speed=0.;pulse=0;forced=False
            index=slice(i*7,i*7+3)
            for k in range(2800):
                t=.002*k
                if k==350 and i==2:
                    d.qvel[12]=.045
                    d.qvel[16]=.045/.04
                if k<=750 and k%50==0:
                    sight=detect(photo(),i)
                    velocity=(sight-previous)*10 if previous is not None else np.zeros(3)
                    previous=sight
                    origin=sight+velocity*.055
                    if k==750:speed=float(np.linalg.norm(velocity))
                close=ease((t-1)/.62)-ease((t-4.5)/.55)
                if forced:close=0.
                travel=ease((t-2.62)/1.05)
                lift=.06*(ease((t-1.8)/.8)-ease((t-3.7)/.75))
                center=origin+(goal(i)-origin)*travel
                center[2]+=lift
                if t<1:
                    center[2]+=.114*(1-ease((t-.55)/.45))
                    if last is not None:
                        center[:2]=last[:2]+(origin[:2]-last[:2])*ease(t/.55)
                center[2]+=.114*ease((t-5.05)/.54)
                off=side*(edge+.019*(1-close)-preload*(1-.95*ease((t-4.36)/.23))*close)
                target=center+np.column_stack([a,off,z])
                if k==0 and n==0:d.qpos[21:]=target.ravel()
                d.mocap_pos[:]=center+np.array([[0,-1,0],[0,1,0]])*(radius+.024+.019*(1-close))
                d.mocap_pos[:,2]+=.07
                d.qfrc_applied[18:]=950*(target.ravel()-d.qpos[21:])-8*d.qvel[18:]
                d.xfrc_applied[i+1,1]=2.9 if pulse else 0
                pulse=max(0,pulse-1)
                mj.mj_step(m,d)
                if k%10:continue
                pads=set();floor=False
                for ct in d.contact:
                    if i+1 not in ct.geom:continue
                    other=int(sum(ct.geom))-i-1
                    if other==0:floor=True
                    if other>=4 and m.geom_type[other]==mj.mjtGeom.mjGEOM_SPHERE:
                        pads.add(int(m.geom_bodyid[other]))
                held=any(j<=8 for j in pads) and any(j>=10 for j in pads)
                if held and d.qpos[7*i+2]>1.21:lifted=True
                if held and speed>.001 and t<1.85:intercept=True
                if send:
                    phase=sum(t>=v for v in (1,1.8,2.62,3.7,5.05))
                    cmd=send([i,t,len(pads),n,int(lifted),*d.qpos[i*7:i*7+7],*d.qpos[21:],phase,scans,*d.qpos[:21]])
                    if cmd=='reset':return {'reset':True}
                    if cmd=='push':pulse=3 if i==2 else 10
                    if cmd=='open':forced=True
            d.xfrc_applied[:]=0
            last=goal(i)
            err=float(np.linalg.norm(d.qpos[index]-last))*1000
            ok=bool(lifted and floor and not pads and err<12)
            results.append(dict(shape=i,action=policy[i],lift=lifted,error_mm=err,ok=ok,speed=speed,intercept=intercept,forced=forced))
            completed.append(i)
    final=[float(np.linalg.norm(d.qpos[7*j:7*j+3]-goal(j)))*1000 for j in completed]
    return dict(seed=seed,steps=results,final_mm=final,ok=all(x['ok'] for x in results) and max(final)<12)

def train():
    # Contextual bandit: one reward per completed manipulation, including misses.
    rng=np.random.default_rng(310)
    q=np.zeros((3,3));counts=np.zeros((3,3),int)
    history=[]
    for epoch in range(5):
        actions=[int((epoch+i)%3 if epoch<3 else rng.integers(3) if rng.random()<.25 else q[i].argmax()) for i in range(3)]
        row=episode(31000+epoch,[],actions)
        for step in row['steps']:
            i,j=step['shape'],step['action']
            reward=float(step['ok'])-min(1,step['error_mm']/12)-.025*j
            counts[i,j]+=1
            q[i,j]+=(reward-q[i,j])/counts[i,j]
            step['reward']=reward
        history.append(row)
        print(epoch,actions,row['ok'],flush=True)
    POLICY.write_text(json.dumps(dict(actions=q.argmax(axis=1).tolist(),q=q.tolist(),counts=counts.tolist(),history=history),indent=2)+'\n')

def live(folder,command):
    import os,time
    seq=0
    ack=folder/'ack310.txt'
    def send(values):
        nonlocal seq
        seq+=1
        tmp=folder/'pose310.tmp'
        np.asarray([*values,seq],dtype='<f8').tofile(tmp)
        os.replace(tmp,folder/'pose310.bin')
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

    policy=json.loads(POLICY.read_text())['actions']
    n=0
    while True:
        request=folder/'task310.txt'
        if request.exists():
            text=request.read_text().strip()
            try:
                order(text)
                command=text
            except ValueError as exc:print('Rejected',str(exc),flush=True)
            request.unlink()
        result=episode(31200+n,order(command),policy,send)
        print(json.dumps(result),flush=True)
        if not result.get('reset'):n+=1

if __name__=='__main__':
    if sys.argv[1]=='train':train()
    else:live(Path(sys.argv[1]),' '.join(sys.argv[2:]) or 'sort all')
