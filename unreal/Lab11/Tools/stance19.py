"""V1.19 alternative geometry, with unchanged V1.16 controller and test criteria."""
from balance16 import Biped, REPORT, episode, live, policy
import sys,json

def wide(stress):
    env=Biped(stress)
    for i,side in ((2,1),(5,-1)):
        env.m.body_pos[i,1]=side*.18
    return env

if __name__=='__main__':
    REPORT.mkdir(exist_ok=True)
    actor=policy(33)
    if '--benchmark' in sys.argv:
        rows=[]
        for stress in (False,True):
            baseline=Biped(stress)
            variant=wide(stress)
            for seed in range(17000,17100):
                rows.append(dict(double=stress,original=episode(baseline,seed,actor),wide=episode(variant,seed,actor)))
            print(stress,[sum(r[k]['status']==1 for r in rows[-100:]) for k in ('original','wide')],flush=True)
        for env in [Biped(True),wide(True)]:
            print(episode(env,16000,actor))
        (REPORT/'stance19.json').write_text(json.dumps(rows))
    else:
        live(wide(True),16000,actor,wide=True)
