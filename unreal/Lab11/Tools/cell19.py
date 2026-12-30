"""V1.17-19. Force-limited gripper and an RGB-guided tabletop task."""
from pathlib import Path
import argparse
import fcntl
import json
import secrets
import subprocess
import time
import mujoco as mj
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
REPORT=ROOT/'Reports'


def world(order):
    xml="""<mujoco><option timestep=".002" integrator="implicitfast" cone="elliptic" impratio="10"/>
    <visual><global offwidth="512" offheight="512"/></visual>
    <default><geom friction="1.4 .005 .001" solref=".005 1"/></default>
    <worldbody><camera name="top" pos=".25 0 2.6" xyaxes="0 -1 0 1 0 0" projection="orthographic" fovy=".64"/>
    <light pos=".2 .2 2" dir="0 0 -1" diffuse=".7 .7 .7"/>
    <geom name="table" type="box" size=".17 .42 .01" pos=".25 0 1.12"/>"""
    for i,(shape,size) in enumerate([('box','.04 .04 .04'),('cylinder','.04 .04'),('sphere','.04')]):
        color=("1 .02 .01 1",".01 .06 1 1",".02 .88 .025 1")[i]
        y=(1-order.index(i))*.14
        xml+=f'<body pos=".18 {y} 1.17"><freejoint/><geom name="obj{i}" rgba="{color}" type="{shape}" size="{size}" mass=".12"/></body>'
    actuators=''
    for i in range(2):
        xml+='<body>'
        for j,axis in enumerate(['1 0 0','0 1 0','0 0 1']):
            key=f'j{i}{j}'
            xml+=f'<joint name="{key}" type="slide" axis="{axis}" damping="6"/>'
            actuators+=f'<position joint="{key}" kp="3200" kv="34" forcerange="-28 28"/>'
        xml+=f'<geom type="box" name="pad{i}" group="3" size=".005 .025 .025" mass=".075"/></body>'
    model=mj.MjModel.from_xml_string(xml+'</worldbody><actuator>'+actuators+'</actuator></mujoco>')
    data=mj.MjData(model)
    data.qpos[-6:]=[.11,.14,1.33,.25,.14,1.33]
    data.ctrl[:]=data.qpos[-6:]
    mj.mj_forward(model,data)
    return model,data


def detect(rgb):
    """Find isolated matte red and blue targets. Reject ambiguous marker sizes."""
    if rgb.shape!=(512,512,3) or rgb.dtype!=np.uint8:
        raise ValueError('Invalid camera frame')
    c=rgb.astype(float)
    objects={}
    for i,channel in enumerate((0,2,1)):
        mask=(c[:,:,channel]>70)&(c[:,:,channel]>1.55*np.max(np.delete(c,channel,axis=2),axis=2))
        row,col=np.nonzero(mask)
        if not 1900<=len(row)<=4700 or np.ptp(row)>70 or np.ptp(col)>70:
            raise ValueError(f'Uncertain marker {i}, pixels {len(row)}')
        fill=len(row)/((np.ptp(row)+1)*(np.ptp(col)+1))
        if (i==0 and fill<.89) or (i==1 and not .65<fill<.88):
            raise ValueError('Unsupported target silhouette')
        objects[i]=np.array([.25+(.5*511-row.mean())/800,(.5*511-col.mean())/800])
    return objects


class Cell:
    def __init__(self,send,order):
        self.m,self.d=world(order)
        self.send=send
        self.counter=0
        self.pose=np.array([.18,.14,1.33,.07])
        self.side=-1
        self.item=None
        self.trace=[]
        self.completed=set()

    def emit(self,phase):
        d=self.d
        a,b=d.xpos[4:6]
        tip=(a+b)*.5
        contacts=[set(map(int,c.geom)) for c in d.contact if c.dist<=0]
        held=self.item is not None and all({1+self.item,pad} in contacts for pad in [4,5])
        if phase in (3,4,5) and not held:
            raise ValueError('Lost bilateral contact')
        poses=np.column_stack((d.xpos[1:4]*[100,-100,100],d.xquat[1:4]))
        self.counter+=1
        packet=np.r_[self.counter,phase,self.side,tip*[100,-100,100],50*(b[0]-a[0]),int(held),poses.ravel()].astype('<f8')
        if packet.size!=29 or not np.isfinite(packet).all():
            raise ValueError('Invalid frame')
        return self.send(packet)

    def move(self,phase,target,frames):
        start=self.pose.copy()
        for n in range(1,frames*10+1):
            u=n/(frames*10)
            self.pose=start+(target-start)*u**3*(10-15*u+6*u*u)
            x,y,z,g=self.pose
            self.d.ctrl[:]=[x-g,y,z,x+g,y,z]
            mj.mj_step(self.m,self.d)
            if n%10==0:
                mj.mj_forward(self.m,self.d)
                self.emit(phase)

    def scan(self):
        seen=detect(self.emit(0))
        self.trace.append(dict(step=self.counter,centres_m={str(i):np.round(v,4).tolist() for i,v in seen.items()}))
        return seen

    def choose(self,pending,scene):
        return min(pending,key=lambda j:abs(scene[j][1]-self.pose[1]))

    def run(self):
        self.move(1,self.pose,10)
        scene=self.scan()
        for _ in range(2):
            pending=[i for i in (0,1) if i not in self.completed]
            i=self.choose(pending,scene)
            x,y=scene[i]
            goal=np.array([.32,y])
            if abs(x-.18)>.008 or abs(y)>.15 or any(np.linalg.norm(goal-v)<.10 for k,v in scene.items() if k!=i):
                raise ValueError('Blocked pickup or destination')
            self.item=i
            side=-1 if y>=-.001 else 1
            if side!=self.side:
                self.move(1,[.22,0.,1.33,.07],30)
            self.side=side
            self.move(1,[x,y,1.33,.07],35)
            self.move(1,[x,y,1.17,.07],30)
            self.move(2,[x,y,1.17,.042],20)
            self.move(3,[x,y,1.30,.042],35)
            height=float(self.d.xpos[1+i,2]-1.17)
            if height<.11:
                raise ValueError('Insufficient lift')
            self.move(4,[.32,y,1.30,.042],40)
            self.move(5,[.32,y,1.171,.042],35)
            self.move(6,[.32,y,1.171,.07],20)
            self.move(7,[.32,y,1.33,.07],30)
            new=self.scan()
            error=float(np.linalg.norm(new[i]-goal))
            if error>.006 or any(np.linalg.norm(new[k]-scene[k])>.004 for k in scene if k!=i):
                raise ValueError('Unexpected movement or missed placement')
            self.completed.add(i)
            self.trace.append(dict(item=i,arm=self.side,lift_m=height,error_m=error))
            scene=new
        self.emit(8)
        return self.trace


def live(order):
    REPORT.mkdir(exist_ok=True)
    token=secrets.token_hex(12)
    path=REPORT/(token+'.step')
    image=path.with_suffix('.rgb')
    tmp=path.with_suffix('.tmp')
    with (REPORT/'queue.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        proc=subprocess.Popen(['bash','Preview.command','-CellSession='+token],cwd=ROOT)
        def send(packet):
            tmp.write_bytes(packet.tobytes())
            tmp.replace(path)
            limit=time.monotonic()+(120 if packet[0]==1 else 20)
            while path.exists():
                if proc.poll() is not None or time.monotonic()>limit:
                    raise RuntimeError(f'Frame {packet[0]} was not acknowledged')
                time.sleep(.002)
            if packet[1]==0:
                frame=np.fromfile(image,dtype=np.uint8).reshape(512,512,3)
                image.unlink()
                (REPORT/'camera19.ppm').write_bytes(bytes([80,54,10])+b'512 512 255'+bytes([10])+frame.tobytes())
                return frame
        cell=Cell(send,order)
        try:
            try:
                trace=cell.run()
            except ValueError:
                cell.emit(9)
                raise
            code=proc.wait(timeout=45)
            log=(REPORT/'play.log').read_text(errors='replace')
            if code or 'CELL STOP' in log or f'CELL END phase=8 scans=3 steps={cell.counter}' not in log:
                raise RuntimeError('Unverified Unreal result')
            (REPORT/'live19.json').write_text(json.dumps(trace,indent=2))
            print('Verified two placements and three RGB scans')
        finally:
            for p in (path,image,tmp):
                p.unlink(missing_ok=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--layout',default='021',help='Permutation of 012, from left to right')
    args=parser.parse_args()
    if sorted(args.layout)!=list('012'):
        parser.error('Use each of 0, 1 and 2 exactly once.')
    live(list(map(int,args.layout)))
