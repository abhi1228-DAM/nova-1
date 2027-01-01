"""Separate seeds plus external control and policy regression checks."""
import json
from pathlib import Path
from delivery40 import train,trial

def main():
    q=train()
    assert q[0].argmax(1).tolist()==[1,1,1,1]
    for state in q[1:4]:
        assert state.argmax(1).tolist()==[1,0,0,0]
    rows=[]
    for seed in range(41000,41003):
        for shape in range(3):
            for mode in ['normal','release']:
                history=[]
                def command(frame):
                    assert len(frame)==49
                    history.append(frame)
                    if mode=='release' and frame[42]==2 and frame[46]==1 and frame[3]==0:return 'open'
                    return 'tick'
                r=trial(shape,seed,q,command)
                r['mode']=mode
                r['trajectory_ok']=all(f[47]>=0 and 0<=f[44]<=.64 for f in history) and all(
                    0<=b[44]-a[44]<.006 for a,b in zip(history,history[1:]))
                rows.append(r)
    Path('Reports/heldout40.json').write_text(json.dumps(rows,indent=2)+chr(10))
    print(sum(x['passed'] for x in rows),'/',len(rows),'passed')
    assert all(x['passed'] and x['trajectory_ok'] and (x['mode']=='normal' or x['recovered']) for x in rows)

if __name__=='__main__':main()
