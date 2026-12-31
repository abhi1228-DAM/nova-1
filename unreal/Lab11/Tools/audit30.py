"""Cross-check saved research records without a graphics context."""
from collections import Counter
from pathlib import Path
import json

DATA = Path(__file__).resolve().parents[1]/'Evidence'/'Research30'


def check(rows, arm):
    if Counter(r['seed'] for r in rows) != Counter(range(77000,77030)):
        raise ValueError('Wrong mission cohort')
    expected = Counter((s,m,d) for s in range(81000,81020)
                       for m in (.06,.08,.10) for d in (True,False))
    if Counter((r['seed'],r['mass'],r['drop']) for r in arm)!=expected:
        raise ValueError('Incomplete paired arm cohort')
    for r in rows:
        if not r['passed']:
            continue
        f = r['floor']
        if not (r['result']=='complete' and f['height']<=.35 and f['up']<=.5
                and f['stable_steps']>=250 and r['switches']>=2
                and abs(r['ticks']*.02-r['sim_seconds'])<1e-6
                and [c[1:] for c in r['contacts']]==[[True,True]]*2+[[False,False]]+[[True,True]]*2
                and [x[1] for x in r['events']]==[31,32,33]+list(range(20,31))):
            raise ValueError(f"Mission evidence mismatch at {r['seed']}")
    for r in arm:
        if r['passed'] and not (all(r['grip']) and r['lift']>.955 and r['recovered']
                                and 0<=r['error']<.05 and 0<=r['camera_error']<.05):
            raise ValueError('Arm evidence mismatch')
    return Counter(r['result'] for r in rows), sum(r['passed'] for r in arm)


if __name__=='__main__':
    print(check(*(json.loads((DATA/file).read_text()) for file in ('unified.json','tabletop.json'))))
