"""Validate the three camera observations from each saved Unreal run."""
from pathlib import Path
from itertools import permutations
import json
import math
import sys


def require(ok,reason):
    if not ok:
        raise ValueError(reason)


def verify(layout,trace,receipt):
    require(len(trace)==5,'Incomplete trace')
    require(f"CELL END phase=8 scans=3 steps={trace[3]['step']+1}" in receipt,'Missing terminal acknowledgement')
    completed=set()
    expected={i:[.18,(1-layout.index(str(i)))*.14] for i in range(3)}
    results=[]
    for n in range(3):
        scan=trace[[0,1,3][n]]
        if n:
            action=trace[2*n]
            item=action['item']
            require(item in (0,1) and item not in completed,'Duplicate or unsupported pickup')
            require(.11<=action['lift_m']<=.15,'Lift out of range')
            require(0<=action['error_m']<=.006,'Large placement error')
            expected[item][0]=.32
            completed.add(item)
            results.append(action)
        for i in range(3):
            require(math.dist(scan['centres_m'][str(i)],expected[i])<=.006,'Unexpected camera position')
    return results


def suite(folder):
    all_actions=[]
    for order in permutations('012'):
        layout=''.join(order)
        trace=json.loads((folder/(layout+'.json')).read_text())
        receipt=(folder/(layout+'.log')).read_text()
        all_actions.extend(verify(layout,trace,receipt))
    return dict(layouts=6,placements=len(all_actions),min_lift_cm=100*min(a['lift_m'] for a in all_actions),
                max_camera_error_mm=1000*max(a['error_m'] for a in all_actions))


if __name__=='__main__':
    print(json.dumps(suite(Path(sys.argv[1]))))
