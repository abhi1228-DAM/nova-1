# NOVA-1 V3.0.3 | English pickup orders

Tell the simulated robot which cube to handle first. The red cube goes to blue and the green cube goes to violet. The camera locates both cubes and the controller previews the requested sequence. If the first lane is blocked, the robot waits for clearance. It stops when no feasible route is found.

## Use from Terminal

From the repository root on the configured Mac, start the Unreal session.

```bash
bash unreal/Lab11/RunOrder.command editor
```

In another terminal, set the next mission.

```bash
cd ~/NOVA-1-GitHub
bash unreal/Lab11/RunOrder.command say "Pick up the green cube first, then move the red cube."
bash unreal/Lab11/RunOrder.command say "Red then green"
```

Use one command at a time. The latest accepted order repeats until changed. Orders are latched at mission start. Click the Unreal play viewport and press R to reset early or Space to pause. With no saved request, green goes first. A rejected instruction leaves the last valid request in place.

This is a local rule-based English parser with RGB colour segmentation and physics planning. It supports two named cubes, fixed destinations and two-step instructions using “then” or “before”. It does not support speech, open-ended language or arbitrary new objects. The gate path is scripted and known to the planner.

## Checks

```bash
bash unreal/Lab11/RunOrder.command test
bash unreal/Lab11/RunOrder.command validate
bash unreal/Lab11/RunOrder.command verify
```

The [paired benchmark](Evidence/V303/orders303.json) ran both orders on seeds 97000–97009. All 20 missions completed in the requested order. Ten requests put the blocked lane first. These results describe ten simulated layouts with repeated conditions. The verify command checks the current session against Unreal logs.

## Live results

The [two verified editor missions](Evidence/V303/live.json) show the change from [green first](Evidence/V303/green-first.jpg) to [red first](Evidence/V303/red-first.jpg). The second request was submitted during the first run. Both orders matched the HUD, grip events and final positions. The 95-test suite passed.

In the paired physics benchmark, blocked-first trials waited 285–288 simulation steps (5.70–5.76 simulated seconds). The other ten trials proceeded immediately.
