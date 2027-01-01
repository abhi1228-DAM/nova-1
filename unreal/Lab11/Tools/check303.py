"""Cross-check the English request, HUD order, grip events and both placements."""
import json
from pathlib import Path
from check302 import ROOT, verify
from order303 import parse_order, NAMES


def matched(r,log):
    names=[NAMES[i] for i in parse_order(r['instruction'])]
    if r['requested']!=names or r['order']!=names:
        return False
    picks=[(t,s) for t,s in r['events'] if s in (23,27)]
    if [s for t,s in picks]!=[23 if n=='red' else 27 for n in names]:
        return False
    if r['blocked']==names[0] and picks[0][0]<574:
        return False
    hud=f"ORDER303 {r['seed']} "+' THEN '.join(names).upper()
    return hud in log and verify(r,log.rsplit(hud,1)[1],ordered=True)


if __name__=='__main__':
    stage=Path((ROOT/'stage303.txt').read_text().strip())
    log=(stage/'Reports/Editor40.log').read_text(errors='replace')
    valid=[]
    for line in (ROOT/'live303.log').read_text().splitlines():
        if line.startswith('{') and matched(json.loads(line),log):
            valid.append(json.loads(line))
    if not valid:
        raise SystemExit('No confirmed ordered mission yet')
    (ROOT/'verified303.json').write_text(json.dumps(valid,indent=2))
    print('Verified',[(r['seed'], r['order']) for r in valid[-4:]])
