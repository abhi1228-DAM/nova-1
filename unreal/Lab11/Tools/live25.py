"""Stream nine rigid body poses from the same simulation throughout."""
import fcntl
import secrets
import subprocess
import time
import argparse
import json
import numpy as np
from balance16 import ROOT,REPORT,policy
from bench25 import loaded,load_actor,run
from cross25 import cross
from stride24 import Walker


def mission(seed=29094):
    e=loaded()
    actor=policy(33)
    actions=load_actor()
    token=secrets.token_hex(12)
    path=REPORT/(token+'.pose')
    tmp=path.with_suffix('.tmp')
    with (REPORT/'queue.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        proc=subprocess.Popen(['bash','Preview.command','-BalanceSession='+token,'-Body24','-Cross25'],cwd=ROOT)

        def send(env,tilt,distance,push,status,obstacle=-1.5,stage=0):
            d=env.d
            if env.t<=200 and status:
                status=0 if status==1 else -1
            poses=np.column_stack((d.xpos[1:],d.xquat[1:]))
            packet=np.r_[env.t,tilt,100*distance,push,status,poses.ravel(),obstacle,stage].astype('<f8')
            if packet.size!=70 or not np.isfinite(packet).all():
                raise ValueError('Invalid whole-body pose')
            tmp.write_bytes(packet.tobytes())
            tmp.replace(path)
            deadline=time.monotonic()+(120 if env.t==1 else 15)
            while path.exists():
                if proc.poll() is not None or time.monotonic()>deadline:
                    raise RuntimeError(f'Missing acknowledgement at {env.t}')
                time.sleep(.002)
        try:
            result=run(e,actor,seed,actions,5 if seed==16000 else None,send)
            gait=cross(e,actor,Walker(),send) if result['status']==1 else None
            code=proc.wait(timeout=45)
            lines=[line.split('CROSS25 ')[1] for line in (REPORT/'play.log').read_text(errors='replace').splitlines() if 'CROSS25 frame=' in line]
            record=dict(balance=result,gait=gait,events=lines)
            print(record)
            if code or not gait or not gait['arrived'] or not lines or not lines[-1].startswith(f'frame={e.t} ') or not lines[-1].endswith('status=1'):
                raise RuntimeError('Mission unsuccessful')
            (REPORT/f'live25-{seed}.json').write_text(json.dumps(record,indent=2))
        finally:
            path.unlink(missing_ok=True)
            tmp.unlink(missing_ok=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--seed',type=int,default=29094)
    mission(parser.parse_args().seed)
