"""Verify a completed live trial against the corresponding Unreal log segment."""
import json
import re
from check40 import ROOT


def verify(record, log):
    seed = record['seed']
    n = record['ticks']
    start = f'NOVA40 seed {seed} tick 1 force 190 result 0'
    end = f'NOVA40 seed {seed} tick {n} force 0 result 1'
    if start not in log or record['result']!='complete' or record['applied']!=[35, True]:
        return False
    segment = log.split(start)[-1]
    if end not in segment:
        return False
    segment = segment.split(end)[0]
    stages = list(map(int,re.findall(r'MISSION stage (\d+)',segment)))
    forces = re.findall(fr'NOVA40 seed {seed} tick (\d+) force (\d+) result 0',segment)
    f = record['floor']
    expected = [32,33,21,22,23,24,25,26,27,28,30]
    return (f['height']<=.35 and f['up']<=.5 and f['stable_steps']>=250
            and [int(t) for t,v in forces if v=='190']==[2,3,4,5,6]
            and sum(v=='35' for t,v in forces)==5 and stages==expected
            and [c[1:] for c in record['contacts']]==[[True,True]]*2+[[False,False]]+[[True,True]]*2)


if __name__=='__main__':
    folder = ROOT.parent
    stage = (ROOT/'stage30.txt').read_text().strip()
    log = (folder/stage/'Reports/Editor40.log').read_text(errors='replace')
    for line in reversed((ROOT/'live30.log').read_text().splitlines()):
        if line.startswith('{') and verify(json.loads(line),log):
            row=json.loads(line)
            (ROOT/'verified30.json').write_text(json.dumps(row,indent=2))
            print('Verified',row['seed'],row['ticks'])
            break
    else:
        raise SystemExit('No matched full recovery mission yet')
