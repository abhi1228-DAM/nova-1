import sys
import numpy as np
import torch
from stable_baselines3 import PPO
from stable_baselines3.common.env_checker import check_env
from biped import Biped

def train(seed):
    torch.set_num_threads(1)
    env = Biped()
    check_env(env)
    agent = PPO('MlpPolicy', env, seed=seed, device='cpu', n_steps=512,
                batch_size=64, n_epochs=5, learning_rate=.0007,
                policy_kwargs=dict(net_arch=[32, 32], log_std_init=-1.0))
    agent.learn(total_timesteps=32768)
    layers = [agent.policy.mlp_extractor.policy_net[i] for i in (0,2)] + [agent.policy.action_net]
    arrays = {}
    for i, layer in enumerate(layers):
        arrays[f'w{i}'] = layer.weight.detach().numpy()
        arrays[f'b{i}'] = layer.bias.detach().numpy()
    name = f'actor_{seed}.npz'
    np.savez(name, **arrays)
    from evaluate import policy
    act = policy(seed)
    obs,_ = env.reset(seed=777)
    for i in range(100):
        a = act(obs)
        np.testing.assert_allclose(a, agent.predict(obs, deterministic=True)[0], atol=1e-5)
        obs,_,f,t,_ = env.step(a)
        if f or t:
            obs,_ = env.reset(seed=778+i)
    print(seed, 'trained and verified')

if __name__ == '__main__':
    for seed in (map(int, sys.argv[1:]) if sys.argv[1:] else [11,22,33]):
        train(seed)
