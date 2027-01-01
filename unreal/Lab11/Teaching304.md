# NOVA-1 V3.0.4 | Teach two transfers

![Generated example running in Unreal Editor](Evidence/V304/example.jpg)

The teaching panel records two paths with the keyboard. The first cube selected sets the order. The recorded path controls the horizontal shape of the transfer after pickup. The existing controller still handles walking, gripping, lift height, release, obstacle checks and destination verification.

## Record a task

From the configured Mac repository, run the following command.

```bash
bash unreal/Lab11/RunTeach.command editor
```

1. Click the Unreal Play viewport and press **T** to freeze the current mission and open the panel. Press T again to cancel.
2. Press **1** for red first or **2** for green first.
3. Tap the arrows to draw a route to the bottom centre pad. For an example, tap Down twice, Right once, Down six times, Left once and Down twice. Press Return when the square is centred on the pad.
4. Draw the other route. Ten Down taps make a straight line. Press Return to save both and restart. If you reach the 256-point limit, cancel with T and start again.
5. Watch the next mission. The HUD shows Taught for a recorded skill and Example for the generated fallback. The robot can stop before moving if no preview passes.

The paths use a normalised grid. Each sideways step adds 5 mm in simulation. The controller rescales progress along each path between the observed pickup and the applicable pad. It samples by distance and does not reproduce your keystroke timing. Red goes to blue and green goes to violet.

## Recall and evaluate

Run these commands individually in a second terminal from the repository root. Replace ID with a number from list. Selection takes effect on the next mission. R restarts early.

```bash
bash unreal/Lab11/RunTeach.command list
bash unreal/Lab11/RunTeach.command use ID
bash unreal/Lab11/RunTeach.command use example
bash unreal/Lab11/RunTeach.command verify
bash unreal/Lab11/RunTeach.command validate
bash unreal/Lab11/RunTeach.command test
```

The local files under unreal/Lab11/Reports/skills304 contain your recorded samples and the current selection. Back up that folder before clearing Reports. The generated example runs until you record or select a task.

## Evidence

[Paired benchmark](Evidence/V304/imitation304.json) used two generated examples in opposite orders across ten new layouts. 19 of 20 missions completed. Seed 98004 stopped before the red-first attempt because no preview cleared both transfers. Across 38 completed transfers, median gripper tracking RMSE was 13.38 mm. The maximum was 36.38 mm. Each measurement covers 64 controller samples, including settling. It compares the measured gripper centre with the adapted path, not the final position of the cube.

The [live example](Evidence/V304/live.json) tests the same interface in Unreal. Human keyboard teaching has not been validated by a human demonstration. This experiment does not train a general imitation policy or capture camera video of a person.

All 99 automated tests passed, including a synthetic panel-file handoff and recall by a new controller on a different layout.
