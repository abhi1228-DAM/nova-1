"""Add two actuated lateral hips to the standing model."""
import copy
import json
import sys
import xml.etree.ElementTree as ET
import mujoco as mj
import numpy as np
from balance16 import BIPED, Biped, episode, live, policy, REPORT

class Stance(Biped):
    def __init__(self,stress=True,actor=None):
        super().__init__(stress)
        xml=ET.parse(BIPED/'biped.xml')
        for side in ('left','right'):
            body=xml.find(".//joint[@name='"+side+"_hip']/..")
            name=side+'_lateral'
            ET.SubElement(body,'joint',name=name,axis='1 0 0',range='-.6 .6')
            ET.SubElement(xml.find('actuator'),'motor',joint=name,ctrlrange='-50 50')
        self.m=mj.MjModel.from_xml_string(ET.tostring(xml.getroot(),encoding='unicode'))
        self.d=mj.MjData(self.m)
        self.idx=self.m.jnt_qposadr[self.m.actuator_trnid[:,0]]
        self.kp=np.array([520,550,500,300]*2+[650,650])
        self.kd=np.array([24,20,18,12]*2+[30,30])
        self.actor=actor

    def reset(self,**kw):
        self.start=None
        self.plan=(0,0,0,0)
        self.side=0
        self.excursion=0.
        return super().reset(**kw)

    def choose(self,force):
        # Assume a 100 ms pulse after observing its first 20 ms.
        self.start=self.t
        self.side=int(force[1]<0)
        sign=1-2*self.side
        choices=[self.plan]+[(sign*h,.6,n,-sign*.2)
                            for h,n in ((.25,12),(.4,24),(.4,48),(.18,12))]
        def score(plan):
            probe=copy.copy(self)
            probe.d=copy.copy(self.d)
            probe.plan=plan
            peak=0.
            tail=[]
            for k in range(149):
                o=probe.obs()
                _,_,failed,_,info=probe.advance(self.actor(o),force if k<4 else np.zeros(2))
                if failed:
                    return (2,-k)
                peak=max(peak,info['tilt'])
                tail.append(max(np.degrees(info['tilt'])/5,info['drift']/.10))
            return (int(max(tail[-50:])>=1),max(tail[-50:])+.2*peak+.03*(plan!=choices[0]))
        self.plan=min(choices,key=score)

    def obs(self):
        d=self.d
        j=self.idx[:8]
        return np.r_[d.xmat[1,6:8]*8,d.qvel[3:5],d.qvel[:2],
                     d.qpos[j]*6,d.qvel[j-1]*.3].astype(np.float32)

    def step(self,action):
        measured=self.d.xfrc_applied[1,:2].copy()
        if self.actor and self.start is None and abs(measured[1])>65:
            self.choose(measured)
        return self.advance(action,self.force if 50<=self.t<55 else np.zeros(2))

    def advance(self,action,force):
        d=self.d
        ref=np.r_[np.tile(np.clip(action,-1,1)*[.04,.03,.05,.04],2),0.,0.]
        angle,knee,length,ankle=self.plan
        if self.start is not None and self.t-self.start<length:
            j=self.side*4
            ref[8+self.side]=angle
            ref[j+1]=knee
            ref[j]=-knee*.5
            ref[j+2]=-knee*.5
            ref[j+3]=ankle
        d.xfrc_applied[1,:2]=force
        for _ in range(5):
            d.ctrl[:]=np.clip(self.kp*(ref-d.qpos[self.idx])-self.kd*d.qvel[self.idx-1],-50,50)
            mj.mj_step(self.m,d)
        mj.mj_forward(self.m,d)
        self.excursion=max(self.excursion,abs(d.xpos[4+3*self.side,1])-.117)
        self.t+=1
        tilt=float(np.arccos(np.clip(d.xmat[1,8],-1,1)))
        drift=float(np.linalg.norm(d.qpos[:2]))
        failed=bool(tilt>.5 or d.qpos[2]<.64 or drift>.45)
        return self.obs(),0.,failed,self.t>=200 and not failed,dict(tilt=tilt,drift=drift)


def trial(env,seed,actor):
    result=episode(env,seed,actor)
    if isinstance(env,Stance):
        result.update(plan=env.plan,lateral_cm=round(float(env.excursion)*100,3))
    return result


if __name__=='__main__':
    a=policy(33)
    envs=dict(original=Biped(True),neutral=Stance(),adaptive=Stance(actor=a))
    if '--bench' in sys.argv:
        rows=[]
        for seed in range(26000,26100):
            rows.append({k:trial(e,seed,a) for k,e in envs.items()})
        (REPORT/'paired23.json').write_text(json.dumps(rows,indent=2))
    else:
        print({k:trial(e,16000,a) for k,e in envs.items()},flush=True)
        if '--live' in sys.argv:
            live(envs['adaptive'],16000,a,stance=True)
            result=json.loads((REPORT/'live23.json').read_text())
            if result['status']!=1 or result['force_N']!=129.782:
                raise RuntimeError('Standing recovery failed')
