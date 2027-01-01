"""Two free cubes and a moving obstacle over a destination."""
import copy
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np
import mujoco as mj
from live40 import Interactive, run
from mission29 import COMMAND, REPORT, Stop

X = (.88, 1.015)
NAMES = ('red', 'green')


def choose(pending, gate):
    clear = [i for i in sorted(pending) if np.linalg.norm(gate[:2]-[X[i],.21])>.115]
    return clear[0] if clear else None


class Sort(Interactive):
    def extend_model(self, xml):
        super().extend_model(xml)
        w = xml.find('worldbody')
        red = w.find("body[@name='cargo']")
        red.set('pos','.88 .383 .901')
        green = copy.deepcopy(red)
        green.set('name','second')
        green.set('pos','1.015 .324 .901')
        green.find('geom').set('name','green')
        green.find('geom').set('rgba','.01 1 .02 1')
        w.append(green)
        pad = w.find("geom[@name='blue_pad']")
        pad.set('pos','.88 .21 .865')
        ET.SubElement(w,'geom',name='second_pad',type='cylinder',pos='1.015 .21 .865',
                      size='.05 .0002',rgba='.55 .02 1 1',contype='0',conaffinity='0')
        gate=ET.SubElement(w,'body',name='gate',mocap='true',pos='.88 .04 .892')
        ET.SubElement(gate,'geom',name='barrier',type='box',size='.034 .034 .025',
                      rgba='1 .85 .01 1',contype='1',conaffinity='1')

    def reset(self,**kw):
        super().reset(**kw)
        rng=np.random.default_rng(kw['seed'])
        self.d.qpos[-14:-12]+=rng.uniform(-.008,.008,2)
        self.lane=kw['seed']%2
        self.order=[]
        self.selected=0
        self.collision=False
        self.d.mocap_pos[0]=[X[self.lane],.04,.892]
        mj.mj_forward(self.m,self.d)

    def publish(self,row):
        self.stream.width=114
        second=self.d.body('second')
        super().publish(np.r_[row,second.xpos,second.xquat,self.d.mocap_pos[0]])

    def tick(self,legs=None,force=0):
        u=np.clip(min((self.t-215)/55,(590-self.t)/55),0,1)
        self.d.mocap_pos[0,1]=.04+.17*u
        super().tick(legs,force)
        other=self.m.geom(('green','box')[self.selected]).id
        if self.stage in (23,27,24,28):
            for pair in self.d.contact.geom:
                if other in pair and any(0 < self.m.geom_bodyid[g] < 15 for g in pair):
                    raise Stop('other cube contact')
        if self.m.geom('barrier').id in self.d.contact.geom:
            self.collision=True
            raise Stop('obstacle '+str(self.t)+' '+str([c.geom.tolist() for c in self.d.contact if self.m.geom('barrier').id in c.geom]))

    def locate(self,cam,i):
        cam.update_scene(self.d,camera='overhead')
        r,g,b=cam.render().astype(float).transpose(2,0,1)
        mask=(r>20)&(r>1.8*g)&(r>2*b) if i==0 else (g>65)&(g>2*r)&(g>2*b)
        rows,cols=np.indices(mask.shape)
        roi=(rows<170) if self.stage!=29 else (rows>175)&(rows<247)
        roi &= (cols<145) if i==0 else (cols>=145)
        y,x=np.where(mask & roi)
        if len(x)<90:
            raise Stop('obscured')
        p=2*.965*np.tan(np.deg2rad(21))/len(r)
        return np.array([.98+(x.mean()+.5-len(r)/2)*p,.31-(y.mean()+.5-len(r)/2)*p,.9])

    def lift_height(self):
        return self.d.body(("cargo","second")[self.selected]).xpos[2]

    def grip(self):
        obj=self.m.geom(('box','green')[self.selected]).id
        return [any(set(c.geom)=={obj,self.m.geom('pad'+str(j)).id} for c in self.d.contact) for j in range(2)]

    def execute(self,cam,target,fault):
        self.mark(21)
        focus=(self.locate(cam,0)+self.locate(cam,1))/2+[.015,-.04,0]
        try:
            n,roll=self.choose_walk(focus)
        except Stop:
            # Full-route previews below still have to pass every motion check.
            n,roll=71,.01
        plans=[(n,roll,.49), (n,roll,.28), (71,.01,.4), (73,0,.46),
               (68,.004,.28), (76,.006,.46), (74,.015,.30), (70,-.005,.45)]
        plans.extend((k,r,h) for k in (72,75,69,78) for r in (.012,0.,-.008) for h in (.48,.28))
        for plan in plans:
            sim=copy.copy(self)
            sim.d=copy.copy(self.d)
            sim.events,sim.order,sim.readings,sim.contacts=[],[],[],[]
            sim.saving=False
            sim.stream=None
            try:
                sim.sort(cam,*plan)
            except Stop:
                continue
            return self.sort(cam,*plan)
        raise Stop('no clear route')

    def trial(self,cam,seed,text,fault=False,save=False):
        result=super().trial(cam,seed,text,False,save)
        result.update(order=self.order,blocked=NAMES[self.lane],positions=self.d.qpos[[-14,-13,-12,-7,-6,-5]].tolist())
        if save and not self.frames:
            # Display the stopped initial pose without advancing physics.
            ids=[1,2,3,4,5,6,7,8,9,11,12,13,14,15]
            poses=np.column_stack((self.d.xpos[ids],self.d.xquat[ids]))
            self.frames.append(np.r_[seed,0,0,0,21,-1,poses.ravel()])
        return result

    def transfer(self,goal):
        self.move(goal+[0,0,.08])

    def sort(self,cam,n,roll,home_y):
        self.approach(n,14,roll)
        if self.switches<2 or self.d.qpos[0]<.38:
            raise Stop('short approach')
        home=np.array([.775,home_y,1.065])
        self.move(home)
        pending={0,1}
        while pending:
            self.mark(25)
            for _ in range(300):
                eligible=pending if not getattr(self,"requested",()) else {self.requested[len(self.order)]}
                i=choose(eligible,self.d.mocap_pos[0])
                if i is not None:
                    break
                self.tick()
            else:
                raise Stop('blocked')
            self.selected=i
            self.order.append(NAMES[i])
            self.mark(23 if i==0 else 27)
            p=self.locate(cam,i)
            self.readings.append(p.tolist())
            self.move(p+[0,0,.16])
            self.grasp(p)
            self.mark(28 if i==0 else 24)
            goal=np.array([X[i],.21,.9])
            self.transfer(goal)
            self.move(goal+[.012,0,.08 if i else .025],n=24)
            if not all(self.grip()):
                raise Stop('transfer')
            self.close(False)
            self.move(goal+[.018,0,.145])
            self.move(home)
            pending.remove(i)
        self.mark(29)
        for i,body in enumerate(('cargo','second')):
            goal=np.array([X[i],.21,.9])
            if max(np.linalg.norm(self.locate(cam,i)-goal),np.linalg.norm(self.d.body(body).xpos-goal))>.05:
                raise Stop('placement')
        if np.linalg.norm(self.d.qvel[-12:])>.05:
            raise Stop('unsettled objects')
        self.mark(30)
        self.tick()


if __name__=='__main__':
    if len(sys.argv)>1:
        run(Path(sys.argv[1]),Sort,92000)
    else:
        e=Sort()
        rows=[]
        with mj.Renderer(e.m,height=320,width=320) as cam:
            for seed in [92000,92001,92002,92003]+list(range(96000,96030)):
                r=e.trial(cam,seed,COMMAND,False,True)
                rows.append(dict(seed=seed,result=r['result'],order=e.order,blocked=NAMES[e.lane],
                                 contacts=r['contacts'],ticks=e.t,
                                 positions=e.d.qpos[[-14,-13,-12,-7,-6,-5]].tolist()))
                print(seed,r['result'],e.order,flush=True)
        (REPORT/'sort302.json').write_text(json.dumps(rows,indent=2))
