from stable_baselines3 import PPO
from stable_baselines3.common.env_checker import check_env
from balance import Balance
import torch

if __name__ == '__main__':
    torch.set_num_threads(1)
    env = Balance()
    check_env(env)
    agent = PPO('MlpPolicy', env, seed=42, device='cpu', n_steps=512,
                batch_size=64, n_epochs=6, learning_rate=.001,
                policy_kwargs=dict(net_arch=[32,32]), verbose=0)
    agent.learn(total_timesteps=32768)
    agent.save('standing')
    print('Saved standing.zip')
