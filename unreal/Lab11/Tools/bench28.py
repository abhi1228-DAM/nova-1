"""Paired floor recovery and continuous-interruption experiments."""
from resume28 import Session,collidable,mission,REPORT,json
from pathlib import Path


def validated(r):
    events=r['events']
    keys=[(name,index) for _,name,index in events]
    if not r['completed'] or [i for tag,i in keys if tag=='confirmed']!=[0,1,2]:
        return False
    required=[('confirmed',0),('push',1),('pause',1),('floor',1),('stable',1),
              ('resume',1),('reach',1),('confirmed',1),('confirmed',2)]
    for key in keys:
        if required and key==required[0]:
            required.pop(0)
    return not required


if __name__=='__main__':
    rows=[]
    for seed in range(48000,48030):
        r,_=mission(seed)
        r['verified']=validated(r)
        rows.append(r)
        if len(rows)%5==0:
            print('tasks',len(rows),sum(x['verified'] for x in rows),flush=True)
    (REPORT/'tasks28.json').write_text(json.dumps(rows,indent=2))
    rows=[]
    for ref in json.loads((Path(__file__).resolve().parents[1]/'Evidence/V27/contact27.json').read_text()):
        e=collidable(ref['seed'],ref['side'])
        session=Session(e)
        ok=session.recover()
        rows.append(dict(seed=ref['seed'],side=ref['side'],old=ref['passed'],passed=ok,
                         events=session.events,final=float(e.d.qpos[2])))
        if len(rows)%10==0:
            print('floor',len(rows),sum(x['passed'] for x in rows),flush=True)
    (REPORT/'floor28.json').write_text(json.dumps(rows,indent=2))
