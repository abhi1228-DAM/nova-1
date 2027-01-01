"""Match the editor's grasp sequence to the controller record."""
import json
import math
from pathlib import Path
from check40 import ROOT


def verify(r,log,ordered=False):
    if r['result']!='complete' or r['order'] not in (['red','green'],['green','red']):
        return False
    if (not ordered and r['order'][0]==r['blocked']) or [x[1:] for x in r['contacts']]!=[[True,True]]*4:
        return False
    if not all(math.dist(r['positions'][3*i:3*i+3],[x,.21,.9])<=.05 for i,x in enumerate((.88,1.015))):
        return False
    start=f"NOVA40 seed {r['seed']} tick 1 force 0 result 0"
    end=f"NOVA40 seed {r['seed']} tick {r['ticks']} force 0 result 1"
    if start not in log:
        return False
    segment=log.rsplit(start,1)[1]
    if end not in segment:
        return False
    segment=segment.split(end)[0]
    for tick,stage in r['events']:
        if stage in (23,24,27,28,30):
            key=f'MISSION stage {stage} tick {tick+1}'
            if key not in segment:
                return False
            segment=segment.split(key,1)[1]
    return True


if __name__=='__main__':
    stage=Path((ROOT/'stage302.txt').read_text().strip())
    log=(stage/'Reports/Editor40.log').read_text(errors='replace')
    for line in reversed((ROOT/'live302.log').read_text().splitlines()):
        if line.startswith('{') and verify(json.loads(line),log):
            (ROOT/'verified302.json').write_text(json.dumps(json.loads(line),indent=2))
            print('Verified',json.loads(line)['seed'])
            break
    else:
        raise SystemExit('No matched sorting mission yet')
