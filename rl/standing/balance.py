from pathlib import Path
import gymnasium as gym
import mujoco as mj
import numpy as np

class Balance(gym.Env):
    """Rigid body on a fixed ankle axle. Positive torque increases pitch."""
    def __init__(self):
        self.model = mj.MjModel.from_xml_path(str(Path(__file__).with_name('stand.xml')))
        self.data = mj.MjData(self.model)
        self.observation_space = gym.spaces.Box(-np.inf, np.inf, (2,), np.float32)
        self.action_space = gym.spaces.Box(-1., 1., (1,), np.float32)

    def observe(self):
        return np.array([self.data.qpos[0]*6, self.data.qvel[0]*2], dtype=np.float32)

    def reset(self, *, seed=None, options=None):
        super().reset(seed=seed)
        mj.mj_resetData(self.model, self.data)
        self.data.qpos[0], self.data.qvel[0] = self.np_random.uniform([-.14,-.2],[.14,.2])
        self.push = self.np_random.choice([-1,1])*self.np_random.uniform(.15,.45)
        self.tick = 0
        mj.mj_forward(self.model, self.data)
        return self.observe(), {}

    def step(self, action):
        a = float(np.clip(action[0], -1, 1))
        self.data.ctrl[0] = a
        if self.tick == 75:
            self.data.qvel[0] += self.push
        mj.mj_step(self.model, self.data, nstep=5)
        self.tick += 1
        q, v = self.data.qpos[0], self.data.qvel[0]
        failed = bool(abs(q) >= .45)
        reward = 1.0 - 5*q*q - .12*v*v - .025*a*a - 5*failed
        return self.observe(), float(reward), failed, self.tick >= 250 and not failed, {}
