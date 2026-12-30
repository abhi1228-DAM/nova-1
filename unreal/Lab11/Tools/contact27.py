"""Sensitivity test for limb-to-limb collision on the simulated floor task."""
import json
from floor27 import model,REPORT
from getup27 import attempt


def collidable(seed,side):
    e=model(seed,side)
    # Re-enable nonadjacent link contacts after the initial drop has settled.
    e.m.geom_conaffinity[2:]=3
    e.m.body_conaffinity[1:]=3
    e.m.geom_contype[1]=0
    e.m.geom_conaffinity[1]=0
    return e


if __name__=='__main__':
    rows=[]
    for side in [0,1,-1]:
        for seed in range(45000,45020):
            rows.append(attempt(seed,side,factory=collidable))
        print(side,sum(r['passed'] for r in rows if r['side']==side),flush=True)
    (REPORT/'contact27.json').write_text(json.dumps(rows,indent=2))
