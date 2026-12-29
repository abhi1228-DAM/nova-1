import numpy as np
from stable_baselines3 import PPO
from evaluate import policy
from balance import Balance

if __name__ == '__main__':
    agent = PPO.load('standing', device='cpu')
    layers = [agent.policy.mlp_extractor.policy_net[i] for i in [0,2]] + [agent.policy.action_net]
    arrays = {}
    for i, layer in enumerate(layers):
        arrays[f'w{i}'] = layer.weight.detach().numpy()
        arrays[f'b{i}'] = layer.bias.detach().numpy()
    np.savez('weights.npz', **arrays)
    predict = policy()
    env = Balance()
    for seed in range(100):
        x,_ = env.reset(seed=seed)
        np.testing.assert_allclose(predict(x), agent.predict(x, deterministic=True)[0], atol=1e-5)
    print('100 inference checks passed')
