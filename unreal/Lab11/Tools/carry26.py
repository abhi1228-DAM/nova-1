"""Coupled arm, friction grasp and walking experiment."""
import xml.etree.ElementTree as ET
import numpy as np
import mujoco as mj
from autonomy25 import Autonomous,load_actor,policy,run,REPORT
from stride24 import Walker


class Carry(Autonomous):
    def extend_model(self,xml):
        add=ET.SubElement
        add(xml.find('worldbody'),'geom',name='step',type='box',pos='1 0 -.048',size='.30 .58 .05',contype='1',conaffinity='1')
        for name in ('left','right'):
            arm=xml.find(".//body[@name='"+name+"_arm']")
            upper=arm.find('geom')
            upper.set('fromto','0 0 0 0 0 -.245')
            upper.set('mass','.32')
            add(arm,'joint',name=name+'_pitch_arm',axis='0 1 0',range='-2 2')
            fore=add(arm,'body',name=name+'_fore',pos='0 0 -.245')
            add(fore,'joint',name=name+'_elbow',axis='0 1 0',range='-2.3 0')
            add(fore,'geom',type='capsule',fromto='0 0 0 0 0 -.235',mass='.30',size='.028',contype='1',conaffinity='1')
            for joint in ('_pitch_arm','_elbow'):
                add(xml.find('actuator'),'motor',joint=name+joint,ctrlrange='-18 18')
        hand=xml.find(".//body[@name='left_fore']")
        for i,sign in enumerate([-1,1]):
            pad=add(hand,'body',pos=f'{sign*.045} 0 -.325',name='jaw'+str(i))
            add(pad,'joint',type='slide',axis=f'{-sign} 0 0',range='0 .026',armature='.001',damping='2')
            add(pad,'geom',type='box',size='.006 .032 .033',mass='.03',friction='1.5 .01 .001',contype='1',conaffinity='1',name='pad'+str(i))
        cube=add(xml.find('worldbody'),'body',name='cargo',pos='.325 .27 .935')
        add(cube,'freejoint')
        add(cube,'geom',type='box',name='box',mass='.08',size='.035 .035 .035',contype='1',conaffinity='1',friction='1.5 .01 .001')
        for i in range(2):
            jaw=xml.find(".//body[@name='jaw"+str(i)+"']/joint")
            jaw.set('name','slide'+str(i))
            add(xml.find('actuator'),'motor',joint='slide'+str(i),ctrlrange='0 9')

    def __init__(self):
        super().__init__()
        self.kp=np.r_[self.kp,90,90,90,90,800,800]
        self.kd=np.r_[self.kd,6,6,6,6,4,4]
        self.planning=False

    def reset(self,**kwargs):
        super().reset(**kwargs)
        self.d.qpos[self.idx[13]]=-np.pi/2
        self.d.qpos[self.idx[16:]]=.004
        mj.mj_forward(self.m,self.d)
        self.frames=[]
        return self.obs(),{}

    def drive(self,ref,force):
        reach=min(1.,self.t/45)
        pitch=-.12*reach
        extended=np.r_[ref,pitch,-np.pi/2-pitch,.08*np.sin(.1*self.t),-.25*reach,.015,.015]
        super().drive(extended,force)

    def grip(self):
        ids=self.m.geom('box').id
        contacts=self.d.contact.geom
        return [any(set(pair)=={ids,self.m.geom('pad'+str(i)).id} for pair in contacts) for i in range(2)]
