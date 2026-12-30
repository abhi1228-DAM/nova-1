"""Run the free-base MuJoCo balance controller in lockstep with Unreal."""
import argparse
import fcntl
import json
from pathlib import Path
import secrets
import subprocess
import sys
import time
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
REPORT=ROOT/'Reports'
BIPED=ROOT.parent.parent/'rl/biped'
sys.path.insert(0,str(BIPED))
from biped import Biped
from evaluate import policy


def episode(env,seed,actor,send=None):
    obs,_=env.reset(seed=seed)
    history=[]
    while True:
        action=actor(obs) if actor else np.zeros(4)
        obs,_,failed,end,info=env.step(action)
        tilt=float(np.degrees(info['tilt']))
        drift=100*info['drift']
        history.append((tilt,drift))
        force=float(np.linalg.norm(env.force)) if 51<=env.t<=55 else 0.
        status=-1 if failed else 0
        if end:
            status=1 if all(t<5 and d<10 for t,d in history[-50:]) else 2
        if send:
            poses=np.column_stack((env.d.xpos[1:],env.d.xquat[1:]))
            packet=np.r_[env.t,tilt,drift,force,status,poses.ravel()].astype('<f8')
            if packet.size!=54 or not np.isfinite(packet).all():
                raise ValueError('Invalid pose')
            send(packet)
        if failed or end:
            return dict(seed=seed,steps=env.t,status=status,force_N=round(float(np.linalg.norm(env.force)),3),
                        peak_deg=round(max(t for t,d in history),4),final_deg=round(tilt,4),drift_cm=round(drift,4))


def benchmark(actor):
    results={}
    for stress in (False,True):
        env=Biped(stress)
        rows=[{k:episode(env,i,a) for k,a in [('PD',None),('PPO',actor)]} for i in range(16000,16100)]
        for row in rows:
            if row['PD']['force_N']!=row['PPO']['force_N']:
                raise ValueError('Unpaired push')
        totals={name:dict(held=sum(r[name]['status']>0 for r in rows),
                          recovered=sum(r[name]['status']==1 for r in rows)) for name in ('PD','PPO')}
        results['double' if stress else 'standard']=dict(totals=totals,episodes=rows)
        print(totals,flush=True)
    (REPORT/'benchmark16.json').write_text(json.dumps(results,indent=2))


def live(env,seed,actor,wide=False,stance=False):
    token=secrets.token_hex(12)
    path=REPORT/(token+'.pose')
    tmp=path.with_suffix('.tmp')
    with (REPORT/'queue.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        proc=subprocess.Popen(['bash','Preview.command','-BalanceSession='+token]+(["-WideBrace"] if wide else [])+(["-Stance23"] if stance else []),cwd=ROOT)
        def send(packet):
            tmp.write_bytes(packet.tobytes())
            tmp.replace(path)
            limit=time.monotonic()+(120 if packet[0]==1 else 15)
            while path.exists():
                if proc.poll() is not None or time.monotonic()>limit:
                    raise RuntimeError('Unreal did not acknowledge pose '+str(packet[0]))
                time.sleep(.002)
        try:
            result=episode(env,seed,actor,send)
            code=proc.wait(timeout=45)
            log=(REPORT/'play.log').read_text(errors='replace')
            marker=f"BALANCE frame={result['steps']} "
            if code or 'BALANCE STOP' in log or not any(marker in line and f"status={result['status']}" in line for line in log.splitlines()):
                raise RuntimeError('Unverified Unreal result')
            print(json.dumps(result))
            (REPORT/('live23.json' if stance else 'live16.json')).write_text(json.dumps(result,indent=2))
        finally:
            tmp.unlink(missing_ok=True)
            path.unlink(missing_ok=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--seed',type=int,default=16000)
    parser.add_argument('--double',action='store_true')
    parser.add_argument('--benchmark',action='store_true')
    args=parser.parse_args()
    REPORT.mkdir(exist_ok=True)
    actor=policy(33)
    if args.benchmark:
        benchmark(actor)
    else:
        live(Biped(args.double),args.seed,actor)
