# Unreal depth-image cross-check

Run in unreal/Lab11 on a Mac with the existing UE 5.9 setup and Ollama serving qwen3-vl:2b-instruct locally. No model download is performed. Close other Lab11 previews first because they share Reports/play.log.

    bash compile.sh
    python3 -m unittest discover -s Tools
    python3 Tools/vision_gate.py "Bring me the red bottle"
    python3 Tools/vision_gate.py "Fetch the cube" --reverse

Only this launcher opts into the visual check. Existing replay and queue tools retain their earlier behavior. Commands use the English single-item parser. The simulation exits after the task. A nonzero exit means delivery could not be confirmed.

## Follow a frame

1. NovaTask.cpp renders calibrated overhead depth. It checks the route, then enters VISION CHECK before approach. The masked 96 by 40 frame is written to Reports/vlm0.raw for the first pickup and a new numbered file for each later pickup.
2. Tools/vision_gate.py crops three known stations and converts each to a grayscale PNG. Qwen classifies outline only. Among round shapes a depth intensity spread above 40 distinguishes curved from flat tops. A bottle here has a flat circular top.
3. Exactly one of each object is required. The reply contains a run identifier, queue index, item and slot. Unreal compares it with the measured target, rescans and continues monitoring the barrier. A missing reply times out after 120 simulation seconds. The run identifier prevents accidental stale matches, not malicious input.
4. Check the console and LAB20 AGREEMENT or LAB20 BLOCK in Reports/play.log. The old LAB11 ALLOW event means the route passed its first check only. A successful run must include delivery and completion.

## Limits

An initial full-frame prompt swapped the two round objects. The resulting wrong slot was rejected in Unreal. The revised system shares one sensor between both checks. Calibrated geometry, fixed stations, simulated coordinates, animated gripping and a known object set limit generalization. No RGB recognition, physical safety guarantee or SDK inference is implied.

For Raspberry Pi preparation copy Tools/edge_probe.py to the board and run python3 edge_probe.py. This inventories visible devices only. Missing names are inconclusive. Accelerator inference, model conversion, timing, webcam and hardware trials remain open. No hardware control commands are emitted.

## Recorded runs

[Filtered Unreal events](Evidence/vision19.log) show bottle and reversed cube deliveries with a moving barrier. Both targets were in slot 2 (right). The three-crop vision stage took 2.813 and 2.754 seconds respectively on this Mac. These timings exclude Unreal startup and motion. Both exceed the proposed two-second decision budget. Reordering the captured cube frame into three cyclic layouts also produced the expected class sequences 120, 012 and 201 in local inference. These are image replays, not three further deliveries.
