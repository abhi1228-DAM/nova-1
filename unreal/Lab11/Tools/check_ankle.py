"""Compare the native Unreal controller with the stored NumPy policy."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import numpy as np

root=Path(__file__).resolve().parents[1]
with TemporaryDirectory() as tmp:
    exe=Path(tmp)/'ankle'
    src=r'''
#include "Ankle.h"
#include <cstdio>
int main(){
    double q,v;
    while(std::scanf("%lf %lf",&q,&v)==2)
        std::printf("%.15g\n",NovaAnkle::Action(q,v));
}
'''
    subprocess.run(['clang++','-std=c++17','-I',str(root/'Source/NovaMotion'),'-x','c++','-','-o',str(exe)],input=src,text=True,check=True)
    x=np.random.default_rng(15).uniform([-.14,-.45],[.14,.45],size=(100,2))
    data=''.join(f'{q} {v}\n' for q,v in x)
    actual=np.fromstring(subprocess.check_output([exe],input=data,text=True),sep=' ')
    z=x*np.array([6.,2.])
    with np.load(root.parent.parent/'rl/standing/weights.npz',allow_pickle=False) as f:
        for i in range(3):
            z=z@f[f'w{i}'].T+f[f'b{i}']
            if i<2:
                z=np.tanh(z)
    expected=z[:,0].clip(-1,1)
    np.testing.assert_allclose(actual,expected,atol=1e-7,rtol=0)
    print('100 policy checks passed. Maximum absolute error',abs(actual-expected).max())
