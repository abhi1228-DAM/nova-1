# NOVA-1 V3.1.0 • Three-object sorting

From unreal/Lab11 on the configured Mac run the following command and leave the launcher running.

```bash
bash RunMulti310.command "sort all"
```

In a second terminal in the same directory, change the next scene with `bash RunMulti310.command "sort sphere then cube then cylinder"`. The newest queued instruction replaces any older one. The selected order persists until changed. Use Space to pause, R to restart, P for a short sideways push and G for forced release. A forced release can cause a failed sort. The previous RunVision.command retains its dedicated single-object recovery routine.

## Task and limits

Three free bodies share one MuJoCo scene. An overhead camera identifies colour masks and estimates centres. The sensor palette differs from the Unreal materials. Object identities and destination lanes are known. The automatic chooser selects the remaining object closest to the image centre. English commands use a limited grammar with sort, move or pick up and the nouns cube, cylinder and sphere. Listed shapes go first. Remaining objects are still sorted.

The sphere receives an initial rolling velocity during approach. Repeated images estimate its velocity and extrapolate its centre 55 ms ahead. The interception flag requires a final measured approach speed over 1 mm/s and bilateral contact before the end of early lift. Motion is confined to this tabletop setup. Collision shapes are ten spherical pads, ten finger capsules and two palm boxes. The solver excludes hand self-contact and arm collisions. These are approximations of the rendered links. The arm motion and task phases are scripted.

## Training and evaluation

Run `python Tools/sort310.py train` in the project environment to replace Tools/policy310.json. A contextual bandit selects fingertip compression (0.6, 1.5 or 2.4 mm) for each shape. Five scenes give 15 reward observations. After initial exploration it uses epsilon-greedy selection. The reward combines placement success, error and a small penalty for stronger compression. This is a small one-step reinforcement learning experiment.

Run `python Tools/test_sort310.py` to evaluate seeds 31100 through 31103. The fixed baseline uses 1.5 mm for every shape. Each trial requires a lift, floor contact after release, no remaining pad contact, and all final centre errors below 12 mm. Final errors are sampled after the third transfer.

| Policy | Successful scenes | Mean final error | Maximum |
|---|---:|---:|---:|
| Fixed | 4/4 | 1.73 mm | 2.64 mm |
| Learned | 4/4 | 1.29 mm | 2.04 mm |

The comparison is limited to four matched scenes. It cannot establish improved success probability or physical robot performance. Evidence/V310 contains the Mac results, normal live runs and Unreal screenshots.
