# NOVA-1 • Delivery and recovery simulation

From unreal/Lab11 on the configured Mac, run `bash RunDelivery.command` and leave the terminal open. The earlier three-object sorter is available through RunMulti310.command. The new mission cycles through individual objects. It uses a separate launch mode to preserve the earlier tests.

The robot scans, closes its grip, lifts, takes four lateral strides along the bench, and releases onto the far pad. A moving amber marker crosses the route. The cylinder trial injects a grip release after stride one. After a drop the controller opens, waits for support contact, rescans, and attempts another pick in the same simulation. The retry limit is two. Missing camera data or an unreachable target can end the attempt. Space pauses, R restarts the trial, P applies a short push and G opens the grip during crossing checks or travel.

## What is implemented

- The V3.2 simulation integrates procedural leg and arm inverse kinematics with a two-handed MuJoCo fingertip grasp. A fixed-height support surface catches drops. The shoulder and wrist targets move with the body. The gait is animated and has no whole-body balance solver.
- Crossing decisions use tabular Q-learning over 5,000 reduced episodes plus a separate clearance check. Each decision chooses wait or advance. The task supplies the marker position and speed. This checks a geometric exclusion zone and does not simulate a collision with the marker. The displayed distance is the remaining model margin, not a hardware tolerance.
- The RGB detector uses an overhead simulated camera with known scale and object identity. Fingers are excluded from the camera mask. Grip settings reuse the V3.1.0 bandit with a sphere minimum and a lower finger cradle. Only fingertip contacts act on the object in this mode. The earlier sorter has separate palm and finger proxies. The hand is still a simplified procedural model.
- The Unreal editor consumes live frames and acknowledges each one. Time advances more slowly on a busy Mac. The 64 cm carry trial tests one object at a time.

## Reproduction

Use the physical-ai Python environment with MuJoCo 4.2.0. Run `python Tools/delivery40.py test` and `python Tools/test_delivery40.py`. Outputs go to Reports. Evidence/Delivery40 contains the saved results and Unreal screenshots.

| Dataset | Successful deliveries | Recovered releases | Max final error |
|---|---:|---:|---:|
| Development seeds 40100–40104 | 30/30 | 15/15 | 7.72 mm |
| Separate seeds 41000–41002 | 18/18 | 9/9 | 7.31 mm |

Every counted trial required a lift, held motion, support contact, no remaining pad contact and a final centre error below 12 mm. The second set used the command callback to inject releases and checked trajectory continuity. The tests used a known crossing and controlled release timing. No arbitrary clutter, physical force calibration, autonomous navigation in an unknown room or hardware validation is claimed.

Initial sphere tests failed on three of the five normal trials. Increased compression alone left two failures. Lowering the four main contact points on each side improved support. The development results were measured after this correction. The first three live runs are separate from the benchmark.

## Physical milestones

See ../../hardware/README.md and ../../hardware/Review40.md. The physical V3.1–V3.5 programme and V4.0 humanoid remain unverified. The simulation numbering does not constitute a physical release.
