"""Fixed-base six-channel design study. Simulation only."""
import copy
import json
from pathlib import Path
import xml.etree.ElementTree as ET
import mujoco as mj
import numpy as np
from mission29 import Mission, REPORT

DESIGN = Path(__file__).resolve().parents[3]/'hardware'/'tabletop.xml'


class Design(Mission):
    def extend_model(self, xml):
        super().extend_model(xml)
        tree = copy.deepcopy(xml)
        world = tree.find('worldbody')
        torso = world.find("body[@name='torso']")
        arm = torso.find("body[@name='left_arm']")
        arm.set('pos','.55 .27 1.18')
        world.remove(torso)
        world.insert(1,arm)
        ET.SubElement(world,'geom',name='column',type='box',pos='.46 .27 .59',
                      size='.04 .04 .59',contype='1',conaffinity='1')
        ET.SubElement(world,'geom',name='mount',type='box',pos='.505 .27 1.18',
                      size='.045 .035 .035')
        tree.getroot().set('model','NOVA tabletop study')
        joints = {j.get('name') for j in arm.iter('joint')}
        motors = tree.find('actuator')
        for motor in list(motors):
            if motor.get('joint') not in joints:
                motors.remove(motor)
        ET.indent(tree)
        self.design = tree


class Bench:
    center = Mission.center
    close = Mission.close
    scan = Mission.scan

    def __init__(self):
        self.m = mj.MjModel.from_xml_path(str(DESIGN))
        self.d = mj.MjData(self.m)
        self.ids = self.m.jnt_qposadr[self.m.actuator_trnid[:,0]]
        self.kp = np.array([65,90,90,800,800,55])
        self.kd = np.array([5,6,6,4,4,4])
        assert [self.m.joint(j).name for j in self.m.actuator_trnid[:,0]] == [
            'left_shoulder','left_pitch_arm','left_elbow','slide0','slide1','wrist_pitch']

    def tick(self):
        d = self.d
        ref = np.r_[self.pose[:3],self.grip_width,self.grip_width,self.pose[3]]
        for _ in range(5):
            d.ctrl[:] = self.kp*(ref-d.qpos[self.ids])-self.kd*d.qvel[self.ids]
            mj.mj_step(self.m,d)
        mj.mj_forward(self.m,d)

    def move(self,target):
        start = self.center()
        ids = self.ids[[0,1,2,5]]
        j = np.empty((3,self.m.nv))
        for i in range(64):
            u = min(1.,(i+1)/50)
            goal = start+(target-start)*u*u*(3-2*u)
            mj.mj_jac(self.m,self.d,j,None,self.center(),self.m.body('wrist').id)
            mat = np.vstack((j[:,ids],[0.,.1,.1,.1]))
            q = self.d.qpos[ids]
            err = np.r_[goal-self.center(),.1*(-np.pi/2-q[1:].sum())]
            delta = np.linalg.solve(mat.T@mat+np.eye(4)*.0008,mat.T@err)
            self.pose = q+np.clip(delta,-.12,.12)+self.d.qfrc_bias[ids]/self.kp[[0,1,2,5]]
            self.tick()

    def pads(self):
        cube = self.m.geom('box').id
        return [any(set(c.geom)=={cube,self.m.geom('pad'+str(i)).id} for c in self.d.contact)
                for i in range(2)]

    def trial(self,cam,seed,drop=False):
        d = self.d
        mj.mj_resetData(self.m,d)
        self.pose = np.array([0.,0.,-1.35,-.22])
        self.grip_width = -.012
        d.qpos[self.ids[[0,1,2,5]]] = self.pose
        d.qpos[-7:-5] += np.random.default_rng(seed).uniform(-.012,.012,2)
        mj.mj_forward(self.m,d)
        home = np.array([.775,.35,1.065])
        target = np.array([.92,.215,.9])
        self.move(home)
        p = self.scan(cam)
        self.move(p+[0,0,.11])
        self.move(p+[0,0,.007])
        self.close(True)
        self.move(p+[0,0,.10])
        grip = self.pads()
        height = float(d.qpos[-5])
        first = all(grip) and height>.955
        if drop:
            self.close(False)
            self.move(home)
            if any(self.pads()) or d.qpos[-5]>.92:
                return dict(seed=seed,passed=False,reason='drop not observed')
            p = self.scan(cam)
            self.move(p+[0,0,.11])
            self.move(p+[0,0,.007])
            self.close(True)
            self.move(p+[0,0,.10])
        recovered = all(self.pads()) and d.qpos[-5]>.955
        self.move(target+[0,0,.08])
        held = all(self.pads())
        self.close(False)
        self.move(home)
        err = float(np.linalg.norm(d.qpos[-7:-4]-target))
        seen = float(np.linalg.norm(self.scan(cam)-target))
        ok = first and recovered and held and not any(self.pads()) and max(err,seen)<.05
        return dict(seed=seed,drop=drop,recovered=bool(recovered),lift=height,grip=grip,error=err,camera_error=seen,passed=ok)


if __name__=='__main__':
    Design().design.write(DESIGN)
    e = Bench()
    with mj.Renderer(e.m,height=320,width=320) as cam:
        rows = []
        for mass in (.06,.08,.10):
            cargo = e.m.body('cargo')
            cargo.inertia[:] *= mass / float(cargo.mass[0])
            cargo.mass[0] = mass
            mj.mj_setConst(e.m,e.d)
            for drop in (False,True):
                group = [dict(e.trial(cam,s,drop),mass=mass) for s in range(81000,81020)]
                print(mass,drop,sum(r['passed'] for r in group),flush=True)
                rows.extend(group)
    print(rows[0],sum(r['passed'] for r in rows))
    (REPORT/'tabletop.json').write_text(json.dumps(rows,indent=2))
