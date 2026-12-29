# NOVA-1 V1.5 · Reactive walking

This is a MuJoCo experiment. It uses the V1.3 free-base robot and V1.4 gait without modifying the Unreal project. Ankle feedback adjusts the joint targets using torso tilt and horizontal velocity. Scenario-specific gains and terrain geometry come from the simulator. No new neural policy was trained.

## Run in Terminal

    cd ~/NOVA-1-GitHub/rl/adaptive
    source ~/ml-environments/physical-ai/bin/activate
    mjpython preview.py crossing

Close the viewer before trying another scenario.

    mjpython preview.py terrain
    mjpython preview.py push
    mjpython preview.py crossing --baseline

Use --seed with an integer to change the case. Default examples are successful runs (seed 0 for crossing and push, 1 for terrain). The viewer repeats each trial. On Linux use python with a graphical display. Dependencies are mujoco 4.2.0 and numpy. Keep the sibling biped and walking directories.

## Reproduce the results

    python -m unittest -v
    python benchmark.py

[Final results](results.json) use seeds 52000–52099 with identical starting conditions for each pair. Every scenario has 100 baseline and 100 adaptive runs. Torso mass and inertia vary together by ±10 percent. Friction varies from 0.6 to 1.0. The baseline uses the V1.4 gait and joint feedback without the V1.5 corrections.

| Scenario | Baseline passes | Adaptive passes | Adaptive upright |
|---|---:|---:|---:|
| Crossing | 0 | 87 | 87 |
| Raised pads | 36 | 76 | 76 |
| Push | 45 | 86 | 86 |

The test ends if hip height falls below 0.62 m, torso vertical cosine falls below 0.84 or lateral displacement exceeds 0.40 m. These checks run every 20 ms. Each pass requires surviving the full trial, making over 25 cm progress in the last second and reaching the scenario distance.

- Crossing lasts 8 s. A virtual barrier travels across the lane at x = 1.8 m and pauses in the middle. The controller reduces forward motion while maintaining a stepping rhythm. Distance must exceed 2.26 m. All 87 passes also showed at least 200 ms below 0.15 m/s forward speed while waiting and a subsequent resume command. The safety check uses a rectangular hip-centred proxy with combined half-extents 0.46 and 0.56 m, sampled every 4 ms. Two adaptive runs and all baseline runs entered this zone. The barrier has no contact response. No full-body collision guarantee follows.
- Terrain lasts 6 s. Four raised pads vary from 4 to 18 mm. The controller increases knee lift as the hip approaches a known edge. Distance must exceed 2.51 m. Terrain sensing and stair climbing are outside this test.
- Push lasts 5 s. A random 18–45 N horizontal force acts at the torso for 100 ms starting 1.1–1.6 s after reset. Distance must exceed 1.8 m. Recovery means continued forward travel within the stability limits, not a return to the exact pre-push pose.

## Study and debugging

Start with scene and run in lab.py. The simulation advances every 4 ms, while target angles update every 20 ms. Straightening the legs abruptly during braking caused early failures. Keeping part of the stepping motion improved the transition. The earlier [pilot](pilot.json) used seeds 41000–41099 and a different controller. Terrain then passed only 39 trials versus 42 for the baseline. After additional tuning we evaluated fresh seeds. The scripts tune.py, tune_terrain.py and hold.py are exploratory searches on development cases. They print candidates and do not overwrite the selected constants.

The next priority is studying the two zone entries and the early terminations. All behaviour is simulation-only.

## Replay the two crossing failures

Both runs slowed down, then entered the proxy zone before resuming. Their minimum signed margins were approximately −11 mm and −43 mm respectively.

    mjpython preview.py crossing --seed 52052
    mjpython preview.py crossing --seed 52089
