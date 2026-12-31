# Physical programme | Design work only

No robot has been assembled or connected. There is no hardware motor driver in this release. The files here are a simulated mechanical layout and an offline log checker. They cannot authorise motion.

## V3.1 | Fixed-base layout

[tabletop.xml](tabletop.xml) is a MuJoCo model in metres and radians. The shoulder pivot is 315 mm above the work surface, with 245 mm and 235 mm links and a 90 mm wrist-to-jaw offset. The two jaws slide independently. The 70 mm cube sits under a fixed overhead camera. A rigid virtual base replaces the walking torso. The column and mount are layout geometry only.

The smallest useful prototype is a fixed-base arm with shoulder roll and pitch, elbow pitch, wrist pitch, a parallel gripper with feedback, a camera and a lightweight test block. A mechanically coupled gripper needs a mapping for both jaw readings. The simulation uses an idealised mounting structure, actuator limits and friction. Do not use these as physical ratings or fabrication tolerances.

## Physical milestones and evidence still needed

| Version | Integration work | Evidence required before claiming completion |
| --- | --- | --- |
| V3.1 | Assemble fixed arm and fixture | Measured link lengths, secure mounting, clearance and payload review |
| V3.2 | Select actuators, feedback controller, rated supply, protection and independent stop | Manufacturer limits, verified wiring, stop and watchdog tests, recorded feedback |
| V3.3 | Mount camera, calibrate to work surface, locate and pick | Calibration residuals and physical grasp logs |
| V3.4 | Compare measured and predicted movement | Paired trajectories with units, tracking errors, thermal and current records |
| V3.5 | Verify recovery under supervision | Recorded safe loss-of-contact and reacquisition trials, including failures |
| V4.0 | Integrate with a supported physical humanoid | Verified joint mapping, balance and stop checks, supervised end-to-end mission evidence |

The first decision is the actual arm and controller. Check reach, payload at full extension, feedback access, supported stop behaviour and available lab supervision before choosing components. A separate physical safety review is needed for the humanoid. Never reproduce the simulation push tests on a physical robot from these scripts.

## Offline feedback

Run from the repository root with Python 3.

```bash
python3 -m unittest discover -s hardware
python3 hardware/passive.py tabletop path/to/feedback.jsonl
```

Each line contains a monotonic integer time in milliseconds, stop status, fault list and measured positions. Slides use metres and rotary joints use radians. Example synthetic row follows. A valid log needs at least two rows.

```json
{"time_ms":0,"estop":false,"faults":[],"positions":{"left_shoulder":0,"left_pitch_arm":0,"left_elbow":0,"wrist_pitch":0,"slide0":0,"slide1":0}}
```

The humanoid profile uses the 19 names in passive.py. This file checker rejects gaps above 100 ms, missing channels and invalid readings. A passing file says nothing about current sensor freshness, joint safety, mechanical quality or physical readiness.

## Simulation experiments

From the repository root, run the following using the research environment.

```bash
cd unreal/Lab11
mkdir -p Reports
python3 Tools/tabletop.py
```

This regenerates the XML and runs the simulation. [Recorded results](../unreal/Lab11/Evidence/Research30/tabletop.json) cover 20 starting positions with 60, 80 and 100 g cubes, each with and without an intentional release. A forced-release trial requires an initial lift, observed loss, a second camera scan, a new lift, transfer and final verification. All 120 simulated trials passed. No physical test was performed.
