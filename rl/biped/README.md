# NOVA-1 V1.3 · Push recovery with foot contact

Can learned joint targets improve on a fixed standing posture? On these trials, the difference was small. Do not replace the baseline on this evidence alone.

## Results from 800 simulated episodes

Each cell gives trials held / trials recovered out of 100. The same 100 cases are reused across controllers and paired across disturbance levels. They are not 800 independent scenarios.

| Controller | Standard push | Double push |
| --- | ---: | ---: |
| PD alone | 98 / 98 | 42 / 42 |
| PPO + PD, seed 11 | 98 / 98 | 43 / 40 |
| PPO + PD, seed 22 | 98 / 98 | 43 / 42 |
| PPO + PD, seed 33 | 98 / 98 | 44 / 44 |

Held means surviving four seconds without exceeding 0.5 rad torso tilt, dropping the hip below 0.64 m or drifting beyond 0.45 m. Recovered additionally requires tilt below 5 degrees and horizontal hip drift below 10 cm throughout the final second. Seed 11 illustrates why these measures differ. Three strong-push episodes stayed upright without meeting the recovery criterion. See results.json for durations.

## Reproduce

Tested on Linux with Python 3.12 and CPU training. Run from rl/biped. The evaluation reads numeric NumPy arrays with pickle disabled. The three actor files are inference weights, not resumable optimiser states.

    python3 -m venv .venv
    source .venv/bin/activate
    python -m pip install -r requirements.txt
    python -m unittest -v
    python evaluate.py

For fresh training in a separate copy, run the following. This replaces the actor files. Exact results can vary by platform.

    python train.py 11 22 33
    python evaluate.py > new-results.json

## Study guide

1. Open biped.xml. The pelvis has six unrestrained degrees of freedom. Each leg adds hip pitch, knee pitch, ankle pitch and ankle roll. The 33 cm thighs and 40 cm shins follow the Unreal proportions. Only the two box feet have ground contacts. Other body collisions are omitted. No arms or stepping planner are included.
2. In biped.py follow reset. Torso assembly mass and inertia scale together from 80 to 120 percent. Sliding friction ranges from 0.45 to 1.10. Small initial angular velocities vary by trial. A horizontal force of 25–75 N at the torso centre of mass acts for 100 ms starting at one second. Stress doubles it. The evaluation uses seeds 10000–10099.
3. Follow step. Every 20 ms the actor sees 22 simulator values covering orientation, velocities and joint state. Four target offsets are shared by both legs. PD applies stiffness times angle error minus damping times speed. Torque is limited to ±50 Nm per joint and updated every 4 ms. An early 20 ms torque loop fell before the push in several preliminary trials. Faster updates and retuned gains stabilised the baseline. A zero actor output gives PD alone.
4. Read train.py. PPO learns with 32,768 control steps per seed using two hidden layers of 32 units. The reward gives one point per step minus penalties for tilt, drift, angular speed, torque and failure. Each exported actor was checked against 100 PyTorch predictions.
5. Inspect evaluate.py and test_biped.py. Change only the push multiplier first. Predict which trials will fail before running them. Compare held and recovered counts. Keep a new set of seeds for the final evaluation if you tune on these results.

This simplified simulator does not control the Unreal robot or any physical motors. V1.2 used a fixed axle with a different disturbance and episode length, so percentages are not directly comparable. Next, measure foot slip and contact loss and compare independent left/right targets on new seeds.
