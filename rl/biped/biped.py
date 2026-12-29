"""NOVA-1 free-base, eight-joint standing test. SI units."""
from pathlib import Path
import gymnasium as gym
import mujoco as mj
import numpy as np


class Biped(gym.Env):
    def __init__(self, stress=False):
        self.m = mj.MjModel.from_xml_path(str(Path(__file__).with_name('biped.xml')))
        self.d = mj.MjData(self.m)
        self.mass = self.m.body_mass.copy()
        self.inertia = self.m.body_inertia.copy()
        self.stress = stress
        self.action_space = gym.spaces.Box(-1., 1., (4,), np.float32)
        self.observation_space = gym.spaces.Box(-np.inf, np.inf, (22,), np.float32)

    def obs(self):
        d = self.d
        return np.r_[d.xmat[1, 6:8]*8, d.qvel[3:5], d.qvel[:2],
                     d.qpos[7:]*6, d.qvel[6:]*.3].astype(np.float32)

    def reset(self, *, seed=None, options=None):
        super().reset(seed=seed)
        m, d, rng = self.m, self.d, self.np_random
        scale = rng.uniform(.8, 1.2)
        m.body_mass[1] = self.mass[1]*scale
        m.body_inertia[1] = self.inertia[1]*scale
        m.geom_friction[:, 0] = rng.uniform(.45, 1.1)
        mj.mj_setConst(m, d)
        mj.mj_resetData(m, d)
        d.qvel[3:5] = rng.uniform(-.08, .08, 2)
        angle = rng.uniform(0, 2*np.pi)
        self.force = rng.uniform(25, 75)*(2 if self.stress else 1)*np.array([np.cos(angle), np.sin(angle)])
        self.t = 0
        mj.mj_forward(m, d)
        return self.obs(), {}

    def step(self, action):
        d = self.d
        # Shared references for both legs. The zero action is the PD baseline.
        ref = np.tile(np.clip(action, -1, 1)*[.04,.03,.05,.04], 2)
        kp = np.tile([520,550,500,300], 2)
        kd = np.tile([24,20,18,12], 2)
        d.xfrc_applied[1, :2] = self.force if 50 <= self.t < 55 else 0
        for _ in range(5):
            d.ctrl[:] = np.clip(kp*(ref-d.qpos[7:])-kd*d.qvel[6:], -50, 50)
            mj.mj_step(self.m, d)
        mj.mj_forward(self.m,d)
        self.t += 1
        tilt = float(np.arccos(np.clip(d.xmat[1,8], -1, 1)))
        drift = float(np.linalg.norm(d.qpos[:2]))
        failed = bool(tilt > .5 or d.qpos[2] < .64 or drift > .45)
        reward = 1 - 8*tilt**2 - 2*drift**2 - .02*np.sum(d.qvel[3:5]**2) - .0001*np.sum(d.ctrl**2) - 5*failed
        return self.obs(), float(reward), failed, self.t >= 200 and not failed, dict(tilt=tilt, drift=drift)
