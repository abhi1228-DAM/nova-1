# NOVA-1 V3.0.8 • Drop and regrasp

Run `bash RunRigid.command` in unreal/Lab11 on the configured Mac. The launcher compiles the Unreal project, computes three seeded drop trajectories with MuJoCo 4.2.0 and opens Unreal Editor. Space pauses and R restarts. RunGrip.command retains the planar demo.

Each eight-second recording shows one shape. Ten spherical fingertip proxies with independent XYZ position servos lift a free rigid body. An intentional opening at 2.3 s releases it. A recovery counts only after an initial bilateral lift over 40 mm, a return to the support surface with zero pad contact, and a second bilateral lift over 40 mm. At 3.6 s the controller reads the simulated pose to retarget the pads. The transfer includes a 0.22 rad yaw command. The sphere uses centred thumbs. The preload eases during placement to limit rolling.

## Evidence

Run the following in the project Python environment.

```sh
python Tools/grip308.py Reports --runs 10
python Tools/test_grip308.py
```

| Seeds | Placements under 12 mm | Induced drops recovered | Worst final error |
|---|---:|---:|---:|
| 30800–30809 | 60/60 | 30/30 | 5.22 mm |
| 31800–31809 | 60/60 | 30/30 | 5.36 mm |

Each seed pairs a normal run and a forced release for each shape. Mass varies from 120 to 210 g, friction from 0.85 to 1.35, initial yaw within ±0.12 rad and starting XY within ±4 mm. Success also requires floor contact and no fingertip contact at the last sample. Error is measured at 7.998 s. Longer-term settling is untested. Raw records are in Evidence/V308/results308.json and heldout308.json.

## Scope

Unreal replays recorded poses at 50 Hz from a 500 Hz simulation. The solver models free translation and rotation of the object. Only the fingertip proxies, support plane and object participate in contact. The arms, palms and segmented fingers are rendered procedurally. There is no real-time user disturbance, camera pose estimation or physical hardware validation. The controller is scripted and uses simulator state. Results apply to the tested ranges and forced drops only.
