"""Offline comparison of recorded telemetry. No commands or device I/O."""
import json,sys,math
from pathlib import Path
import numpy as np
from passive import audit, TABLE, FULL

def number(x):
    if type(x) not in (float,int) or not math.isfinite(x):
        raise ValueError('Non-finite or missing numeric reading')
    return x

def calibrate(rows):
    if len(rows)<6:raise ValueError('At least six calibration points required')
    a=np.array([[number(r[k]) for k in ('u','v','x_mm','y_mm')] for r in rows])
    x=np.column_stack((a[:,:2],np.ones(len(a))))
    def fit(mask):
        m,_,rank,_=np.linalg.lstsq(x[mask],a[mask,2:],rcond=None)
        if rank<3 or np.linalg.matrix_rank(m[:2])<2:raise ValueError('Degenerate calibration')
        return m
    residuals=[]
    for i in range(len(a)):
        pred=x[i]@fit(np.arange(len(a))!=i)
        residuals.append(float(np.linalg.norm(pred-a[i,2:])))
    return dict(pixel_to_mm=fit(slice(None)).tolist(),worst_leave_one_out_mm=max(residuals))

def review(log):
    profile=log['profile']
    names={'tabletop':TABLE,'humanoid':FULL}[profile]
    rows=log['samples']
    report=audit(map(json.dumps,rows),profile)
    report['source']=log['source']
    if log['source'] not in ('synthetic','simulation','recorded'):raise ValueError('Missing provenance')
    report['physical_verification']='requires independent review'
    report['calibration']=calibrate(log['points'])
    errors=[];temps=[];currents=[];tilts=[]
    held=False;lost=False;recoveries=losses=0
    for r in rows:
        if set(r['predicted'])!=set(names):raise ValueError('Joint mapping mismatch')
        errors.append([number(r['predicted'][j])-r['positions'][j] for j in names])
        temps.append(number(r['max_temp_c']))
        currents.append(abs(number(r['current_a'])))
        if profile=='humanoid':
            tilts.append(math.hypot(number(r['roll_deg']),number(r['pitch_deg'])))
        if type(r['grip'])!=bool or type(r['carrying'])!=bool:raise ValueError('Missing grip state')
        if not r['carrying']:held=lost=False
        elif r['grip']:
            if lost:recoveries+=1
            held=True;lost=False
        elif held:
            losses+=1;held=False;lost=True
    report.update(rmse_by_joint=dict(zip(names,np.sqrt(np.mean(np.square(errors),axis=0)).tolist())),
                  peak_temp_c=max(temps),peak_abs_current_a=max(currents),losses=losses,
                  reacquisitions=recoveries,unrecovered=losses-recoveries)
    if tilts:report['max_tilt_deg']=max(tilts)
    return report

if __name__=='__main__':
    print(json.dumps(review(json.loads(Path(sys.argv[1]).read_text())),indent=2,allow_nan=False))
