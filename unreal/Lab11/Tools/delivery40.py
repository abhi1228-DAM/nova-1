"""Live simulation only. Distances in metres. No device or actuator access."""
import math,json,time,os,sys
from pathlib import Path
import numpy as np
import mujoco as mj
from live309 import scene, detect, ease
from sort310 import ACTIONS, POLICY

# One decision every 200 ms. Learn from time cost and failed crossing attempts.
def train():
    rng=np.random.default_rng(400)
    table=np.zeros((5,4,2))
    for episode in range(5000):
        step=0
        opening=int(rng.integers(6,24))
        for t in range(40):
            state=(step,min(3,max(0,opening-t)))
            a=int(rng.integers(2)) if rng.random()<.18 else int(table[state].argmax())
            collision=a and step>=1 and t<opening
            next_step=step+a
            reward=-15 if collision else 12 if next_step==4 else -.15
            nxt=(next_step,min(3,max(0,opening-t-1)))
            future=0 if collision or next_step==4 else .97*table[nxt].max()
            table[state][a]+=.14*(reward+future-table[state][a])
            if collision or next_step==4:break
            step=next_step
    return table

def trial(shape,seed,q,send=None,drop=False):
    m,d,radius=scene(shape,seed)
    rng=np.random.default_rng(seed)
    speed=rng.uniform(.36,.58)
    opt=mj.MjvOption();opt.geomgroup[3]=0
    side=np.repeat([-1.,1.],5)
    x=np.tile([-.021,-.007,.007,.021,0 if shape==2 else -.012],2)
    z=np.tile([-.007,-.007,-.007,-.007,.013],2)
    if shape==2:z=np.tile([-.016,-.016,-.016,-.016,.012],2)
    r=radius+.006
    edge=np.full(10,r) if shape==0 else np.sqrt(r*r-x*x-(z*z if shape==2 else 0))
    preload=ACTIONS[json.loads(POLICY.read_text())['actions'][shape]]
    if shape==2:preload=max(preload,.0015)  # Longer carry requires additional normal load.
    phase=0;start=0;body=0.;steps=0;clock=0.;wait=0;retry=0;scans=0
    lifted=recovered=landed=False
    close=lift=0.;attempted=False;mid=0.;minimum=10.;pulse=0
    yaw=0.;offset=np.zeros(2);reason='timeout'
    with mj.Renderer(m,400,400) as cam:
        for k in range(12500):
            t=.002*(k-start)
            if phase>=2 or steps or attempted:clock+=.002
            obstacle=min(1.2,-.8+speed*clock)
            if phase==0:
                if k==start:
                    m.cam_pos[0,1]=body
                    mj.mj_forward(m,d)
                    cam.update_scene(d,camera='top',scene_option=opt)
                    origin,yaw=detect(cam.render(),shape)
                    scans+=1
                    prior=offset.copy()
                    destination=origin[:2]-[.2,0]
                    if np.linalg.norm(destination)>.095:
                        reason='outside recovery reach';break
                offset=prior+(destination-prior)*ease(t/.45)
                close=ease((t-.5)/.7)
                if t>=1.4:phase=1;start=k+1
            elif phase==1:
                lift=.105*ease(t/.95)
                if t>=1.05:phase=2;start=k+1
            elif phase==2:
                # An occupied crossing blocks all steps beyond the staging line.
                if steps==4:releaseOffset=offset.copy();phase=4;start=k+1
                elif (k-start)%100==0:
                    lag=min(3,max(0,math.ceil((.58-obstacle)/speed/.2)))
                    action=int(q[steps,lag].argmax())
                    if action and (steps==0 or obstacle>=.58):
                        strideStart=body;phase=3;start=k+1
                    else:wait+=1
            elif phase==3:
                body=strideStart+(.16*(steps+1)-strideStart)*ease(t/.95)
                if t>=.95:
                    steps+=1;phase=2;start=k+1
            elif phase==4:
                lift=.105*(1-ease((t-.5)/.9))
                close=1-ease((t-1.48)/.55)
                if t>=2.65:reason='placed';break
            elif phase==5:
                close=max(0.,close-.018)
                lift=.105*(1-ease((t-.55)/.6))
                if t>1.35:
                    if not landed or retry>=2:reason='recovery stopped';break
                    retry+=1;phase=0;start=k+1
            if phase==4:offset=releaseOffset*(1-ease(max(0,k-start)*.002/.45))
            # Distance between moving obstacle and the swept torso-to-payload segment.
            clearance=math.hypot(obstacle-np.clip(obstacle,0,.26),.49-body)-.30
            minimum=min(minimum,clearance)
            if clearance<0:reason='clearance stop';break
            center=np.array([.2+offset[0],body+offset[1],1.17+lift])
            force=preload*(1-.95*ease((t-1.3)/.22)) if phase==4 and k>=start else preload
            off=side*(edge+.026*(1-close)-force*close)
            c,s=math.cos(yaw),math.sin(yaw)
            target=center+np.column_stack([x*c-off*s,x*s+off*c,z])
            if k==0:d.qpos[7:]=target.ravel()
            d.qfrc_applied[6:]=950*(target.ravel()-d.qpos[7:])-8*d.qvel[6:]
            d.xfrc_applied[1,0]=2.8 if pulse else 0
            pulse=max(0,pulse-1)
            mj.mj_step(m,d)
            if k%10:continue
            contacts=set();floor=False
            for ct in d.contact:
                if 1 in ct.geom:
                    j=int(sum(ct.geom))-1
                    if j==0:floor=True
                    else:contacts.add(j-2)
            held=any(j<5 for j in contacts) and any(j>=5 for j in contacts)
            if held and d.qpos[2]>1.24:
                lifted=True
                if landed and retry:recovered=True
            if phase==5 and floor and not contacts:landed=True
            if phase==3 and held:mid+=1
            cmd='tick'
            if send:
                cmd=send([shape,k*.002,len(contacts),retry,int(recovered),*d.qpos,phase,scans,body,obstacle,steps,clearance,wait])
                if cmd=='reset':return dict(reset=True)
                if cmd=='push':pulse=6
            if phase in (2,3) and ((drop and not attempted and steps==1 and phase==2) or cmd=='open' or not held):
                attempted=True;landed=False
                phase=5;start=k+1
    err=float(np.linalg.norm(d.qpos[:3]-[.2,.64,1.17]))*1000
    passed=reason=='placed' and floor and not contacts and lifted and mid>0 and err<12 and (not attempted or recovered)
    return dict(seed=seed,shape=shape,drop=drop,steps=steps,wait=wait,clearance_mm=float(minimum*1000),
                retries=retry,recovered=recovered,error_mm=err,reason=reason,passed=bool(passed))

def live(folder):
    seq=0
    ack=folder/'ack400.txt'
    def send(values):
        nonlocal seq
        seq+=1
        tmp=folder/'pose400.tmp'
        np.asarray([*values,seq],dtype='<f8').tofile(tmp)
        os.replace(tmp,folder/'pose400.bin')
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


    q=train()
    n=0
    while True:
        result=trial(n%3,40000+n//3,q,send,drop=n%3==1)
        print(json.dumps(result),flush=True)
        if not result.get('reset'):n+=1

def benchmark(folder):
    q=train()
    rows=[]
    for seed in range(40100,40105):
        for i in range(3):
            for drop in (False,True):
                row=trial(i,seed,q,drop=drop)
                rows.append(row)
                print(seed,i,drop,row['reason'],round(row['error_mm'],2),row['passed'],flush=True)
    folder.mkdir(exist_ok=True,parents=True)
    (folder/'delivery40.json').write_text(json.dumps(dict(q=q.tolist(),rows=rows),indent=2)+'\n')
    assert all(row['passed'] and row['clearance_mm']>=0 for row in rows)

if __name__=='__main__':
    if sys.argv[1]=='test':benchmark(Path('Reports'))
    else:live(Path(sys.argv[1]))
