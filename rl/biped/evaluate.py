from pathlib import Path
import json
import numpy as np
from biped import Biped


def policy(seed):
    with np.load(Path(__file__).parent/f'actor_{seed}.npz', allow_pickle=False) as f:
        layers = [(f[f'w{i}'], f[f'b{i}']) for i in range(3)]
    def act(x):
        for i,(w,b) in enumerate(layers):
            x = w @ x + b
            if i < 2:
                x = np.tanh(x)
        return np.clip(x, -1, 1)
    return act


def benchmark(stress, act):
    e = Biped(stress)
    held = recovered = 0
    durations = []
    for seed in range(10000,10100):
        obs,_ = e.reset(seed=seed)
        history = []
        while True:
            obs,_,fail,end,info = e.step(act(obs))
            history.append((info['tilt'],info['drift']))
            if fail or end:
                break
        held += int(end)
        recovered += int(end and all(q < np.deg2rad(5) and d < .10 for q,d in history[-50:]))
        durations.append(e.t*.02)
    return dict(held=held, recovered=recovered, mean_seconds=round(float(np.mean(durations)),4))


if __name__ == '__main__':
    controllers = {'PD': lambda x:np.zeros(4)}
    controllers.update({str(i):policy(i) for i in [11,22,33]})
    print(json.dumps({case:{name:benchmark(stress, act) for name,act in controllers.items()}
                      for case,stress in [('standard',False),('stress',True)]},indent=2))
