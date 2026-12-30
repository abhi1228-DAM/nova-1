"""Twelve-motor balance experiment. Only the harness knows the pulse duration."""
import copy
import json
from pathlib import Path
import xml.etree.ElementTree as ET
import numpy as np
import mujoco as mj
from stance23 import Stance, BIPED, Biped, policy, REPORT
from walk21 import Walker

MODEL=Path(__file__).with_name('response24.json')
# Hip spread, knee bend, pulse ticks, outward shoulder targets.
ACTIONS=[(0,0,0,0,0),(0,0,0,.2,1.3),(0,0,0,1.3,.2),
         (.25,.6,12,.25,1.1),(.4,.6,24,1.1,.3),(.4,.6,48,.3,1.2),
         (.25,.6,12,0,0),(.4,.6,48,0,0)]


class Body(Stance):
    def __init__(self):
        Biped.__init__(self,True)
        xml=ET.parse(BIPED/'biped.xml')
        for side in ('left','right'):
            body=xml.find(".//joint[@name='"+side+"_hip']/..")
            name=side+'_lateral'
            ET.SubElement(body,'joint',name=name,axis='1 0 0',range='-.6 .6')
            ET.SubElement(xml.find('actuator'),'motor',joint=name,ctrlrange='-50 50')
        for side,y in [('left','.27'),('right','-.27')]:
            name=side+'_shoulder'
            arm=ET.SubElement(xml.find(".//body[@name='torso']"),'body',name=side+'_arm',pos='0 '+y+' .37')
            ET.SubElement(arm,'joint',name=name,axis='1 0 0',range='-1.5 1.5')
            ET.SubElement(arm,'geom',type='capsule',fromto='0 0 0 0 0 -.55',size='.04',mass='.65',contype='1',conaffinity='1')
            ET.SubElement(xml.find('actuator'),'motor',joint=name,ctrlrange='-18 18')
        self.extend_model(xml)
        self.m=mj.MjModel.from_xml_string(ET.tostring(xml.getroot(),encoding='unicode'))
        self.d=mj.MjData(self.m)
        self.idx=self.m.jnt_qposadr[self.m.actuator_trnid[:,0]]
        self.mass=self.m.body_mass.copy()
        self.inertia=self.m.body_inertia.copy()
        self.kp=np.array([520,550,500,300]*2+[650,650,65,65])
        self.kd=np.array([24,20,18,12]*2+[30,30,5,5])

    def extend_model(self,xml):
        pass

    def drive(self,ref,force):
        d=self.d
        d.xfrc_applied[1,:2]=force
        for _ in range(5):
            d.ctrl[:]=self.kp*(ref-d.qpos[self.idx])-self.kd*d.qvel[self.idx-1]
            mj.mj_step(self.m,d)
        mj.mj_forward(self.m,d)
        self.t+=1

    def pulse_sample(self):
        return self.d.xfrc_applied[1,:2].copy()

    def predict(self,actor,prior):
        # First measured force sample, no access to the pulse end.
        measured=self.pulse_sample()
        if abs(measured[1])<75:
            return prior if prior in (0,1,2) else 0
        def score(action):
            total=0
            for remaining in (2,4,6):
                probe=copy.copy(self)
                probe.d=copy.copy(self.d)
                probe.choice=action
                worst=0
                for i in range(200-self.t):
                    probe.drive(probe.response(actor,None),measured if i<remaining else 0)
                    d=probe.d
                    tilt=np.arccos(np.clip(d.xmat[1,8],-1,1))
                    drift=np.linalg.norm(d.qpos[:2])
                    if tilt>.5 or drift>.45 or d.qpos[2]<.64:
                        break
                    if probe.t>150:
                        worst=max(worst,tilt/np.deg2rad(5),drift/.1)
                else:
                    total+=(2 if worst<1 else .25)-.01*worst
            return total+.02*(action==prior)
        return max(dict.fromkeys([prior,0,5,3,4,7]),key=score)

    def response(self,actor,selector):
        d=self.d
        if self.start is None and np.linalg.norm(d.qvel[:2])>.065:
            self.start=self.t
            self.side=int(d.qvel[1]<0)
            self.context=int(np.digitize(abs(d.qvel[1]),[.065,.105,.145,.185]))
            self.choice=selector[self.context]
            if len(selector)>5:
                self.choice=self.predict(actor,self.choice)
        ref=np.r_[np.tile(np.clip(actor(self.obs()),-1,1)*[.04,.03,.05,.04],2),0.,0.,0.,0.]
        if self.start is not None:
            age=self.t-self.start
            h,k,n,a,b=ACTIONS[self.choice]
            sign=1-2*self.side
            j=self.side*4
            if age<n:
                ref[8+self.side]=sign*h
                ref[j:j+4]=[-k*.5,k,-k*.5,-sign*.2]
            blend=np.clip((38-age)/20,0,1)
            ref[10:]=blend*np.array([a,-b] if not self.side else [b,-a])
        return ref


def run(e,actor,seed,selector,duration=None,send=None):
    e.reset(seed=seed)
    e.context=e.choice=-1
    if duration is None:
        duration=3+seed%5
    history=[]
    for i in range(200):
        ref=e.response(actor,selector)
        active=50<=i<50+duration
        e.drive(ref,e.force if active else 0)
        d=e.d
        tilt=float(np.degrees(np.arccos(np.clip(d.xmat[1,8],-1,1))))
        drift=float(np.linalg.norm(d.qpos[:2]))
        history.append((tilt,drift))
        failed=tilt>np.degrees(.5) or d.qpos[2]<.64 or drift>.45
        status=-1 if failed else 0
        if i==199 and not failed:
            status=1 if all(t<5 and r<.1 for t,r in history[-50:]) else 2
        if send:
            send(e,tilt,drift,float(np.linalg.norm(e.force)) if active else 0,status)
        if status:
            return dict(seed=seed,ticks=i+1,duration=duration,context=e.context,action=e.choice,
                        force=round(float(np.linalg.norm(e.force)),3),status=status,
                        peak=round(max(t for t,r in history),3),tilt=round(tilt,4),drift=round(drift,5))


def train():
    # Exhaustive contextual bandit with terminal rewards on paired random pushes.
    e=Body()
    actor=policy(33)
    scores=np.zeros((5,len(ACTIONS)))
    counts=np.zeros(5,int)
    for seed in range(27000,27150):
        for action in range(len(ACTIONS)):
            r=run(e,actor,seed,[action]*5)
            c=r['context']
            if c>=0:
                counts[c]+=int(action==0)
                scores[c,action]+={1:2,2:1,-1:0}[r['status']]-.001*r['peak']
    MODEL.write_text(json.dumps(dict(actions=scores.argmax(1).tolist(),counts=counts.tolist(),
                                      scores=scores.round(4).tolist()),indent=2))
    print(MODEL.read_text())


if __name__=='__main__':
    train()
