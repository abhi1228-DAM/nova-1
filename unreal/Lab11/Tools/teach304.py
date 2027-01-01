"""Learn two object-relative transfer curves from one ordered grid demonstration."""
import itertools
import json
import math
import sys
import time
from pathlib import Path
import numpy as np
import mujoco as mj
from live40 import run
from sort302 import REPORT, Sort, COMMAND, NAMES

MEMORY=REPORT/'skills304'


def example(first=1):
    lines=[]
    for i in (first,1-first):
        x=1 if i else -1
        points=[(0,0),(0,1),(0,2),(x,2)]+[(x,j) for j in range(3,9)]+[(0,8),(0,9),(0,10)]
        lines.extend(f'{i},{a},{b}' for a,b in points)
    return '\n'.join(lines)+'\n'


def learn(text):
    if len(text)>8192:
        raise ValueError('Oversized demonstration')
    rows=[tuple(map(int,line.split(','))) for line in text.splitlines()]
    if any(len(r)!=3 for r in rows):
        raise ValueError('Invalid sample')
    curves={}
    for i,group in itertools.groupby(rows,key=lambda r:r[0]):
        path=np.array([r[1:] for r in group],dtype=float)
        if i not in (0,1) or i in curves or not 11<=len(path)<=256:
            raise ValueError('Expected two distinct cube paths')
        if tuple(path[0])!=(0,0) or tuple(path[-1])!=(0,10):
            raise ValueError('Incomplete stroke')
        steps=np.linalg.norm(np.diff(path,axis=0),axis=1)
        if (np.any(steps>1.42) or np.max(abs(path[:,0]))>4 or
                np.min(path[:,1])<0 or np.max(path[:,1])>10):
            raise ValueError('Invalid grid movement')
        distance=np.r_[0.,steps.cumsum()]
        keep=np.r_[True,steps>0]
        curves[i]=(distance[keep]/distance[-1],path[keep])
    if len(curves)!=2:
        raise ValueError('Missing cube')
    return curves


def retarget(curve,start,target,u):
    t,xy=curve
    lateral=np.interp(u,t,xy[:,0])
    progress=np.interp(u,t,xy[:,1])/10
    waypoint=start+(target-start)*progress
    waypoint[0]+=.005*lateral
    return waypoint


def remember(folder,text):
    learn(text)
    folder.mkdir(parents=True,exist_ok=True)
    name=str(time.time_ns())
    (folder/(name+'.csv')).write_text(text)
    select(folder,name)
    return name


def select(folder,name):
    if name!='example':
        if not name.isascii() or not name.isdecimal():
            raise ValueError('Use a saved numeric ID or example')
        learn((folder/(name+'.csv')).read_text())
    folder.mkdir(parents=True,exist_ok=True)
    tmp=folder/('selection-'+str(time.time_ns()))
    tmp.write_text(name)
    tmp.replace(folder/'current')


def recall(folder):
    name=(folder/'current').read_text() if (folder/'current').exists() else 'example'
    if name=='example':
        return name,example()
    if not name.isascii() or not name.isdecimal():
        raise ValueError('Invalid saved ID')
    return name,(folder/(name+'.csv')).read_text()


class Imitator(Sort):
    tracing=False

    def transfer(self,goal):
        self.tracing=True
        self.samples=[]
        try:
            super().transfer(goal)
            if self.saving:
                self.metrics.append(dict(cube=NAMES[self.selected],samples=len(self.samples),
                    rmse_mm=round(1000*math.sqrt(np.mean(np.square(self.samples))),3)))
        finally:
            self.tracing=False

    def waypoint(self,start,target,progress):
        if not self.tracing:
            return super().waypoint(start,target,progress)
        self.reference=retarget(self.curves[self.selected],start,target,progress)
        return self.reference

    def tick(self,legs=None,force=0):
        super().tick(legs,force)
        if self.tracing and self.saving:
            self.samples.append(float(np.linalg.norm(self.center()-self.reference)))

    def trial(self,cam,seed,text,fault=False,save=False):
        skill='example'
        if self.stream:
            folder=self.stream.path.parent
            incoming=folder/'teach304.csv'
            if incoming.exists():
                remember(MEMORY,incoming.read_text())
                incoming.unlink()
            skill,text=recall(MEMORY)
        self.curves=learn(text)
        self.requested=tuple(self.curves)
        self.metrics=[]
        if self.stream:
            (folder/'active303.txt').write_text(NAMES[self.requested[0]])
            (folder/'source304.txt').write_text('example' if skill=='example' else 'human')
        r=super().trial(cam,seed,COMMAND,False,save)
        r.update(skill=skill,requested=[NAMES[i] for i in self.requested],tracking=self.metrics)
        return r


def benchmark():
    robot=Imitator()
    rows=[]
    with mj.Renderer(robot.m,height=320,width=320) as cam:
        for seed in range(98000,98010):
            for i in (1,0):
                r=robot.trial(cam,seed,example(i),save=True)
                rows.append(r)
                print(seed,i,r['result'],r['tracking'],flush=True)
    (REPORT/'imitation304.json').write_text(json.dumps(rows,indent=2))


if __name__=='__main__':
    action=sys.argv[1]
    if action=='bench':
        benchmark()
    elif action=='list':
        print('Current:',recall(MEMORY)[0])
        for p in sorted(MEMORY.glob('*.csv')):
            print(p.stem,[NAMES[i] for i in learn(p.read_text())])
    elif action=='use':
        select(MEMORY,sys.argv[2])
        print('Selected for next mission:',sys.argv[2])
    else:
        run(Path(action),Imitator,92000)
