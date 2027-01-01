import json
from pathlib import Path
from live309 import trial,detect,np

def main():
    try:detect(np.zeros((400,400,3)),0)
    except ValueError:pass
    else:raise AssertionError('No target must stop the scan')
    rows=[]
    for seed in range(30900,30903):
        for shape in range(3):
            for cmd,t in [('tick',0),('push',.16),('open',2.6),('open',3.42)]:
                row=trial(shape,seed,lambda f:cmd if abs(f[1]-t)<.001 else 'tick')
                row.update(command=cmd,at=t)
                rows.append(row)
                print(seed,shape,cmd,t,row['recovered'],round(row['error_mm'],2),row['passed'],flush=True)
    Path('Reports/results309.json').write_text(json.dumps(rows,indent=2)+'\n')
    assert all(r['recovered'] for r in rows if r['command']=='open')
    assert all(r['passed'] for r in rows)
if __name__=='__main__':main()
