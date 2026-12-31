# V3.0.1 | Recovery reliability

[Per-mission results](Evidence/V301/results.csv) include all four previously failing seeds and a separate 100-seed cohort. The original V3.0 evidence remains unchanged.

The controller considers up to 24 rise plans. It previews the configured disturbance and manipulation task on cloned physics states, then executes the selected plan on the original state. The planner knows the test sequence. Unannounced disturbances and different dynamics need separate evaluation. The live operator can change the selected second disturbance after planning.

The stability thresholds are unchanged. The robot can wait up to four additional seconds after the rise sequence and 5.2 seconds after the second push. It now lowers the gripper from the transfer waypoint to 25 mm above the target before release. Verification still requires the camera and simulator to agree on placement within 50 mm, plus release and velocity checks.

## Results

- Previous failures 77005, 77006, 77012 and 77018 all completed on the Mac and in the independent Linux MuJoCo run.
- All 100 fresh Linux MuJoCo trials on seeds 91000–91099 passed. Median position error was 24.1 mm and maximum error was 47.86 mm. These are simulated layouts under a fixed disturbance schedule.
- The transport now paces against simulation deadlines and shortens the initial polling interval. A mock 60 Hz reader received all 150 frames in order on each of three runs. Median throughput increased from 47.86 to 50.30 poses/s. Rendering and planning are excluded from that measurement.

## Reproduce on the configured Mac

Run from the project root. Validation writes Reports/bench301-0.json inside unreal/Lab11. The standalone controller can be tested without starting Unreal.

```bash
bash unreal/Lab11/RunResearch.command test
bash unreal/Lab11/RunResearch.command validate
bash unreal/Lab11/RunResearch.command editor
```

For live verification, run bash unreal/Lab11/RunResearch.command verify in a second terminal after a default mission. The editor must consume each pose before the next one advances.

## Unreal timing

The [editor trace](Evidence/V301/editor.txt) and [controller output](Evidence/V301/live.json) matched for seed 77000. The mission completed at tick 1331, representing 26.62 simulated seconds in 174.5 wall seconds (0.153x real time). The earlier run took 432 seconds with two editors open. Differences in foreground activity, editor count and mission duration prevent attributing the change to pacing alone. Near-real-time performance remains open.

An older producer held the file lock at launch. It was stopped and the new controller attached to the running editor. The launcher now checks for an occupied lock and clears stale pose files under lock. The corrected EditorSettings background override and startup path passed shell syntax checks but still need a fresh editor launch to confirm their effect.
