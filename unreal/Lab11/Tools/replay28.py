"""Record the full interrupted task, including motion before and after recovery."""
import numpy as np
from resume28 import mission,REPORT
from bench28 import validated


def record(seed=48000):
    r,frames=mission(seed,save=True)
    if not validated(r):
        raise RuntimeError('Selected trial did not complete')
    events=r['events']
    rows=[]
    for frame in frames:
        t,push,deg,index=frame[:4]
        last=[name for tick,name,_ in events if tick<=t*5][-1]
        if index==2:
            phase=15
        elif last=='floor':
            phase=13
        elif last=='pause':
            phase=12
        elif last=='push':
            phase=11
        elif any(name=='resume' and tick<=t*5 for tick,name,_ in events):
            phase=14
        else:
            phase=9+index
        rows.append(np.r_[seed,t,push,deg,phase,0,frame[4:]])
    rows[-1][5]=1
    x=np.array(rows,dtype='<f8')
    if x.shape[1]!=104 or not np.isfinite(x).all():
        raise ValueError('Bad motion data')
    x.tofile(REPORT/'show28.tmp')
    (REPORT/'show28.tmp').replace(REPORT/'show28.bin')
    print(r,len(x))


if __name__=='__main__':
    record()
