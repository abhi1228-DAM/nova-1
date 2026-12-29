from lab import run
from multiprocessing import Pool

def score(p):
    return sum(run('terrain',i,params=p)['ok'] for i in range(20))

if __name__=='__main__':
    ps = [(p,v,.25,.09,b,0.) for p in (0.,.25,.45) for v in (.06,.14,.22) for b in (.02,.08,.16)]
    with Pool(5) as pool:
        print(sorted(zip(pool.map(score,ps),ps),reverse=True)[:6])
