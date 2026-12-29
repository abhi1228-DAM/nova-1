# V1.2 · Can a learned ankle controller recover from a push?

This standalone MuJoCo experiment uses an inverted pendulum shaped like a standing robot. Both feet are fixed to the world. The legs and torso move together around one ankle axis. There is no foot slip, side-to-side motion, walking or connection to the Unreal rig.

## Reproduce the experiment

Tested with Python 3.13.7 on Apple Silicon using CPU training. From rl/standing run

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest -v
python evaluate.py
python stress.py
```

To learn a new policy locally, run the following commands. Export replaces weights.npz, so use a separate working copy to preserve the original. Only load your own training checkpoint.

```bash
python train.py
python export.py
python evaluate.py
python stress.py
```

## Read the code in this order

1. **stand.xml** defines the 14 kg rigid body, gravity, damping and the motor. Five 4 ms physics steps per decision give 50 decisions per second.
2. **balance.py** resets pitch between ±0.14 radians and angular velocity between ±0.2 rad/s. The policy sees [6 × pitch, 2 × angular velocity]. A clipped action from −1 to 1 applies up to ±60 Nm. At 1.5 seconds a sudden angular velocity change of either sign disturbs the body. The controller gets no warning.
3. **train.py** uses Stable-Baselines3 PPO with two 32-unit hidden layers, seed 42 and 32,768 control steps. The per-step reward is 1 − 5θ² − 0.12ω² − 0.025a², with a further 5-point penalty on failure. This favours survival, small tilt, low speed and moderate effort. It does not measure electrical energy.
4. **export.py** saves the actor as numeric arrays and checks 100 predictions against PyTorch. **evaluate.py** applies the learned mean action without exploration. The comparison controller uses torque = −360θ − 110ω with the same saturation.
5. **test_balance.py** checks reproducible resets, saturation, failure, push timing and episode length. If the body falls immediately, check torque sign and radians first. If results change, check the seed, weights and package versions.

## Recorded results

Held means remaining below 0.45 radians of absolute tilt for five seconds. Settled also requires staying within 3 degrees throughout the last second. All survivors settled in these runs. RMS torque is pooled across executed control steps, including partial trials.

| Trial family | Controller | Held / 100 | RMS torque (Nm) |
|---|---|---:|---:|
| Standard | No torque | 0 | 0 |
| Standard | PD | 100 | 6.174 |
| Standard | PPO | 100 | 7.433 |
| Stress | PD | 71 | 21.012 |
| Stress | PPO | 71 | 21.389 |

[Standard results](results.json) use seeds 10000–10099 with velocity jumps of 0.15–0.45 rad/s. [Stress results](stress.json) use seeds 20000–20099 and jumps of 0.60–1.80 rad/s. Controllers share initial conditions within each family. The passive baseline generally falls before the push.

PPO learned a useful response. PD matched its survival rate with lower RMS torque. One training seed cannot establish general superiority. Next, vary mass and damping across held-out cases, repeat training with multiple seeds and test a free base with actual foot contacts.
