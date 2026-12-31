"""Paired trials, using the same instruction and push with or without jaw failure."""
import json
import sys
import numpy as np
import mujoco as mj
from mission29 import Mission,COMMAND,REPORT


def record(e,cam,seed=49000):
    r=e.trial(cam,seed,COMMAND,True,True)
    if r['result']!='complete' or len(e.shots)!=4 or not any(s==26 for _,s in r['events']):
        raise RuntimeError(str(r))
    samples=np.array(e.frames,dtype='<f8')
    if samples.shape!=(e.t,104) or not np.isfinite(samples).all():
        raise ValueError('Invalid replay')
    samples.tofile(REPORT/'show29.tmp')
    (REPORT/'show29.tmp').replace(REPORT/'show29.bin')
    (REPORT/'mission29.json').write_text(json.dumps(r,indent=2))
    import struct,zlib
    def chunk(k,b):
        return struct.pack('>I',len(b))+k+b+struct.pack('>I',zlib.crc32(k+b))
    for i,img in enumerate(e.shots):
        h,w,_=img.shape
        raw=b''.join(b'\0'+row.tobytes() for row in img)
        (REPORT/f'camera29-{i}.png').write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(raw))+chunk(b'IEND',b''))
    print(r,flush=True)


if __name__=='__main__':
    e=Mission()
    with mj.Renderer(e.m,height=320,width=320) as cam:
        record(e,cam)
        if '--bench' in sys.argv:
            rows=[]
            for seed in list(range(50000,50050))+list(range(51000,51050)):
                rows.append({name:e.trial(cam,seed,COMMAND,fault) for name,fault in [('push',False),('drop',True)]})
                if len(rows)%10==0:
                    print(len(rows),[sum(r[k]['result']=='complete' for r in rows) for k in ('push','drop')],flush=True)
            (REPORT/'paired29.json').write_text(json.dumps(rows,indent=2))
