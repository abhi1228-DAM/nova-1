"""Independent seed set. Run with python Tools/test_grip308.py from Lab11."""
import json
from pathlib import Path
import numpy as np
from grip308 import trial

rows=[]
for seed in range(31800,31810):
    for shape in range(3):
        for drop in (False,True):
            r,f=trial(shape,seed,drop,True)
            frames=np.asarray(f)
            assert frames.shape==(400,42) and np.isfinite(frames).all()
            assert np.allclose(np.linalg.norm(frames[:,8:12],axis=1),1.)
            assert np.all(np.diff(frames[:,1])>0)
            if drop and r['recovered']:
                assert np.where(frames[:,3])[0][0]<np.where(frames[:,4])[0][0]
            rows.append(r)
folder=Path('Reports')
folder.mkdir(exist_ok=True)
(folder/'heldout308.json').write_text(json.dumps(rows,indent=2)+'\n')
print(sum(r['passed'] for r in rows),'of',len(rows),'passed')
print(sum(r['recovered'] for r in rows),'recoveries')
print('Maximum error in mm',max(r['error_mm'] for r in rows))
if not all(r['passed'] for r in rows):
    raise SystemExit('Missed placements recorded in Reports/heldout308.json')
