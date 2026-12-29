# NOVA-1 / Lab 11 · V1.6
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

## V1.6 · Text to simulated retrieval

Build once with bash compile.sh. Close the previous game window before each command. These commands each start a separate run.

    python3 Tools/fetch.py "Bring me the red bottle" --shuffle --moving
    python3 Tools/fetch.py "Please get the amber cube"
    python3 Tools/fetch.py "నాకు బంతి తీసుకురా" --shuffle

Add --dry-run to inspect the launch arguments. The grammar in Tools/fetch.py accepts a single object with selected English or Telugu expressions. Unknown requests fail before launching Unreal. Colour words are aliases. The detector uses geometry only. This is a constrained text interface without speech recognition or a trained vision-language model.

The orthographic depth camera sees selected props. At 2 pixels per centimetre the program groups adjacent occupied columns and measures footprint and flatness. A flat square, narrower flat cylinder and curved sphere identify the three known props. The selected centroid sets the arm and reach target. A simulator state check rejects a mismatch. The shuffle flag cycles all three positions by one slot.

The planner selects a fixed route offset. The moving option slides the barrier across the route during approach. At roughly 0.2 simulation-second intervals the controller rechecks the mask and lateral clearance. A failed check freezes the walking clock until a valid scan. The target is checked again before pickup. On return only the barrier is checked. The route is not replanned. The hold is a kinematic pause and cannot demonstrate physical stopping safety. There is no hardware connection or transfer of the MuJoCo gait.

## Verify V1.6

    python3 -m unittest discover -s Tools -p test_fetch.py
    bash Preview.command -NovaVerify -benchmark -fps=20
    python3 Tools/verify_language.py Reports/play.log
    python3 Tools/verify_language.py Evidence/language.log

The automated scenario bypasses the parser to test the engine directly. It disables task keys and exits after the final return. It checks a blocked path, a moving barrier and three shuffled retrievals. The verifier rejects incomplete sequences and requires the walking clock to stay fixed during the hold. Return coordinates are simulated object positions with a scripted grasp. The 0.5 cm tolerance measures animation consistency only.

The separate end-to-end run used `python3 Tools/fetch.py "నాకు బంతి తీసుకురా" --shuffle --moving`. See the [mission events](Evidence/telugu.log) and the final frame below.

![NOVA holding the requested white sphere after returning](Evidence/sphere.png)
