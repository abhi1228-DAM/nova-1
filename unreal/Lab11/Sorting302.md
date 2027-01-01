# V3.0.2 | Two-object sorting

![Green first while the red destination is obstructed](Evidence/V302/approach.jpg)

A yellow moving block crosses one destination. NOVA-1 uses the known position of that block to select the clear lane. It normally prioritises red. When blue is blocked it picks green first. The red cube goes to blue and the green cube goes to violet. The overhead camera locates cubes by colour in calibrated regions. Physics determines contact, lift and placement.

The controller previews up to 32 approaches in copies of the simulation. It checks the planned route for sampled obstacle contacts and unintended robot contact with the other cube during handling. A plan must complete both transfers before execution. With no feasible preview the robot holds the starting pose. The gate trajectory is scripted and available to previews. Unpredictable obstacles, arbitrary object categories and free-form instructions are outside this experiment.

## Results

[Raw trials](Evidence/V302/sort302.json) contain four development cases followed by 30 new layouts. Both cubes reached their destinations in 27 of 30 new missions (90%). Seeds 96001, 96024 and 96027 stopped before motion. Both camera and simulator position checks use a 50 mm tolerance. This sorting mode is separate from the fall recovery benchmark.

![Both objects placed](Evidence/V302/placed.jpg)

## Reproduce

Use the configured Mac environment and UE 5.9 from the repository root.

```bash
bash unreal/Lab11/RunSort.command editor
```

Click the Unreal Play viewport. Space pauses and R resets. The next mission starts automatically. Use a second terminal for the following checks after completion.

```bash
bash unreal/Lab11/RunSort.command verify
bash unreal/Lab11/RunSort.command test
bash unreal/Lab11/RunSort.command validate
```

The [live record](Evidence/V302/verified302.json) is separate from the offline benchmark. RunResearch.command retains the previous one-object recovery mode.

Live trials 92000 and [92001](Evidence/V302/red-first.json) verified both pickup orders. The automated suite passed 91 tests.
