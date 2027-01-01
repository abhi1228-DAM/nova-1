"""A single simulation from perception through release."""
import copy
import re
import xml.etree.ElementTree as ET
import numpy as np
import mujoco as mj
from carry26 import Carry,Walker,policy,REPORT
from body24 import Body


class Lab(Carry):
    def extend_model(self,xml):
        super().extend_model(xml)
        world=xml.find('worldbody')
        add=ET.SubElement
        world.remove(world.find("geom[@name='step']"))
        add(world,'geom',type='box',name='bench',pos='.98 .31 .84',size='.215 .19 .025',
            contype='1',conaffinity='1',rgba='.25 .3 .34 1')
        add(world,'geom',name='blue_pad',type='cylinder',pos='.92 .215 .865',
            size='.05 .0002',rgba='.01 .18 1 1',contype='0',conaffinity='0')
        add(world,'camera',name='overhead',pos='.98 .31 1.9',fovy='42')
        add(world,'light',pos='1 .4 2',dir='0 0 -1',diffuse='.8 .8 .8')
        cube=world.find("body[@name='cargo']")
        cube.set('pos','.92 .34 .901')
        cube.find('geom').set('rgba','1 .01 .01 1')
        fore=xml.find(".//body[@name='left_fore']")
        wrist=add(fore,'body',name='wrist',pos='0 0 -.235')
        add(wrist,'joint',name='wrist_pitch',axis='0 1 0',range='-1.8 1.8')
        add(wrist,'geom',type='sphere',size='.02',mass='.04')
        add(xml.find('actuator'),'motor',joint='wrist_pitch',ctrlrange='-10 10')
        for motor in xml.findall("actuator/motor")[-3:-1]:
            motor.set("ctrlrange","-9 9")
        for i,sign in enumerate((-1,1)):
            finger=fore.find(f"body[@name='jaw{i}']")
            fore.remove(finger)
            wrist.append(finger)
            finger.set('pos',f'0 {sign*.069} -.09')
            finger.find('joint').set('axis',f'0 {-sign} 0')
            finger.find('joint').set('range','-.015 .05')
            finger.find('geom').set('size','.032 .006 .026')

    def __init__(self):
        super().__init__()
        self.kp=np.r_[self.kp,55]
        self.kd=np.r_[self.kd,4]
        self.actor=policy(33)
        self.gait=Walker()

    def reset(self,**kw):
        super().reset(**kw)
        self.d.qpos[self.idx]=0
        self.d.qpos[self.idx[13]]=-1.35
        self.d.qpos[self.idx[18]]=-.22
        mj.mj_forward(self.m,self.d)
        self.pose=np.array([0.,0.,-1.35,-.22])
        self.grip_width=-.012
        self.phase=0
        return self.obs(),{}

    def tick(self,legs=None,force=0):
        if legs is None:
            legs=np.tile(self.actor(self.obs())*[.04,.03,.05,.04],2)
        roll,hip,elbow,wrist=self.pose
        ref=np.r_[legs,0.,0.,roll,0.,hip,elbow,0.,-.1,self.grip_width,self.grip_width,wrist]
        Body.drive(self,ref,force)

    def approach(self,n,tail,roll=.01):
        for i in range(50):
            self.tick()
        for i in range(n+tail):
            ref=self.gait(i*.0204,self.d)
            ref[3::4]+=roll
            self.tick(ref*min(1.,(n+tail-i)/tail))
        for i in range(90):
            self.tick()

    def center(self):
        return (self.d.body('jaw0').xpos+self.d.body('jaw1').xpos)/2

    def waypoint(self,start,target,progress):
        return start+(target-start)*progress

    def move(self,target,n=50,settle=14):
        # Damped Jacobian feedback with gravity compensation.
        start=self.center()
        ids=self.idx[[10,12,13,18]]-1
        d=self.d
        j=np.empty((3,self.m.nv))
        for i in range(n+settle):
            u=min(1.,(i+1)/n)
            goal=self.waypoint(start,target,u*u*(3-2*u))
            mj.mj_jac(self.m,d,j,None,self.center(),self.m.body('wrist').id)
            mat=np.vstack((j[:,ids],[0.,.10,.10,.10]))
            q=d.qpos[ids+1]
            err=np.r_[goal-self.center(),.10*(-np.pi/2-q[1:].sum())]
            delta=np.linalg.solve(mat.T@mat+np.eye(4)*.0008,mat.T@err)
            self.pose=q+np.clip(delta,-.12,.12)+d.qfrc_bias[ids]/self.kp[[10,12,13,18]]
            self.tick()

    def close(self,closed):
        self.grip_width=.04 if closed else -.012
        for i in range(18):
            self.tick()

    def scan(self,renderer):
        renderer.update_scene(self.d,camera='overhead')
        image=renderer.render()
        r,g,b=image.astype(float).transpose(2,0,1)
        rows,cols=np.where((r>65)&(r>1.8*g)&(r>1.8*b))
        if len(rows)<90:
            raise ValueError('target obscured')
        pixel=2*(1.9-.935)*np.tan(np.deg2rad(21))/len(image)
        x=.98+(cols.mean()+.5-len(image)/2)*pixel
        y=.31-(rows.mean()+.5-len(image)/2)*pixel
        return np.array([x,y,.9])




class Stop(Exception):
    pass


def parse(text):
    if not re.fullmatch(r'(move|place) (the )?red cube (to|on) (the )?blue (pad|target)',text.strip().lower().rstrip('.')):
        raise ValueError('Expected: Move the red cube to the blue pad')
    return np.array([.92,.215,.9])


class Mission(Lab):
    def reset(self,**kw):
        super().reset(**kw)
        self.events=[]
        self.saving=False
        self.max_tilt=0.
        self.last=0
        self.switches=0
        self.readings=[]
        self.shots=[]
        self.contacts=[]
        self.stage=20
        rng=np.random.default_rng(kw['seed']+12000)
        self.d.qpos[-7:-5]+=rng.uniform(-.012,.012,2)
        mj.mj_forward(self.m,self.d)

    def mark(self,stage):
        self.stage=stage
        self.events.append([self.t,stage])

    def tick(self,legs=None,force=0):
        super().tick(legs,force)
        d=self.d
        tilt=float(np.degrees(np.arccos(np.clip(d.xmat[1,8],-1,1))))
        self.max_tilt=max(tilt,self.max_tilt)
        if not np.isfinite(d.qpos).all() or tilt>28 or d.qpos[2]<.64:
            raise Stop('balance')
        if self.stage==21:
            feet=d.contact.geom
            side=int(np.any(feet==self.m.body_geomadr[4]))-int(np.any(feet==self.m.body_geomadr[7]))
            if side:
                self.switches+=int(self.last!=0 and self.last!=side)
                self.last=side
        if self.saving:
            # Existing mesh has a single rigid hand. Export both pads and the cube.
            ids=[1,2,3,4,5,6,7,8,9,11,12,13,14,15]
            poses=np.column_stack((d.xpos[ids],d.xquat[ids]))
            self.frames.append(np.r_[self.seed,self.t,np.linalg.norm(force),tilt,self.stage,0,poses.ravel()])

    def observe(self,cam):
        try:
            p=self.scan(cam)
        except ValueError as exc:
            raise Stop(str(exc))
        if not (.81<p[0]<1.14 and .15<p[1]<.47):
            raise Stop('outside tray')
        self.readings.append(p.tolist())
        if self.saving:
            self.shots.append(cam.render().copy())
        return p

    def choose_walk(self,target):
        best=None
        options=[(71,.01),(73,0),(68,.004),(76,.006),(70,-.005),(74,.015),(79,.0),(72,-.012)]
        # Only try a tucked arm if all normal approaches failed.
        for i,(n,roll) in enumerate(options+[(71,.01)]):
            if i==len(options) and best and best[0]<=.12:
                break
            p=copy.copy(self)
            p.d=copy.copy(self.d)
            p.saving=False
            if i==len(options):
                p.pose=np.array([0.,.1,-.8,-.87])
            try:
                p.approach(n,14,roll)
            except Stop:
                continue
            local=p.d.xmat[1].reshape(3,3).T@(target-p.d.xpos[1])
            error=np.linalg.norm(local[:2]-[.365,.31])+.2*np.linalg.norm(p.d.qvel[:3])
            if best is None or error<best[0]:
                best=(error,n,roll,p.pose.copy())
            if error<.025:
                break
        if not best or best[0]>.12:
            raise Stop('no stable approach')
        self.pose=best[3]
        return best[1:3]

    def lift_height(self):
        return self.d.xpos[-1,2]

    def grasp(self,p):
        self.move(p+[0,0,.11])
        self.move(p+[0,0,.007])
        self.close(True)
        self.contacts.append([self.t,*self.grip()])
        if not all(self.grip()):
            raise Stop('missed contact')
        self.move(p+[0,0,.10])
        self.contacts.append([self.t,*self.grip()])
        if not all(self.grip()) or self.lift_height()<.955:
            raise Stop('lost lift')

    def disturbance(self,fault):
        return 35.,fault

    def execute(self,cam,target,fault):
        self.mark(20)
        p=self.observe(cam)
        self.mark(21)
        n,roll=self.choose_walk(p)
        self.approach(n,14,roll)
        if self.switches<2 or self.d.qpos[0]<.38:
            raise Stop('short approach')
        self.mark(22)
        self.move([.775,.35,1.065])
        p=self.observe(cam)
        self.mark(23)
        self.grasp(p)
        self.mark(24)
        # The harness independently injects a push and optionally opens both jaws.
        push,fault=self.disturbance(fault)
        if fault:
            self.grip_width=-.012
        for i in range(5):
            self.tick(force=[push,0.])
        self.mark(25)
        stable=0
        for i in range(getattr(self,"settle_budget",120)):
            self.tick()
            stable=stable+1 if self.d.xmat[1,8]>.9962 and np.linalg.norm(self.d.qvel[:6])<.12 else 0
            if stable>=20:
                break
        if stable<20:
            raise Stop('not settled')
        self.contacts.append([self.t,*self.grip()])
        if not all(self.grip()):
            self.mark(26)
            self.close(False)
            self.move([.775,.35,1.065])
            p=self.observe(cam)
            self.mark(27)
            self.grasp(p)
        self.mark(28)
        self.move(target+[0,0,.08])
        if hasattr(self,"release_height"):
            self.move(target+[0,0,self.release_height],n=24)
        if not all(self.grip()):
            raise Stop('transfer')
        self.close(False)
        self.move([.775,.35,1.065])
        self.mark(29)
        seen=self.observe(cam)
        distance=np.linalg.norm(self.d.xpos[-1]-target)
        if distance>.05 or np.linalg.norm(seen-target)>.05 or any(self.grip()) or np.linalg.norm(self.d.qvel[-6:])>.05:
            raise Stop('placement')
        self.mark(30)
        self.tick()

    def trial(self,cam,seed,text,fault=True,save=False):
        target=parse(text)
        self.reset(seed=seed)
        self.seed=seed
        self.saving=save
        try:
            self.execute(cam,target,fault)
            reason='complete'
        except Stop as exc:
            reason=str(exc)
        if self.frames:
            self.frames[-1][5]=1 if reason=='complete' else -1
        return dict(seed=seed,fault=fault,result=reason,contacts=self.contacts,events=self.events,readings=self.readings,
                    position=self.d.xpos[-1].tolist(),switches=self.switches,max_tilt=self.max_tilt,
                    ticks=self.t,sim_seconds=round(self.d.time,4))


COMMAND='Move the red cube to the blue pad'
