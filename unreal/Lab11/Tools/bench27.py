from push27 import loaded,policy,load_actor,trial,run,REPORT,json,np


def bench(start):
    a=policy(33)
    choose=load_actor()
    rows=[]
    for seed in range(start,start+100):
        duration=int(np.random.default_rng(seed+5000).integers(3,8))
        row=dict(seed=seed,duration=duration)
        for key,kg in [('adaptive',0),('loaded',.25)]:
            e=loaded(kg)
            old=run(e,a,seed,choose,duration)
            trace=[]
            new=trial(e,a,seed,duration,trace)
            assert round(float(np.linalg.norm(e.force)),3)==old['force']
            row[key]=dict(previous=old['status'],current=new,force=old['force'],
                          steps=len(trace),tilt=trace[-1][1],drift=trace[-1][2])
        rows.append(row)
        if len(rows)%10==0:
            print(start,len(rows),[(sum(r[k]['previous']==1 for r in rows),
                 sum(r[k]['current']==1 for r in rows)) for k in ('adaptive','loaded')],flush=True)
    (REPORT/f'paired27-{start}.json').write_text(json.dumps(rows,indent=2))


if __name__=='__main__':
    bench(34000)
    bench(46000)
