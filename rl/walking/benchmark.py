"""Evaluate paired scenarios. Distances exclude failed episodes in survivor metrics."""
from walk import ROOT, BASE, rollout, json, np


def evaluate(p, seconds):
    rows = [rollout(p, seed, seconds) for seed in range(30000,30100)]
    ok = [r for r in rows if r['held']]
    def median(field):
        return round(float(np.median([r[field] for r in ok])),4) if ok else None
    return dict(held=len(ok), walking=sum(r['x']>=seconds*.2 and r['switches']>=seconds for r in ok),
                median_forward_m=median('x'),median_switches=median('switches'),
                median_contact_motion_m=median('contact_motion'))


if __name__=='__main__':
    trained = json.loads((ROOT/'gait.json').read_text())
    print(json.dumps({name:evaluate(params,t) for name,params,t in
                      [('initial_4s',BASE,4),('trained_4s',trained,4),('trained_10s',trained,10)]},indent=2))
