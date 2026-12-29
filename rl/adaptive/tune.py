from lab import *
from multiprocessing import Pool
def score(par):
    r=[run('crossing',i,params=par) for i in range(6)]
    return sum(s['ok']*4 + s['time']*.25 - s['collision']*4+min(2.5,s['x']) for s in r)
if __name__=='__main__':
    rng=np.random.default_rng(9)
    mean=np.array([.8,.25,.3,.1,.0,.025])
    std=np.array([.45,.13,.2,.08,0,.035])
    with Pool(6) as pool:
        for _ in range(5):
            batch=rng.normal(mean,std,(20,6))
            scores=pool.map(score,batch)
            elite=batch[np.argsort(scores)[-5:]]
            mean,std=elite.mean(0),elite.std(0)
            print(max(scores),elite[-1],flush=True)
