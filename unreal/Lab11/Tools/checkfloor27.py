import json
from pathlib import Path
import numpy as np
import mujoco as mj
from floor27 import model,controls
from rise26 import prone
from solve27 import servo


def verify(e,trace=None):
    d,m=e.d,servo(e)
    seq=np.array(json.loads(Path(__file__).with_name('rise27.json').read_text()))
    targets=controls(seq[None])[0]
    initial=d.qpos[:7].copy()
    heights=[]
    upright=[]
    speeds=[]
    limits=m.actuator_forcerange
    for step,ref in enumerate(np.pad(targets,((0,500),(0,0)))):
        if np.any(d.xfrc_applied) or np.any(d.qfrc_applied):
            raise ValueError('External assistance')
        d.ctrl[:]=ref
        mj.mj_step(m,d)
        if np.any(d.actuator_force<limits[:,0]-1e-6) or np.any(d.actuator_force>limits[:,1]+1e-6):
            raise ValueError("Torque cap exceeded")
        heights.append(d.qpos[2])
        upright.append(d.xmat[1,8])
        speeds.append(np.linalg.norm(d.qvel[:6]))
        if trace is not None and step%5==0:
            trace.append(np.column_stack((d.xpos[1:],d.xquat[1:])).ravel().tolist())
    return dict(start=float(initial[2]),peak=float(max(heights)),final=float(heights[-1]),
                up=float(min(upright[-250:])),speed=float(max(speeds[-250:])),
                passed=bool(initial[2]<.2 and min(heights[-250:])>.76 and
                            min(upright[-250:])>np.cos(np.deg2rad(5)) and max(speeds[-250:])<.1))


if __name__=='__main__':
    print('original',verify(prone()))
    print('extended',verify(model()))
