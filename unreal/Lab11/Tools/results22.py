import json
from pathlib import Path


def summary(rows):
    b=[r for r in rows if r['balance']]
    info=dict(trials=len(rows),started=len(b))
    for k in ['baseline','adaptive']:
        info[k]=dict(arrived=sum(x[k]['arrived'] for x in b),
                     early_stop=sum(x[k]['steps']<200 and not x[k]['arrived'] for x in b),
                     tilt_over_30=sum(x[k]['peak_deg']>30 for x in b))
    info['gained']=sum(not x['baseline']['arrived'] and x['adaptive']['arrived'] for x in b)
    info['lost']=sum(x['baseline']['arrived'] and not x['adaptive']['arrived'] for x in b)
    return info

if __name__=='__main__':
    print(summary(json.loads((Path(__file__).resolve().parents[1]/'Evidence/V22/paired.json').read_text())))
