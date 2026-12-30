"""Convert physical trajectories to the editor's 14-body playback format."""
import numpy as np
from push27 import trial,loaded,policy,REPORT
from getup27 import attempt


def record():
    out=[]
    for seed,side in [(45000,0),(45000,1),(45000,-1)]:
        frames=[]
        result=attempt(seed,side,frames)
        print(result,flush=True)
        for i,(pose,deg) in enumerate(frames):
            status=int(result['passed'])*2-1 if i==len(frames)-1 else 0
            out.append(np.r_[seed,i+1,0,deg,5+side,status,pose.ravel()])
    for seed,duration,kg in [(16000,5,0),(29094,7,.25)]:
        frames=[]
        env=loaded(kg)
        result=trial(env,policy(33),seed,duration,frames)
        print(seed,kg,result,flush=True)
        for i,(pose,deg,drift) in enumerate(frames):
            mapped=pose[[0,1,2,3,4,5,6,7,7,7,7,8,8,8]].copy()
            for j in (8,12):
                w,x,y,z=mapped[j,3:]
                mapped[j,:3]-=.245*np.array([2*(x*z+w*y),2*(y*z-w*x),1-2*(x*x+y*y)])
            force=np.linalg.norm(env.force) if 50<=i<50+duration else 0
            out.append(np.r_[seed,i+1,force,deg,8 if kg else 7,result if i==len(frames)-1 else 0,mapped.ravel()])
    x=np.array(out,dtype='<f8')
    if x.shape[1]!=104 or not np.isfinite(x).all():
        raise ValueError('Bad replay')
    path=REPORT/'show27.tmp'
    x.tofile(path)
    path.replace(REPORT/'show27.bin')
    print(len(x),'frames')


if __name__=='__main__':
    record()
