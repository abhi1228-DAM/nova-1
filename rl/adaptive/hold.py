from lab import run
from multiprocessing import Pool
def check(k):
    return k,sum(run('crossing',i,hold=k)['ok'] for i in range(30))
if __name__=='__main__':
    with Pool(5) as pool: print(pool.map(check,[0.,.1,.2,.3,.35,.4,.5,.6]))
