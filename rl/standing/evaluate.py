import json
import numpy as np
from balance import Balance

def policy(path='weights.npz'):
    with np.load(path, allow_pickle=False) as f:
        layers = [(f[f'w{i}'], f[f'b{i}']) for i in range(3)]
    def predict(x):
        for i, (weight, bias) in enumerate(layers):
            x = weight @ x + bias
            if i < 2:
                x = np.tanh(x)
        return np.clip(x, -1, 1)
    return predict

def benchmark(control, stress=False):
    env = Balance()
    held, settled, durations, costs, finals = 0, 0, [], [], []
    start = 20000 if stress else 10000
    for seed in range(start,start+100):
        x, _ = env.reset(seed=seed)
        if stress:
            env.push *= 4
        history = []
        while True:
            x, _, failed, ended, _ = env.step(control(x))
            history.append(abs(float(env.data.qpos[0])))
            costs.append(float(env.data.ctrl[0])**2)
            if failed or ended:
                break
        durations.append(env.tick*.02)
        if not failed:
            held += 1
            settled += int(max(history[-50:]) < np.deg2rad(3))
            finals.append(np.rad2deg(np.mean(history[-50:])))
    return dict(held=held, settled=settled, mean_seconds=round(float(np.mean(durations)),3),
                survivor_last_second_mae_deg=round(float(np.mean(finals)),3) if finals else None,
                rms_torque_nm=round(float(60*np.sqrt(np.mean(costs))),3))

def pd(x):
    return [-(360*x[0]/6+110*x[1]/2)/60]

if __name__ == '__main__':
    results = {k:benchmark(c) for k,c in [('passive',lambda x:[0]),('pd',pd),('ppo',policy())]}
    print(json.dumps(results,indent=2))
