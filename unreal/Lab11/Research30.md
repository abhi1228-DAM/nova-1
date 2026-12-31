# NOVA-1 V3.0 | Simulation research release

The V2.9 task now includes a fall and unassisted motor recovery on the same articulated model that walks and grips. The V3.0 release adds reproducible trials, failure records and verification against Unreal Editor. [Physical integration](../../hardware/README.md) remains open.

## Run

On the configured Apple Silicon Mac, the tested environment was Python 3.13.7, [pinned simulation packages](requirements-research.txt) and Unreal Engine 5.9. The launcher uses the physical-ai environment by default. Set NOVA_PYTHON to select another interpreter. Run from the repository root.

```bash
bash unreal/Lab11/RunResearch.command
```

Keep the launch terminal open. Use Space to pause, R to restart, P to change the second push and G to toggle the forced release. The header shows the requested second disturbance. The first fall test is fixed. A paused editor stops physics at the next frame. Ten minutes without a response stops the producer. If an earlier editor is running the launcher builds an isolated copy under Library/Caches. The editor can be much slower than simulation time.

Run these checks in a second terminal. Verify expects a completed default 35 N trial with grip loss.

```bash
bash unreal/Lab11/RunResearch.command verify
bash unreal/Lab11/RunResearch.command test
bash unreal/Lab11/RunResearch.command validate
python3 unreal/Lab11/Tools/audit30.py
python3 -m unittest discover -s hardware
```

For additional paired runs, use the research interpreter to execute Tools/control30.py and Tools/tabletop.py inside unreal/Lab11. The latter also regenerates hardware/tabletop.xml. Reports contains local outputs. Evidence/Research30 contains the published snapshot.

## How the mission works

1. Locate the red cube with a simulated overhead RGB camera. The starting torso is 0.95 m behind the original walking origin. Apply 190 N for 120 ms before walking.
2. Check torso height and orientation after the fall. Search bounded motor sequences on cloned physics states. Evaluate whether a stable rise leaves a feasible approach. The 19-channel model uses the long-travel leg variant and enables inter-link collision.
3. Execute the selected sequence on the original state. Require at least 250 consecutive 4 ms steps above 0.76 m, within five degrees of vertical and below the base velocity threshold. No root reset or lifting force is used.
4. Rescan, walk, grasp and lift. Apply 35 N for 100 ms. In the challenge condition independently open the jaws. Detect lost contact, reacquire the cube and place it on the blue pad.
5. Check both the overhead estimate and simulator position against a 50 mm tolerance. The scorer checks the force sequence, contacts, time continuity and post-rise tilt. A single failed phase fails the trial.

## Results and limits

| Cohort | Completed | Interpretation |
| --- | ---: | --- |
| [Original rise selection](Evidence/Research30/initial-unified.json) | 6/20 | Development layouts |
| [Heading-aware rise](Evidence/Research30/heading.json) | 14/20 | Same development layouts |
| [Matched control without forced release](Evidence/Research30/control30.json) | 25/30 | Same seeds and pushes as the challenge |
| [Full mission with forced release](Evidence/Research30/unified.json) | 26/30 | Fresh seeds 77000–77029 |
| [Fixed-base tabletop](Evidence/Research30/tabletop.json) | 120/120 | Separate arm model, 20 layouts across six conditions |

The 26/30 result is 86.7% completion. Seeds 77005 and 77012 failed the stability check after rising. Seed 77006 failed placement. Seed 77018 failed to settle after the second push. The control also failed placement on 77013. With only one discordant pair, these runs do not establish a benefit from dropping the object. A clean Git export of the simulation code at 8fc89cf reproduced the full 30-row JSON byte for byte on the same Mac. This is repeatability on one machine. The two development cohorts do not establish an improvement rate on unseen layouts.

The fall happens before grasping. The robot does not rise while carrying a payload. The task uses a fixed instruction grammar, known camera geometry and simulator-state feedback. The narrow test distribution, fixed push direction and experimental joint travel limit generalisation. No physical reliability claim follows from these results.

## Live Unreal evidence

Seed 77000 ran through all 1,293 controller ticks. The [controller record](Evidence/Research30/verified30.json) and [Unreal events](Evidence/Research30/editor.log.txt) agree on the two pushes, the fall, the recovery sequence and completion. Grip was lost at tick 854 and bilateral contact returned at tick 1082. The run represented 25.86 seconds of physics and took about 7 minutes 12 seconds in the editor with a second instance open. This verifies one live mission. The benchmark cohorts above ran separately in MuJoCo.
