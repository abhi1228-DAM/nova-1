"""Match a learned order and two transfer measurements to a live editor log."""
import json
import math
from check302 import verify, ROOT
from pathlib import Path


def matched(r,log):
    if r['order']!=r['requested'] or len(r['tracking'])!=2:
        return False
    if [m['cube'] for m in r['tracking']]!=r['order']:
        return False
    if not all(m['samples']==64 and math.isfinite(m['rmse_mm']) for m in r['tracking']):
        return False
    hud=f"ORDER303 {r['seed']} "+' THEN '.join(r['order']).upper()
    return hud in log and verify(r,log.rsplit(hud,1)[1],ordered=True)


if __name__=='__main__':
    stage=Path((ROOT/'stage304.txt').read_text().strip())
    log=(stage/'Reports/Editor40.log').read_text(errors='replace')
    valid=[]
    for line in (ROOT/'live304.log').read_text().splitlines():
        if line.startswith('{') and matched(json.loads(line),log):
            valid.append(json.loads(line))
    if not valid:
        raise SystemExit('No completed demonstration replay matched yet')
    (ROOT/'verified304.json').write_text(json.dumps(valid,indent=2))
    print('Verified',[(r['seed'],r['skill'],r['order']) for r in valid[-4:]])
