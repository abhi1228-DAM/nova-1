"""Acceleration-triggered response with a PPO macro policy."""
import copy
import json
from pathlib import Path
import numpy as np
from body24 import Body, run, policy, REPORT

WEIGHTS=Path(__file__).with_name('actor25.json')


def load_actor():
    w,b,v,c=[np.array(x) for x in json.loads(WEIGHTS.read_text())]
    return lambda x:int(np.argmax(v@np.tanh(w@x+b)+c))


class Autonomous(Body):
    def reset(self,**kw):
        obs,info=super().reset(**kw)
        self.prev=None
        self.features=None
        self.estimated=np.zeros(2)
        return obs,info

    def response(self,actor,selector):
        if self.start is None:
            d=self.d
            if self.prev is not None:
                acc=(d.qvel[:2]-self.prev)/.02
                if np.linalg.norm(acc)>2.0:
                    self.start=self.t
                    self.side=int(acc[1]<0)
                    self.context=int(np.digitize(abs(acc[1]),[3,5,7,9]))
                    self.features=np.r_[acc[0]/8,abs(acc[1])/8,abs(d.qvel[3])*10,d.qvel[4]*10,
                                        d.xmat[1,6:8]*30]
                    self.choice=selector(self.features)
                    if getattr(self,'planning',False):
                        self.estimated=self.estimate()
                        self.choice=self.predict(actor,self.choice)
            self.prev=d.qvel[:2].copy()
            if self.start is None:
                self.before=copy.copy(d)
                self.before.xfrc_applied[:]=0
                self.reference=np.r_[np.tile(np.clip(actor(self.obs()),-1,1)*[.04,.03,.05,.04],2),np.zeros(4)]
                return self.reference
        return super().response(actor,None)

    def pulse_sample(self):
        return self.estimated

    def estimate(self):
        # Fit the observed velocity change using counterfactual calibration pulses.
        def velocity(f):
            p=copy.copy(self)
            p.d=copy.copy(self.before)
            p.drive(self.reference,f)
            return p.d.qvel[:2].copy()
        zero=velocity([0,0])
        gain=np.column_stack([velocity(f)-zero for f in ([100,0],[0,100])])
        return np.clip(100*np.linalg.lstsq(gain,self.d.qvel[:2]-zero,rcond=None)[0],-180,180)
