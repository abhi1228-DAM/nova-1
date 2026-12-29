# NOVA-1 V1.4 · Forward gait search

This standalone MuJoCo experiment uses the free-base V1.3 robot. A periodic controller gives opposite phases to the two legs. A cross-entropy search learns ten gait parameters from simulated rollouts. Joint PD feedback tracks the reference angles. This is separate from the standing PPO actors and the Unreal demo.

## Watch on the development Mac

    cd ~/NOVA-1-GitHub/rl/walking
    source ~/ml-environments/physical-ai/bin/activate
    mjpython preview.py

The viewer follows the nominal robot for ten seconds and repeats until closed. Elsewhere install mujoco 4.2.0 and numpy in a Python environment and use python preview.py on Linux. Keep the sibling biped directory.

## Reproduce

    python -m unittest -v
    python benchmark.py

To retrain, run python walk.py in a separate copy. It replaces gait.json. The first stage ranks batches of 48 parameter sets over 18 generations using survival time, distance, lateral drift, foot motion during contact and alternating single support. The second stage scores 32 candidates per generation for ten generations using mean and worst scores across four six-second rollouts. The ten parameters control cycle frequency, hip swing, knee lift, knee bend, hip offset, ankle pitch offset, two roll components and two phase-dependent corrections. Read rollout first, then robust and search.

## Paired evaluation

100 held-out seeds (30000–30099) vary torso mass and inertia together by ±10% and friction from 0.6 to 1.0. Each case starts upright on level ground without pushes. Survival requires hip height at least 0.62 m, torso vertical cosine at least 0.84 and lateral displacement at most 0.40 m at each 20 ms check. Walking also requires at least 0.2 m/s average forward speed and one change of single-support foot per second on average.

| Controller | Duration | Survived | Walked | Median distance among survivors |
|---|---:|---:|---:|---:|
| Initial | 4 s | 3 | 2 | 1.41 m |
| Optimised | 4 s | 95 | 95 | 2.14 m |
| Optimised | 10 s | 82 | 82 | 5.71 m |

See results.json for the Linux reference. The same seeds are reused across rows. The motion proxy sums horizontal foot-body travel during consecutive contact samples. It includes rolling and is not a contact-point slip measurement. The gait does not steer, perceive obstacles, handle uneven terrain or recover from a fall. Only the feet collide. No hardware control or learned Unreal walking is included.
