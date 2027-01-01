# NOVA-1 V3.0.9 • Live visual grasping

From unreal/Lab11 run `bash RunVision.command` on the configured Mac and keep the terminal open. The launcher starts a MuJoCo 4.2.0 worker and Unreal Editor. A separate project directory is used if the earlier simulation is open. RunRigid.command still runs the V3.0.8 recording.

Click the simulation viewport. P applies a sideways force pulse. Try it during CAMERA SCAN. G requests opening during LIFT or TRANSFER. Space pauses and R restarts the current trial. The worker waits for acknowledgement after ten 2 ms physics steps, so slow rendering slows simulated time. The frame counter and WAITING status expose stalls. After 15 minutes without an acknowledgement the worker exits.

## How it works

A 400 × 400 orthographic MuJoCo RGB camera views a 40 cm square from above. The target is red in the sensor view. Finger geometry is excluded from that view. The controller locates the red region, estimates its centre and uses fourth moments for cube orientation. Shape, dimensions and support height are known. Unreal displays its own colours. This is a controlled colour detector, with no general recognition or occlusion handling.

Ten independently servoed fingertip spheres interact with a free rigid body. Contact loss or excessive tracking error during lift or transfer opens the grip and triggers up to two new attempts. Simulator state supplies contact checks, tracking error and scoring. A missing camera target stops the worker. Rendered arms, joint covers and palms are visual. They do not collide. Joint movement within a finger remains coupled.

## Verification

Run `python Tools/test_live309.py` and `python Tools/check_bridge309.py` in the physical-ai environment. The first runs three seeds and three shapes under four conditions each. These are nominal, push during scan and forced releases at 2.6 or 3.42 seconds. A successful placement requires an earlier lift, support contact, free pads and final position error under 12 mm. The second uses a temporary session to check stale acknowledgements and the release command. It checks for new camera observations after release and a successful return to transfer.

The three screenshots are from normal live transfers. Disturbance tests inject controller commands programmatically. See Evidence/V309 for the results.
