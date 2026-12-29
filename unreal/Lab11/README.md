# NOVA-1 / Lab 11
The supplied scripts target macOS with Unreal Engine 5.9 in the default Epic Games installation, a configured Xcode toolchain and Python 3. From this directory, build once and launch with

    bash compile.sh && bash Preview.command

For later launches, open Preview.command. Click the simulation window for keyboard controls.

- G or R starts a fetch with the barrier on the positive Y side.
- M mirrors the barrier. B puts it in the centre to demonstrate a blocked route.
- Space pauses or resumes. The robot holds the bottle at the end.
- 4, 5, 6 switch to the legacy flat, stepped and uneven gait tests followed by tabletop tasks. G returns to fetch mode.

## Reproduce the checks
Close this preview before relaunching. Run from Lab11 in Terminal.

    bash compile.sh && bash Preview.command -LabVerify

After both returns, run in a separate Terminal in Lab11

    python3 Tools/verify_fetch.py

Reports/play.log is replaced on launch. Evidence/fetch.log contains the mission events from the verified run. Reports/grasp.png and Reports/returned.png show the simulated carry pose.

## Scope
The overhead orthographic depth sensor renders only the test props and obstacle. The program segments known heights in a calibrated work area. The bottle colour is visual. The planner chooses among fixed offsets, blocks if the mask or clearance check fails, and checks leg reach during motion. The obstacle is assumed static after the scan. Pickup and reverse walking use kinematics and a scripted grasp. The bottle stays in the hand at the start position. The test checks the event order, pixel counts, route signs and final simulated object coordinates. It does not establish collision freedom, physical balance, grasp force or real-world reliability. No robot connection is used.
